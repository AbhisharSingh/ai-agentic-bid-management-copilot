import unittest

from backend.app.ingestion.ingestion_models import DocumentType, ParsedDocument
from backend.app.ingestion.metadata_extractor import MetadataExtractor


class MetadataExtractorTest(unittest.TestCase):
    def test_extracts_structured_metadata(self) -> None:
        parsed = ParsedDocument(
            document_name="case_study.md",
            text="Cloud banking case study with security benefits.",
            page_count=2,
            title="Cloud Banking Case Study",
        )

        metadata = MetadataExtractor().extract(
            workspace_id="workspace-1",
            document_name="case_study.md",
            document_type=DocumentType.CASE_STUDY,
            parsed_document=parsed,
            source="upload",
        )

        self.assertEqual(metadata.workspace_id, "workspace-1")
        self.assertEqual(metadata.document_type, DocumentType.CASE_STUDY)
        self.assertEqual(metadata.page_count, 2)
        self.assertEqual(metadata.language, "unknown")
        self.assertIn("cloud", metadata.tags)
        self.assertIn("banking", metadata.tags)


if __name__ == "__main__":
    unittest.main()
