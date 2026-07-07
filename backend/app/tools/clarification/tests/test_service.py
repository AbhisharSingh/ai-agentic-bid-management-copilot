import unittest

from backend.app.tools.clarification.models import ClarificationPriority
from backend.app.tools.clarification.service import ClarificationQuestionService


class ClarificationQuestionServiceTest(unittest.TestCase):
    def test_generates_questions_with_required_fields(self) -> None:
        result = ClarificationQuestionService().generate(
            rfp_summary={"project_name": "Cloud Migration"},
            compliance_matrix={
                "requirements": [
                    {
                        "requirement": "ISO27001 certificate",
                        "status": "NOT_MET",
                        "missing_evidence": ["certificate validity"],
                        "evidence": ["company_profile#chunk-2"],
                    }
                ]
            },
            gap_analysis={
                "gaps": [
                    {
                        "requirement": "24x7 support",
                        "severity": "HIGH",
                        "impact": "Critical to operations",
                        "recommendation": "Confirm transition model",
                    }
                ]
            },
            risk_report={
                "categories": [
                    {
                        "name": "Timeline Risk",
                        "level": "HIGH",
                        "reasoning": "Aggressive deadline",
                        "recommendation": "Request phased milestones",
                    }
                ]
            },
        )

        self.assertTrue(result.questions)
        self.assertEqual(result.questions[0].priority, ClarificationPriority.HIGH)
        self.assertTrue(result.questions[0].category)
        self.assertTrue(result.questions[0].reason)
        self.assertTrue(result.questions[0].expected_impact)
        self.assertTrue(result.explainability.reasoning)
        self.assertGreater(result.explainability.confidence, 0.5)


if __name__ == "__main__":
    unittest.main()
