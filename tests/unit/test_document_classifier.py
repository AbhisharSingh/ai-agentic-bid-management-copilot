import unittest

from backend.app.ingestion.document_classifier import DocumentClassifier
from backend.app.ingestion.ingestion_models import DocumentType


class DocumentClassifierTest(unittest.TestCase):
    def setUp(self) -> None:
        self.classifier = DocumentClassifier()

    def test_classifies_rfp_from_content(self) -> None:
        result = self.classifier.classify(
            "bank_bid.md",
            "Request for Proposal with submission deadline and evaluation criteria.",
        )

        self.assertEqual(result, DocumentType.RFP)

    def test_classifies_pricing_guideline_from_filename(self) -> None:
        result = self.classifier.classify("internal_pricing_guideline.md", "")

        self.assertEqual(result, DocumentType.PRICING_GUIDELINE)

    def test_classifies_unknown_document_as_other(self) -> None:
        result = self.classifier.classify("notes.md", "General meeting notes.")

        self.assertEqual(result, DocumentType.OTHER)


if __name__ == "__main__":
    unittest.main()
