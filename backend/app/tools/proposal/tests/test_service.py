import unittest

from backend.app.tools.proposal.service import ProposalService


class ProposalServiceTest(unittest.TestCase):
    def test_generates_structured_proposal_sections(self) -> None:
        draft = ProposalService().generate(
            rfp_summary={
                "client": "ABC Bank",
                "project_name": "Core Modernization",
                "timeline": "24 weeks",
                "deliverables": ["Architecture blueprint", "Migration plan"],
            },
            compliance_matrix={"overall_compliance_score": 82, "requirements": []},
            gap_analysis={"gaps": []},
            risk_report={"overall_risk_level": "MEDIUM"},
            pricing_estimate={
                "estimated_cost": 2000000,
                "margin": 0.24,
                "suggested_selling_price": 2631578,
            },
            retrieved_chunks=[{"citation": "technova_profile#chunk-1"}],
        )

        self.assertTrue(draft.executive_summary)
        self.assertTrue(draft.about_company)
        self.assertTrue(draft.technical_solution)
        self.assertTrue(draft.deliverables)
        self.assertIn("Executive Summary", draft.proposal_outline)
        self.assertGreater(draft.explainability.confidence, 0.7)


if __name__ == "__main__":
    unittest.main()
