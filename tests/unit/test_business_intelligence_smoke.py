import tempfile
import unittest
import uuid
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.agent.planner import PlannerNode
from backend.app.agent.state_manager import StateManager
from backend.app.agent.tool_executor import ToolExecutorNode
from backend.app.agent.tool_registry import ToolRegistry, ToolSpec
from backend.app.core.config import Settings
from backend.app.db.base import Base
import backend.app.models  # noqa: F401
from backend.app.ingestion.ingestion_service import IngestionService
from backend.app.models import Workspace
from backend.app.tools.company_knowledge import CompanyKnowledgeService, create_knowledge_tool
from backend.app.tools.compliance import create_compliance_tool
from backend.app.tools.gap_analysis import create_gap_tool
from backend.app.tools.opportunity import create_opportunity_tool
from backend.app.tools.rfp_analysis import create_rfp_tool
from backend.app.tools.risk import create_risk_tool


class FakeIngestionVectorRepository:
    def add_document(self, collection_name, document_id, text, metadata=None):
        del collection_name, document_id, text, metadata


class FakeKnowledgeRepository:
    def search(self, collection_name, query_text, limit=6, where=None):
        del collection_name, query_text, limit, where
        return {
            "documents": [
                [
                    "TechNova Solutions holds ISO27001 certification and has delivered banking cloud migration case studies.",
                    "TechNova delivery methodology includes DevOps support, SLA management, and cutover planning.",
                ]
            ],
            "metadatas": [
                [
                    {"document_name": "technova_company_profile.md", "chunk_number": 1},
                    {"document_name": "banking_cloud_case_study.md", "chunk_number": 2},
                ]
            ],
            "distances": [[0.12, 0.18]],
        }


def build_business_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="rfp_tool",
            description="RFP Analysis",
            required_inputs=["workspace_id", "active_rfp"],
            produced_outputs=["rfp_summary"],
        ),
        create_rfp_tool(),
    )
    registry.register(
        ToolSpec(
            name="knowledge_tool",
            description="Knowledge Search",
            required_inputs=["workspace_id", "query"],
            produced_outputs=["retrieved_chunks", "retrieval_sources"],
        ),
        create_knowledge_tool(
            CompanyKnowledgeService(
                repository=FakeKnowledgeRepository(),
                settings=Settings(),
            )
        ),
    )
    registry.register(
        ToolSpec(
            name="compliance_tool",
            description="Compliance",
            required_inputs=["workspace_id", "rfp_summary"],
            produced_outputs=["compliance_matrix"],
        ),
        create_compliance_tool(),
    )
    registry.register(
        ToolSpec(
            name="gap_tool",
            description="Gap",
            required_inputs=["workspace_id", "compliance_matrix"],
            produced_outputs=["gap_analysis"],
        ),
        create_gap_tool(),
    )
    registry.register(
        ToolSpec(
            name="risk_tool",
            description="Risk",
            required_inputs=["workspace_id", "rfp_summary", "compliance_matrix"],
            produced_outputs=["risk_report"],
        ),
        create_risk_tool(),
    )
    registry.register(
        ToolSpec(
            name="opportunity_tool",
            description="Opportunity",
            required_inputs=["workspace_id", "compliance_matrix", "risk_report"],
            produced_outputs=["opportunity_score"],
        ),
        create_opportunity_tool(),
    )
    return registry


class BusinessIntelligenceSmokeTest(unittest.TestCase):
    def test_business_intelligence_workflow_smoke(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            engine = create_engine(f"sqlite:///{root / 'smoke.db'}", future=True)
            Base.metadata.create_all(engine)
            session_factory = sessionmaker(
                bind=engine,
                autoflush=False,
                autocommit=False,
                expire_on_commit=False,
            )
            workspace_id = str(uuid.uuid4())
            with session_factory() as session:
                session.add(Workspace(id=uuid.UUID(workspace_id), name="ABC Bank Bid"))
                session.commit()

            source_file = root / "abc_bank_rfp.md"
            source_file.write_text(
                """
# Core Banking Cloud Migration RFP
Client: ABC Bank
Industry: Banking
Project: Core Banking Cloud Migration
Timeline: 24 weeks
Submission Deadline: 30 September 2026

## Business Goals
- Modernize core banking infrastructure
- Improve resilience and release speed

## Scope
- Migrate workloads to cloud
- Implement DevOps pipeline

## Deliverables
- Cloud migration plan
- Cutover report

## Eligibility Criteria
- ISO27001 certification

## Evaluation Criteria
- Technical score
- Commercial score

## Payment Terms
- Milestone based payment

## Support Requirements
- 24x7 support with SLA
""",
                encoding="utf-8",
            )
            settings = Settings(
                workspace_root=root / "workspace",
                sqlite_db_path=root / "smoke.db",
                chroma_path=root / "chroma",
                ingestion_chunk_size_words=80,
                ingestion_chunk_overlap_words=10,
            )
            ingestion_result = IngestionService(
                settings=settings,
                vector_repository=FakeIngestionVectorRepository(),
                session_factory=session_factory,
            ).ingest(source_file, workspace_id)
            self.assertTrue(ingestion_result.success)

            parsed_payload = Path(ingestion_result.parsed_path).read_text(encoding="utf-8")
            manager = StateManager()
            state = manager.create_initial_state(
                workspace_id=workspace_id,
                session_id="smoke-session",
                user_query="Generate opportunity score",
            )
            state = manager.merge_state(
                state,
                {
                    "documents": {"active_rfp": "abc_bank_rfp.md"},
                    "tool_execution": {
                        "tool_input": {
                            "parsed_document": __import__("json").loads(parsed_payload)[
                                "parsed_document"
                            ]
                        }
                    },
                    "execution": {
                        "environment_status": {
                            "workspace_available": True,
                            "rfp_available": True,
                            "workspace_context_available": True,
                            "company_knowledge_available": True,
                            "required_documents_available": True,
                        }
                    },
                },
            )

            registry = build_business_registry()
            state = PlannerNode(registry).run(state)
            self.assertEqual(
                state.planning.pending_steps,
                [
                    "rfp_tool",
                    "knowledge_tool",
                    "compliance_tool",
                    "gap_tool",
                    "risk_tool",
                    "opportunity_tool",
                ],
            )

            executor = ToolExecutorNode(registry)
            while state.tool_execution.selected_tool:
                state = executor.run(state)
                if state.execution.errors:
                    break

            print("RFP Summary:", state.business_analysis.rfp_summary)
            print("Retrieved Chunks:", state.retrieval.retrieved_chunks)
            print("Compliance Matrix:", state.business_analysis.compliance_matrix)
            print("Gap Analysis:", state.business_analysis.gap_analysis)
            print("Risk Report:", state.business_analysis.risk_report)
            print("Opportunity Score:", state.business_analysis.opportunity_score)

            self.assertIsNotNone(state.business_analysis.rfp_summary)
            self.assertEqual(state.execution.errors, [])
            self.assertTrue(state.retrieval.retrieved_chunks)
            self.assertIsNotNone(state.business_analysis.compliance_matrix)
            self.assertIsNotNone(state.business_analysis.gap_analysis)
            self.assertIsNotNone(state.business_analysis.risk_report)
            self.assertIsNotNone(state.business_analysis.opportunity_score)
            self.assertEqual(state.execution.status, "tool_execution_complete")


if __name__ == "__main__":
    unittest.main()
