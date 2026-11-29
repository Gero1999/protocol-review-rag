import unittest
from unittest.mock import Mock

from rag_review.workflow import DEFAULT_QUESTION, ReviewPlan
from scripts.evaluate_review import _findings_match, _score, evaluate


class EvaluationTests(unittest.TestCase):
    def test_scores_raw_retrieval_and_final_citations_separately(self):
        case = {
            "id": "protocol-comparison",
            "question": "Which windows apply?",
            "status": "answered",
            "checks": [],
            "sources": ["v1", "v2"],
            "answer_contains": ["day 12", "day 13"],
        }
        result = {
            "status": "answered",
            "checks": [],
            "sources": [{"id": "v1"}, {"id": "v2"}],
            "answer": "Version 1 begins on DAY 12. Version 2 begins on day 13.",
        }

        score = _score(case, ["v1", "unrelated"], result, {})
        self.assertEqual(score["retrieval_recall"], 0.5)
        self.assertEqual(score["missing_retrieval_sources"], ["v2"])
        self.assertTrue(score["citations"])
        self.assertTrue(score["protocol_details"])
        self.assertTrue(score["check_selection"])
        self.assertIsNone(score["findings"])

    def test_findings_score_requires_the_right_participant_flags_and_counts(self):
        expected = {"denominator": 2, "checks": {"visit3_timing": {"missing_visit": ["SUBJ-002"]}}}
        check = {
            "check_id": "visit3_timing",
            "denominator": 2,
            "counts": {"pass": 1, "missing_visit": 1, "cannot_assess": 0},
            "findings": [
                {"USUBJID": "SUBJ-001", "status": "pass"},
                {"USUBJID": "SUBJ-002", "status": "missing_visit"},
            ],
        }

        self.assertTrue(_findings_match([check], expected))
        self.assertFalse(_findings_match([check | {"counts": {"pass": 2}}], expected))
        self.assertFalse(_findings_match([
            check | {
                "findings": [
                    {"USUBJID": "SUBJ-001", "status": "missing_visit"},
                    {"USUBJID": "SUBJ-002", "status": "pass"},
                ]
            }
        ], expected))

    def test_benchmark_counts_model_calls_and_keeps_default_review_local(self):
        planner = Mock(return_value=ReviewPlan(mode="unsupported", checks=[]))
        report = evaluate(planner=planner)

        self.assertGreater(planner.call_count, 0)
        self.assertEqual(report["planner_calls"], planner.call_count)
        self.assertNotIn(DEFAULT_QUESTION, [call.args[0] for call in planner.call_args_list])
        self.assertEqual(report["case_count"], len(report["cases"]))
        self.assertEqual(report["metrics"]["abstention"], {"passed": 3, "total": 3})
