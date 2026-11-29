"""Add scan statistics and error tracking.

Revision ID: 002_add_scan_statistics
Revises: 001_initial_schema
Create Date: 2026-08-30 11:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "002_add_scan_statistics"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add scan statistics and error tracking columns."""
    op.add_column("scans", sa.Column("total_files", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("scans", sa.Column("analyzed_files", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("scans", sa.Column("skipped_files", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("scans", sa.Column("total_symbols", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("scans", sa.Column("total_dependencies", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("scans", sa.Column("languages_detected", sa.String(255), nullable=False, server_default=""))
    op.add_column("scans", sa.Column("error_message", sa.Text(), nullable=True))


def downgrade() -> None:
    """Remove scan statistics and error tracking columns."""
    op.drop_column("scans", "error_message")
    op.drop_column("scans", "languages_detected")
    op.drop_column("scans", "total_dependencies")
    op.drop_column("scans", "total_symbols")
    op.drop_column("scans", "skipped_files")
    op.drop_column("scans", "analyzed_files")
    op.drop_column("scans", "total_files")
