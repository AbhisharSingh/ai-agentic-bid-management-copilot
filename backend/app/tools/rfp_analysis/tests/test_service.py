import unittest

from backend.app.tools.rfp_analysis.models import RFPAnalysisInput
from backend.app.tools.rfp_analysis.service import RFPAnalysisService


class RFPAnalysisServiceTest(unittest.TestCase):
    def test_extracts_structured_rfp_summary(self) -> None:
        text = """
# Cloud Migration RFP
Client: ABC Bank
Industry: Banking
Project: Core Banking Cloud Migration
Timeline: 24 weeks
Submission Deadline: 30 September 2026

## Scope
- Migrate workloads to cloud

## Deliverables
- Migration plan
- Cutover report

## Eligibility Criteria
- ISO27001 certification

## Evaluation Criteria
- Technical score
- Commercial score

## Payment Terms
- Milestone based payment
"""
        result = RFPAnalysisService().analyze(
            RFPAnalysisInput(document_name="abc_bank_rfp.md", text=text)
        )

        self.assertEqual(result.client, "ABC Bank")
        self.assertEqual(result.industry, "Banking")
        self.assertIn("Migrate workloads to cloud", result.scope)
        self.assertIn("ISO27001", result.mandatory_certifications)
        self.assertGreater(result.confidence, 0.6)


if __name__ == "__main__":
    unittest.main()
