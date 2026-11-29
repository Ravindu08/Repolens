"""Scan model for repository analysis runs."""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import String, DateTime, func, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class ScanStatus(str, Enum):
    """Scan status enumeration."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class Scan(Base):
    """Repository analysis scan."""

    __tablename__ = "scans"

    id: Mapped[int] = mapped_column(primary_key=True)
    repository_id: Mapped[int] = mapped_column(ForeignKey("repositories.id"), nullable=False)
    commit_sha: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[ScanStatus] = mapped_column(String(20), default=ScanStatus.PENDING, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    
    # Statistics
    total_files: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    analyzed_files: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skipped_files: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_symbols: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_dependencies: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    languages_detected: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    
    # Error handling
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    repository: Mapped["Repository"] = relationship("Repository", back_populates="scans")
    files: Mapped[list["File"]] = relationship("File", back_populates="scan", cascade="all, delete-orphan")
    symbols: Mapped[list["Symbol"]] = relationship("Symbol", back_populates="scan", cascade="all, delete-orphan")
    dependency_edges: Mapped[list["DependencyEdge"]] = relationship(
        "DependencyEdge", back_populates="scan", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Scan {self.id} ({self.status})>"
