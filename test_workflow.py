import copy
import io
import json
import unittest
from unittest.mock import Mock

from workflow import DOCUMENTS, CallBudget, grok_review, offline_review, run, task_id, validate


class WorkflowTests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(run(), run())

    def test_human_gate(self):
        result = run()
        self.assertEqual(result["status"], "pending_human_review")
        self.assertEqual(result["external_actions"], 0)

    def test_complete(self):
        self.assertEqual(len(run()["decisions"]), 3)

    def test_missing_evidence(self):
        self.assertEqual(run()["decisions"][2]["recommendation"], "request_evidence")

    def test_identity_changes_with_input(self):
        docs = copy.deepcopy(DOCUMENTS)
        docs[0]["text"] = "Different synthetic input."
        self.assertNotEqual(task_id(docs), task_id(DOCUMENTS))

    def test_bad_results_fail_closed(self):
        good = offline_review(DOCUMENTS)
        variants = [None, {}, {"task_id": "wrong", "decisions": good["decisions"]}]
        edits = [
            lambda d: d["decisions"].pop(),
            lambda d: d["decisions"].append(d["decisions"][0]),
            lambda d: d["decisions"][1].update(document_id="DOC-01"),
            lambda d: d["decisions"][0].update(document_id="UNKNOWN"),
            lambda d: d["decisions"][0].update(recommendation="approve"),
            lambda d: d["decisions"][2].update(recommendation="review"),
            lambda d: d["decisions"][0].update(reason=""),
            lambda d: d["decisions"][0].update(extra="unexpected"),
        ]
        for edit in edits:
            data = copy.deepcopy(good)
            edit(data)
            variants.append(data)
        for data in variants:
            with self.subTest(data=data):
                result = run(reviewer=lambda docs: data)
                self.assertEqual(result["status"], "blocked")
                self.assertEqual(result["decisions"], [])
                self.assertEqual(result["external_actions"], 0)

    def test_reviewer_failure(self):
        bad = Mock(side_effect=RuntimeError("network failed"))
        self.assertEqual(run(reviewer=bad)["status"], "blocked")

    def test_default_offline(self):
        with unittest.mock.patch("urllib.request.urlopen") as network:
            run()
            network.assert_not_called()

    def test_call_budget(self):
        budget = CallBudget(1)
        budget.consume()
        with self.assertRaises(RuntimeError):
            budget.consume()
        with self.assertRaises(ValueError):
            CallBudget(2)

    def test_mock_grok_request_and_response(self):
        fixture = {"status": "completed", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(offline_review(DOCUMENTS))}
        ]}]}
        transport = Mock(return_value=io.BytesIO(json.dumps(fixture).encode()))
        budget = CallBudget(1)
        result = grok_review(DOCUMENTS, budget, "dummy-test-key", "mock-model", transport)
        self.assertEqual(validate(result, DOCUMENTS), run()["decisions"])
        transport.assert_called_once()
        request = transport.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.x.ai/v1/responses")
        self.assertEqual(request.get_method(), "POST")
        payload = json.loads(request.data)
        self.assertEqual(payload["max_output_tokens"], 512)
        self.assertNotIn("dummy-test-key", request.data.decode())
        with self.assertRaises(RuntimeError):
            grok_review(DOCUMENTS, budget, "dummy-test-key", "mock-model", transport)
        transport.assert_called_once()

    def test_incomplete_model_response(self):
        transport = Mock(return_value=io.BytesIO(b'{"status":"incomplete","output":[]}'))
        result = run(reviewer=lambda docs: grok_review(docs, CallBudget(1), "dummy-test-key", "mock-model", transport))
        self.assertEqual(result["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
