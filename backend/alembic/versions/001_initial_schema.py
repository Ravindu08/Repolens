"""Initial database schema.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-08-30 10:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create initial database schema."""
    # Create repositories table
    op.create_table(
        "repositories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("owner", sa.String(255), nullable=False),
        sa.Column("github_url", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("last_scanned_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("github_url"),
    )
    op.create_index("ix_repositories_owner", "repositories", ["owner"])
    op.create_index("ix_repositories_github_url", "repositories", ["github_url"])

    # Create scans table
    op.create_table(
        "scans",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repository_id", sa.Integer(), nullable=False),
        sa.Column("commit_sha", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scans_repository_id", "scans", ["repository_id"])
    op.create_index("ix_scans_status", "scans", ["status"])
    op.create_index("ix_scans_created_at", "scans", ["created_at"])

    # Create files table
    op.create_table(
        "files",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repository_id", sa.Integer(), nullable=False),
        sa.Column("scan_id", sa.Integer(), nullable=False),
        sa.Column("path", sa.String(500), nullable=False),
        sa.Column("language", sa.String(50), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"]),
        sa.ForeignKeyConstraint(["scan_id"], ["scans.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_files_repository_id", "files", ["repository_id"])
    op.create_index("ix_files_scan_id", "files", ["scan_id"])
    op.create_index("ix_files_path", "files", ["path"])
    op.create_index("ix_files_language", "files", ["language"])

    # Create symbols table
    op.create_table(
        "symbols",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("file_id", sa.Integer(), nullable=False),
        sa.Column("scan_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("line_start", sa.Integer(), nullable=False),
        sa.Column("line_end", sa.Integer(), nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["file_id"], ["files.id"]),
        sa.ForeignKeyConstraint(["scan_id"], ["scans.id"]),
        sa.ForeignKeyConstraint(["parent_id"], ["symbols.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_symbols_file_id", "symbols", ["file_id"])
    op.create_index("ix_symbols_scan_id", "symbols", ["scan_id"])
    op.create_index("ix_symbols_name", "symbols", ["name"])
    op.create_index("ix_symbols_type", "symbols", ["type"])
    op.create_index("ix_symbols_parent_id", "symbols", ["parent_id"])

    # Create dependency_edges table
    op.create_table(
        "dependency_edges",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("scan_id", sa.Integer(), nullable=False),
        sa.Column("source_symbol_id", sa.Integer(), nullable=True),
        sa.Column("target_symbol_id", sa.Integer(), nullable=True),
        sa.Column("edge_type", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["scan_id"], ["scans.id"]),
        sa.ForeignKeyConstraint(["source_symbol_id"], ["symbols.id"]),
        sa.ForeignKeyConstraint(["target_symbol_id"], ["symbols.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dependency_edges_scan_id", "dependency_edges", ["scan_id"])
    op.create_index("ix_dependency_edges_source_symbol_id", "dependency_edges", ["source_symbol_id"])
    op.create_index("ix_dependency_edges_target_symbol_id", "dependency_edges", ["target_symbol_id"])
    op.create_index("ix_dependency_edges_edge_type", "dependency_edges", ["edge_type"])


def downgrade() -> None:
    """Drop initial database schema."""
    op.drop_index("ix_dependency_edges_edge_type")
    op.drop_index("ix_dependency_edges_target_symbol_id")
    op.drop_index("ix_dependency_edges_source_symbol_id")
    op.drop_index("ix_dependency_edges_scan_id")
    op.drop_table("dependency_edges")

    op.drop_index("ix_symbols_parent_id")
    op.drop_index("ix_symbols_type")
    op.drop_index("ix_symbols_name")
    op.drop_index("ix_symbols_scan_id")
    op.drop_index("ix_symbols_file_id")
    op.drop_table("symbols")

    op.drop_index("ix_files_language")
    op.drop_index("ix_files_path")
    op.drop_index("ix_files_scan_id")
    op.drop_index("ix_files_repository_id")
    op.drop_table("files")

    op.drop_index("ix_scans_created_at")
    op.drop_index("ix_scans_status")
    op.drop_index("ix_scans_repository_id")
    op.drop_table("scans")

    op.drop_index("ix_repositories_github_url")
    op.drop_index("ix_repositories_owner")
    op.drop_table("repositories")
