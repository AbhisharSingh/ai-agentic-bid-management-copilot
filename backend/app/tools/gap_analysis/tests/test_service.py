import unittest

from backend.app.tools.gap_analysis.models import GapType
from backend.app.tools.gap_analysis.service import GapAnalysisService


class GapAnalysisServiceTest(unittest.TestCase):
    def test_classifies_non_compliant_rows(self) -> None:
        compliance_matrix = {
            "requirements": [
                {
                    "requirement": "ISO27001 certification",
                    "status": "NOT_MET",
                },
                {
                    "requirement": "Cloud migration plan",
                    "status": "MET",
                },
            ]
        }

        result = GapAnalysisService().analyze(compliance_matrix)

        self.assertEqual(len(result.gaps), 1)
        self.assertEqual(result.gaps[0].gap_type, GapType.MISSING_CERTIFICATION)
        self.assertEqual(result.high_severity_count, 1)


if __name__ == "__main__":
    unittest.main()
