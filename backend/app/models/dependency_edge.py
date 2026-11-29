"""DependencyEdge model for symbol dependencies."""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import String, DateTime, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class EdgeType(str, Enum):
    """Dependency edge type enumeration."""

    IMPORT = "import"
    CALL = "call"
    INHERITANCE = "inheritance"
    IMPLEMENTS = "implements"
    USES = "uses"


class DependencyEdge(Base):
    """Dependency relationship between symbols."""

    __tablename__ = "dependency_edges"

    id: Mapped[int] = mapped_column(primary_key=True)
    scan_id: Mapped[int] = mapped_column(ForeignKey("scans.id"), nullable=False)
    source_symbol_id: Mapped[Optional[int]] = mapped_column(ForeignKey("symbols.id"), nullable=True)
    target_symbol_id: Mapped[Optional[int]] = mapped_column(ForeignKey("symbols.id"), nullable=True)
    edge_type: Mapped[EdgeType] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)

    # Relationships
    scan: Mapped["Scan"] = relationship("Scan", back_populates="dependency_edges")
    source_symbol: Mapped[Optional["Symbol"]] = relationship(
        "Symbol", foreign_keys=[source_symbol_id], back_populates="outgoing_edges"
    )
    target_symbol: Mapped[Optional["Symbol"]] = relationship(
        "Symbol", foreign_keys=[target_symbol_id], back_populates="incoming_edges"
    )

    def __repr__(self) -> str:
        return f"<DependencyEdge {self.source_symbol_id} -> {self.target_symbol_id} ({self.edge_type})>"
