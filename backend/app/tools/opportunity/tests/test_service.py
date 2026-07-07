import unittest

from backend.app.tools.opportunity.models import OpportunityRecommendation
from backend.app.tools.opportunity.service import OpportunityService


class OpportunityServiceTest(unittest.TestCase):
    def test_calculates_go_recommendation_for_strong_fit(self) -> None:
        result = OpportunityService().calculate(
            compliance_matrix={"overall_compliance_score": 90},
            risk_report={
                "overall_risk_score": 1.8,
                "categories": [
                    {"name": "Timeline Risk", "score": 2.0},
                    {"name": "Commercial Risk", "score": 2.0},
                ],
            },
            retrieved_chunks=[
                {"source_doc": "banking_case_study.md"},
                {"source_doc": "winning_proposal.md"},
            ],
            rfp_summary={"timeline": "24 weeks"},
        )

        self.assertEqual(result.recommendation, OpportunityRecommendation.GO)
        self.assertGreaterEqual(result.overall_opportunity_score, 70)
        self.assertGreater(result.confidence, 0.6)


if __name__ == "__main__":
    unittest.main()
