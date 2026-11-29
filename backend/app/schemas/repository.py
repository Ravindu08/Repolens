"""Pydantic schemas for API requests and responses."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class RepositoryCreate(BaseModel):
    """Request model for creating a repository."""

    github_url: str = Field(..., description="GitHub repository URL")
    description: Optional[str] = Field(None, description="Repository description")


class RepositoryResponse(BaseModel):
    """Response model for repository."""

    id: int
    name: str
    owner: str
    github_url: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime
    last_scanned_at: Optional[datetime]

    class Config:
        from_attributes = True


class ScanCreate(BaseModel):
    """Request model for creating a scan."""

    commit_sha: Optional[str] = Field(None, description="Commit SHA to scan (defaults to latest)")


class ScanResponse(BaseModel):
    """Response model for scan."""

    id: int
    repository_id: int
    commit_sha: str
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    total_files: int
    analyzed_files: int
    skipped_files: int
    total_symbols: int
    total_dependencies: int
    languages_detected: str
    error_message: Optional[str]

    class Config:
        from_attributes = True


class ScanStatistics(BaseModel):
    """Scan statistics."""

    total_files: int
    analyzed_files: int
    skipped_files: int
    total_symbols: int
    total_dependencies: int
    languages_detected: list[str]
    status: str
    duration_seconds: Optional[float] = None


class FileResponse(BaseModel):
    """Response model for file."""

    id: int
    path: str
    language: str
    size: int
    created_at: datetime

    class Config:
        from_attributes = True


class SymbolResponse(BaseModel):
    """Response model for symbol."""

    id: int
    name: str
    type: str
    line_start: int
    line_end: int
    parent_id: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class DependencyEdgeResponse(BaseModel):
    """Response model for dependency edge."""

    id: int
    source_symbol_id: Optional[int] = None
    target_symbol_id: Optional[int] = None
    edge_type: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DependencyNode(BaseModel):
    """Node in dependency graph."""

    id: int
    name: str
    type: str
    path: str


class DependencyGraphResponse(BaseModel):
    """Response model for dependency graph."""

    nodes: list[DependencyNode]
    edges: list[DependencyEdgeResponse]


class GraphResponse(BaseModel):
    """Response model for dependency graph."""

    nodes: list[SymbolResponse]
    edges: list[DependencyEdgeResponse]


class ErrorResponse(BaseModel):
    """Response model for errors."""

    detail: str


class ImpactAnalysisRequest(BaseModel):
    """Request model for change impact analysis."""

    symbol_id: Optional[int] = None
    file_id: Optional[int] = None
    file_path: Optional[str] = None
    max_depth: int = 10


class AffectedComponentResponse(BaseModel):
    """Component affected by a change."""

    symbol_id: int
    symbol_name: str
    symbol_type: str
    file_path: str
    depth: int
    is_direct: bool
    dependency_path: list[str]
    reasons: list[str]


class AIExplanationResponse(BaseModel):
    """Grounded AI architectural explanation of change impact."""

    executive_summary: str
    architectural_context: str
    key_risks: list[str] = []
    mitigation_plan: list[str] = []
    is_live_llm: bool = False


class ImpactAnalysisResponse(BaseModel):
    """Response model for change impact analysis."""

    target_id: int
    target_name: str
    target_type: str
    target_path: str
    total_affected_symbols: int
    total_affected_files: int
    direct_dependents_count: int
    indirect_dependents_count: int
    max_depth: int
    risk_score: int = 0
    risk_level: str = "LOW"
    risk_factors: list[str] = []
    recommended_actions: list[str] = []
    ai_explanation: Optional[AIExplanationResponse] = None
    affected_components: list[AffectedComponentResponse]

