import unittest

from backend.app.tools.explainability.service import ExplainabilityService


class ExplainabilityServiceTest(unittest.TestCase):
    def test_builds_explainability_payload(self) -> None:
        payload = ExplainabilityService().build(
            reasoning="Risk remains manageable with mitigations.",
            evidence=["Timeline risk score: 2.4"],
            supporting_documents=["risk_report.md"],
            recommendations=["Proceed with weekly steering governance."],
        )

        self.assertEqual(payload.reasoning, "Risk remains manageable with mitigations.")
        self.assertEqual(payload.evidence, ["Timeline risk score: 2.4"])
        self.assertGreater(payload.confidence, 0.5)
        self.assertEqual(payload.supporting_documents, ["risk_report.md"])
        self.assertEqual(payload.recommendations, ["Proceed with weekly steering governance."])


if __name__ == "__main__":
    unittest.main()
