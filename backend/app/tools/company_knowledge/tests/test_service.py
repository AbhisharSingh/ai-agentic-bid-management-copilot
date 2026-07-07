import unittest

from backend.app.core.config import Settings
from backend.app.tools.company_knowledge.models import KnowledgeSearchRequest
from backend.app.tools.company_knowledge.service import CompanyKnowledgeService


class FakeVectorRepository:
    def __init__(self) -> None:
        self.calls = []

    def search(self, collection_name, query_text, limit=6, where=None):
        self.calls.append(
            {
                "collection_name": collection_name,
                "query_text": query_text,
                "limit": limit,
                "where": where,
            }
        )
        return {
            "documents": [["TechNova delivered a banking cloud migration."]],
            "metadatas": [[{"document_name": "case.md", "chunk_number": 1}]],
            "distances": [[0.2]],
        }


class CompanyKnowledgeServiceTest(unittest.TestCase):
    def test_search_uses_repository_and_metadata_filters(self) -> None:
        repository = FakeVectorRepository()
        service = CompanyKnowledgeService(
            repository=repository,
            settings=Settings(),
        )

        result = service.search(
            KnowledgeSearchRequest(
                query="banking cloud migration",
                workspace_id="workspace-1",
                categories=["case_studies"],
                limit=4,
            )
        )

        self.assertEqual(len(repository.calls), 2)
        self.assertEqual(repository.calls[0]["where"], {"document_type": "CASE_STUDY"})
        self.assertEqual(repository.calls[1]["where"], {"workspace_id": "workspace-1"})
        self.assertEqual(result.retrieved_chunks[0].citation, "case.md#chunk-1")
        self.assertGreater(result.retrieved_chunks[0].similarity_score, 0.7)


if __name__ == "__main__":
    unittest.main()
