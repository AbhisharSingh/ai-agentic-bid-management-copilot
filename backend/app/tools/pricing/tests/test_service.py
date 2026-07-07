import unittest

from backend.app.tools.pricing.service import PricingService


class PricingServiceTest(unittest.TestCase):
    def test_estimates_pricing_for_go_recommendation(self) -> None:
        result = PricingService().estimate(
            opportunity_score={"recommendation": "GO", "overall_opportunity_score": 78.0},
            risk_report={
                "overall_risk_level": "MEDIUM",
                "overall_risk_score": 2.8,
                "categories": [
                    {
                        "name": "Commercial Risk",
                        "level": "MEDIUM",
                        "recommendation": "Review payment terms",
                    }
                ],
            },
            pricing_guidelines={
                "role_daily_rate": {
                    "Program Manager": 22000,
                    "Solution Architect": 26000,
                    "Business Analyst": 15000,
                    "Application Engineer": 17000,
                    "Data Engineer": 19000,
                    "DevOps Engineer": 19000,
                    "QA Engineer": 13000,
                    "Support Engineer": 12000,
                },
                "default_margin": 0.24,
            },
            historical_projects=[{"name": "ABC Bank Cloud"}],
        )

        self.assertGreater(result.estimated_cost, 0)
        self.assertGreater(result.suggested_selling_price, result.estimated_cost)
        self.assertGreaterEqual(result.margin, 0.18)
        self.assertTrue(result.resource_estimate)
        self.assertTrue(result.pricing_risks)
        self.assertTrue(result.commercial_assumptions)
        self.assertGreater(result.explainability.confidence, 0.7)


if __name__ == "__main__":
    unittest.main()
