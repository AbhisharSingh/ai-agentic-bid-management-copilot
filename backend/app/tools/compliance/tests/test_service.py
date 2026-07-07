import unittest

from backend.app.tools.compliance.models import ComplianceStatus
from backend.app.tools.compliance.service import ComplianceService


class ComplianceServiceTest(unittest.TestCase):
    def test_generates_matrix_and_score(self) -> None:
        rfp_summary = {
            "deliverables": ["Cloud migration plan"],
            "mandatory_certifications": ["ISO27001 certification"],
        }
        chunks = [
            {
                "text": "TechNova has ISO27001 certification and cloud migration delivery assets.",
                "citation": "profile.md#chunk-1",
            }
        ]

        matrix = ComplianceService().generate(rfp_summary, chunks)

        self.assertEqual(len(matrix.requirements), 2)
        self.assertTrue(any(row.status == ComplianceStatus.MET for row in matrix.requirements))
        self.assertGreater(matrix.overall_compliance_score, 0)


if __name__ == "__main__":
    unittest.main()
