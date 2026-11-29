"""Symbol model for code symbols (functions, classes, etc.)."""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import String, Integer, DateTime, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class SymbolType(str, Enum):
    """Symbol type enumeration."""

    FUNCTION = "function"
    CLASS = "class"
    METHOD = "method"
    IMPORT = "import"
    VARIABLE = "variable"
    ASYNC_FUNCTION = "async_function"
    ASYNC_METHOD = "async_method"


class Symbol(Base):
    """Code symbol (function, class, method, etc.)."""

    __tablename__ = "symbols"

    id: Mapped[int] = mapped_column(primary_key=True)
    file_id: Mapped[int] = mapped_column(ForeignKey("files.id"), nullable=False)
    scan_id: Mapped[int] = mapped_column(ForeignKey("scans.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[SymbolType] = mapped_column(String(50), nullable=False)
    line_start: Mapped[int] = mapped_column(Integer, nullable=False)
    line_end: Mapped[int] = mapped_column(Integer, nullable=False)
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("symbols.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)

    # Relationships
    file: Mapped["File"] = relationship("File", back_populates="symbols")
    scan: Mapped["Scan"] = relationship("Scan", back_populates="symbols")
    parent: Mapped[Optional["Symbol"]] = relationship(
        "Symbol", remote_side=[id], backref="children", foreign_keys=[parent_id]
    )
    outgoing_edges: Mapped[list["DependencyEdge"]] = relationship(
        "DependencyEdge", foreign_keys="DependencyEdge.source_symbol_id", back_populates="source_symbol"
    )
    incoming_edges: Mapped[list["DependencyEdge"]] = relationship(
        "DependencyEdge", foreign_keys="DependencyEdge.target_symbol_id", back_populates="target_symbol"
    )

    def __repr__(self) -> str:
        return f"<Symbol {self.name} ({self.type})>"
