"""Clinical research engine and privacy-safe aggregate query API (Layer 6)."""

from app.services.research.aggregate_engine import AggregateQueryEngine, AggregateQueryResult
from app.services.research.disclosure_guard import DisclosureGuard, ProtectedCount
from app.services.research.explanation_service import (
    RESEARCH_QUERY_VERSION,
    RESEARCH_QUESTION,
    build_challenge_explanation,
)
from app.services.research.query_ledger import QueryLedger
from app.services.research.research_query import ClinicalResearchService
from app.services.research.research_report import ResearchReportData, load_research_report

__all__ = [
    "AggregateQueryEngine",
    "AggregateQueryResult",
    "ClinicalResearchService",
    "DisclosureGuard",
    "ProtectedCount",
    "QueryLedger",
    "RESEARCH_QUERY_VERSION",
    "RESEARCH_QUESTION",
    "ResearchReportData",
    "build_challenge_explanation",
    "load_research_report",
]
