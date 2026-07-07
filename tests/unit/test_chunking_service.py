import unittest
from datetime import datetime, timezone

from backend.app.ingestion.chunking_service import ChunkingService
from backend.app.ingestion.ingestion_models import (
    DocumentMetadata,
    DocumentType,
    ParsedDocument,
)


class ChunkingServiceTest(unittest.TestCase):
    def test_chunks_with_overlap(self) -> None:
        service = ChunkingService(chunk_size_words=5, chunk_overlap_words=2)
        parsed = ParsedDocument(
            document_name="rfp.md",
            text="one two three four five six seven eight nine ten eleven",
        )
        metadata = DocumentMetadata(
            workspace_id="workspace-1",
            document_name="rfp.md",
            document_type=DocumentType.RFP,
            upload_time=datetime.now(timezone.utc),
        )

        chunks = service.chunk(parsed, metadata)

        self.assertEqual(len(chunks), 3)
        self.assertEqual(chunks[0].text, "one two three four five")
        self.assertEqual(chunks[1].text, "four five six seven eight")
        self.assertEqual(chunks[2].text, "seven eight nine ten eleven")
        self.assertEqual(chunks[0].metadata["workspace_id"], "workspace-1")


if __name__ == "__main__":
    unittest.main()
