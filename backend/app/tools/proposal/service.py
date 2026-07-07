from __future__ import annotations

from backend.app.tools.explainability import ExplainabilityService

from .exceptions import ProposalGenerationError
from .models import ProposalDraft


class ProposalService:
    def __init__(self, explainability_service: ExplainabilityService | None = None) -> None:
        self._explainability_service = explainability_service or ExplainabilityService()

    def generate(
        self,
        *,
        rfp_summary: dict,
        compliance_matrix: dict,
        gap_analysis: dict,
        risk_report: dict,
        pricing_estimate: dict,
        retrieved_chunks: list[dict] | None = None,
    ) -> ProposalDraft:
        if not rfp_summary:
            raise ProposalGenerationError("RFP summary is required")
        if not compliance_matrix:
            raise ProposalGenerationError("Compliance matrix is required")
        if not risk_report:
            raise ProposalGenerationError("Risk report is required")
        if not pricing_estimate:
            raise ProposalGenerationError("Pricing estimate is required")

        project_name = str(rfp_summary.get("project_name") or "the proposed engagement")
        client = str(rfp_summary.get("client") or "the client")
        timeline = str(rfp_summary.get("timeline") or "the agreed delivery timeline")
        delivery_items = [
            str(item)
            for item in rfp_summary.get("deliverables", [])
            if str(item).strip()
        ]
        assumptions = [
            "Client stakeholders are available for discovery and decision workshops.",
            "Required environments and access are provisioned on agreed timelines.",
        ]
        assumptions.extend(str(item) for item in rfp_summary.get("assumptions", []) if str(item).strip())

        dependencies = [
            "Timely clarification responses for unresolved compliance and gap items.",
            "Third-party approvals for security and network integrations.",
        ]
        dependencies.extend(
            str(item) for item in rfp_summary.get("dependencies", []) if str(item).strip()
        )

        uncovered = sum(
            1
            for requirement in compliance_matrix.get("requirements", [])
            if str(requirement.get("status") or "").upper() in {"NOT_MET", "PARTIAL"}
        )
        risk_level = str(risk_report.get("overall_risk_level") or "MEDIUM")
        commercial_summary = (
            f"Estimated cost is INR {pricing_estimate.get('estimated_cost', 0):,.0f} with a "
            f"recommended margin of {float(pricing_estimate.get('margin', 0)) * 100:.1f}% "
            f"and suggested selling price of INR {pricing_estimate.get('suggested_selling_price', 0):,.0f}."
        )

        proposal_outline = [
            "Executive Summary",
            "About Company",
            "Understanding of Requirements",
            "Technical Solution",
            "Architecture",
            "Implementation Plan",
            "Deliverables",
            "Assumptions",
            "Dependencies",
            "Support Model",
            "Value Proposition",
            "Commercial Summary",
        ]

        evidence = [
            f"Compliance coverage: {compliance_matrix.get('overall_compliance_score', 0)}%",
            f"Overall risk level: {risk_level}",
            commercial_summary,
        ]
        supporting_documents = [
            str(chunk.get("citation") or chunk.get("source_doc") or "")
            for chunk in (retrieved_chunks or [])
            if chunk.get("citation") or chunk.get("source_doc")
        ]

        explainability = self._explainability_service.build(
            reasoning=(
                "Proposal sections are generated from RFP requirements, compliance and risk findings, "
                "and pricing decisions to maintain consistency across the bid narrative."
            ),
            evidence=evidence,
            supporting_documents=supporting_documents,
            recommendations=[
                "Resolve open clarification items before final submission.",
                "Align mitigation owners for medium/high risk categories in the implementation plan.",
            ],
            confidence=0.62 if uncovered else 0.86,
        )

        return ProposalDraft(
            executive_summary=(
                f"TechNova proposes to deliver {project_name} for {client}, combining domain expertise, "
                "delivery governance, and risk-aware execution."
            ),
            about_company=(
                "TechNova Solutions is an enterprise delivery partner with experience across banking, "
                "retail, and regulated technology programs."
            ),
            understanding_of_requirements=(
                f"The solution addresses the requested scope, mandatory criteria, and {timeline} timeline "
                f"while tracking {uncovered} open compliance items for closure."
            ),
            technical_solution=(
                "The technical approach combines reusable accelerators, DevOps automation, and security-by-design "
                "controls to meet delivery and quality expectations."
            ),
            architecture=(
                "The proposed architecture follows modular service boundaries, observability-first operations, "
                "and controlled integrations with client systems."
            ),
            implementation_plan=(
                f"Implementation proceeds through discovery, build, validation, and transition phases within {timeline}, "
                f"with mitigation plans for {risk_level} risk posture."
            ),
            deliverables=delivery_items,
            assumptions=assumptions,
            dependencies=dependencies,
            support_model=(
                "Support includes L1-L3 operating model with SLA reporting, release governance, and hypercare transition."
            ),
            value_proposition=(
                "The proposal balances delivery certainty, commercial discipline, and reusable assets to improve "
                "time-to-value and reduce execution risk."
            ),
            proposal_outline=proposal_outline,
            explainability=explainability,
        )
