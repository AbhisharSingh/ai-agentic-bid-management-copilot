import unittest

from backend.app.tools.risk.service import RiskService


class RiskServiceTest(unittest.TestCase):
    def test_generates_weighted_risk_report(self) -> None:
        report = RiskService().assess(
            rfp_summary={
                "timeline": "24 weeks",
                "penalty_clauses": ["Strict SLA penalty"],
                "payment_terms": ["Milestone payment"],
            },
            compliance_matrix={"overall_compliance_score": 75},
            gap_analysis={"high_severity_count": 1},
        )

        self.assertEqual(len(report.categories), 8)
        self.assertGreaterEqual(report.overall_risk_score, 1.0)
        self.assertLessEqual(report.overall_risk_score, 5.0)
        self.assertTrue(report.recommendations)


if __name__ == "__main__":
    unittest.main()
