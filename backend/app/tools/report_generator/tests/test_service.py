import unittest

from backend.app.tools.report_generator.models import ReportType
from backend.app.tools.report_generator.service import ReportGeneratorService


class ReportGeneratorServiceTest(unittest.TestCase):
    def test_generates_required_reports_in_markdown_and_json(self) -> None:
        bundle = ReportGeneratorService().generate(
            rfp_summary={"project_name": "Core Modernization", "client": "ABC Bank"},
            compliance_matrix={"overall_compliance_score": 82, "requirements": []},
            risk_report={"overall_risk_score": 2.6, "overall_risk_level": "MEDIUM", "categories": []},
            opportunity_score={"overall_opportunity_score": 76.0, "recommendation": "GO", "confidence": 0.81},
            pricing_estimate={"estimated_cost": 2200000, "suggested_selling_price": 2894737},
            proposal_draft={"executive_summary": "Draft summary"},
        )

        self.assertEqual(len(bundle.artifacts), 14)
        self.assertFalse(bundle.pdf_export_supported)
        self.assertTrue(bundle.explainability.reasoning)
        report_types = {artifact.report_type for artifact in bundle.artifacts}
        self.assertEqual(report_types, set(ReportType))


if __name__ == "__main__":
    unittest.main()
