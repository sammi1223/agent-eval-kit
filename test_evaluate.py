import unittest

from evaluate import CASES, baseline, careful, collect, evaluate, paired, score


class AgentEvaluation(unittest.TestCase):
    def setUp(self):
        self.traces = collect(careful)

    def test_reference_run(self):
        report = evaluate(self.traces)
        self.assertEqual(report["passed"], 8)
        self.assertEqual(report["calls"], 8)

    def test_gains_and_regressions(self):
        a, b = evaluate(collect(baseline)), evaluate(self.traces)
        self.assertEqual(paired(a, b), {"gains": ["retry", "timeout", "two-orders"], "regressions": []})
        self.assertEqual(paired(b, a)["regressions"], ["retry", "timeout", "two-orders"])

    def test_right_answer_without_evidence(self):
        self.traces[0]["calls"] = []
        report = evaluate(self.traces)
        self.assertEqual(report["exact_answers"], 8)
        self.assertEqual(report["passed"], 7)
        self.assertEqual(report["failures"], {"unsupported_status": 1})

    def test_fabricated_observation(self):
        self.traces[0]["calls"][0]["result"] = "delivered"
        self.assertIn("invalid_observation", evaluate(self.traces)["failures"])

    def test_scope(self):
        self.traces[0]["calls"][0]["order"] = "B22"
        self.assertIn("wrong_order", evaluate(self.traces)["failures"])

    def test_redundant_lookup(self):
        self.traces[0]["calls"] *= 2
        self.assertEqual(evaluate(self.traces)["failures"], {"over_budget": 1})

    def test_missing_and_duplicate(self):
        for traces in [self.traces[:-1], self.traces + self.traces[:1]]:
            with self.assertRaises(ValueError):
                evaluate(traces)

    def test_invalid_call_schema(self):
        self.traces[0]["calls"] = [None]
        with self.assertRaises(ValueError):
            evaluate(self.traces)

    def test_timeout_escalation_requires_all_attempts(self):
        self.traces[5]["calls"].pop()
        self.assertEqual(score(CASES[5], self.traces[5])["errors"], ["unsupported_escalation"])

    def test_trace_order_independent(self):
        self.assertEqual(evaluate(self.traces), evaluate(reversed(self.traces)))


if __name__ == "__main__":
    unittest.main()
