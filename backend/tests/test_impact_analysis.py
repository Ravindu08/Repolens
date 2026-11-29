"""Tests for Change Impact Analysis Engine."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base
from app.models import Repository, Scan, ScanStatus, File, Symbol, DependencyEdge, EdgeType, SymbolType
from app.analysis.impact_analysis.service import ImpactAnalysisService


def create_test_db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    return Session()


def setup_test_graph(db):
    """Sets up a test dependency graph:
    Repo
      └─ Scan
          ├─ File 1 (core.py)
          │    └─ Symbol 1: Database (class)
          │    └─ Symbol 2: connect (function)
          ├─ File 2 (service.py)
          │    └─ Symbol 3: UserService (class)
          ├─ File 3 (api.py)
          │    └─ Symbol 4: get_user (function)
    Edges:
      UserService (3) -> Database (1) [import]
      get_user (4) -> UserService (3) [call]
    """
    repo = Repository(name="test-repo", owner="test-owner", github_url="https://github.com/test/test")
    db.add(repo)
    db.commit()

    scan = Scan(repository_id=repo.id, commit_sha="abc123", status=ScanStatus.COMPLETED)
    db.add(scan)
    db.commit()

    f1 = File(repository_id=repo.id, scan_id=scan.id, path="core.py", language="python", size=100)
    f2 = File(repository_id=repo.id, scan_id=scan.id, path="service.py", language="python", size=100)
    f3 = File(repository_id=repo.id, scan_id=scan.id, path="api.py", language="python", size=100)
    db.add_all([f1, f2, f3])
    db.commit()

    s1 = Symbol(file_id=f1.id, scan_id=scan.id, name="Database", type=SymbolType.CLASS, line_start=1, line_end=20)
    s2 = Symbol(file_id=f1.id, scan_id=scan.id, name="connect", type=SymbolType.FUNCTION, line_start=22, line_end=30)
    s3 = Symbol(file_id=f2.id, scan_id=scan.id, name="UserService", type=SymbolType.CLASS, line_start=1, line_end=50)
    s4 = Symbol(file_id=f3.id, scan_id=scan.id, name="get_user", type=SymbolType.FUNCTION, line_start=1, line_end=15)
    db.add_all([s1, s2, s3, s4])
    db.commit()

    # UserService depends on Database
    e1 = DependencyEdge(scan_id=scan.id, source_symbol_id=s3.id, target_symbol_id=s1.id, edge_type=EdgeType.IMPORT)
    # get_user depends on UserService
    e2 = DependencyEdge(scan_id=scan.id, source_symbol_id=s4.id, target_symbol_id=s3.id, edge_type=EdgeType.CALL)
    db.add_all([e1, e2])
    db.commit()

    return scan, s1, s2, s3, s4, f1, f2, f3


def test_symbol_impact_direct_and_transitive():
    db = create_test_db()
    scan, s1, s2, s3, s4, f1, f2, f3 = setup_test_graph(db)

    # When Database (s1) changes:
    # Direct dependent: UserService (s3) at depth 1
    # Transitive dependent: get_user (s4) at depth 2
    result = ImpactAnalysisService.analyze_impact(
        db=db,
        scan_id=scan.id,
        target_symbol_id=s1.id,
    )

    assert result["target_name"] == "Database"
    assert result["total_affected_symbols"] == 2
    assert result["total_affected_files"] == 2
    assert result["direct_dependents_count"] == 1
    assert result["indirect_dependents_count"] == 1
    assert result["max_depth"] == 2

    # Check affected components ordering & details
    comp_map = {c["symbol_name"]: c for c in result["affected_components"]}
    assert "UserService" in comp_map
    assert comp_map["UserService"]["depth"] == 1
    assert comp_map["UserService"]["is_direct"] is True
    assert comp_map["UserService"]["dependency_path"] == ["Database", "UserService"]

    assert "get_user" in comp_map
    assert comp_map["get_user"]["depth"] == 2
    assert comp_map["get_user"]["is_direct"] is False
    assert comp_map["get_user"]["dependency_path"] == ["Database", "UserService", "get_user"]


def test_symbol_impact_max_depth():
    db = create_test_db()
    scan, s1, s2, s3, s4, f1, f2, f3 = setup_test_graph(db)

    # Limit depth to 1 (only direct dependents)
    result = ImpactAnalysisService.analyze_impact(
        db=db,
        scan_id=scan.id,
        target_symbol_id=s1.id,
        max_depth=1,
    )

    assert result["total_affected_symbols"] == 1
    assert result["affected_components"][0]["symbol_name"] == "UserService"
    assert result["max_depth"] == 1


def test_file_impact():
    db = create_test_db()
    scan, s1, s2, s3, s4, f1, f2, f3 = setup_test_graph(db)

    # When core.py (f1) changes, it contains Database, which affects UserService & get_user
    result = ImpactAnalysisService.analyze_impact(
        db=db,
        scan_id=scan.id,
        target_file_id=f1.id,
    )

    assert result["target_name"] == "core.py"
    assert result["target_type"] == "file"
    assert result["total_affected_symbols"] == 2
    assert result["total_affected_files"] == 2


def test_circular_dependency_handling():
    db = create_test_db()
    scan, s1, s2, s3, s4, f1, f2, f3 = setup_test_graph(db)

    # Add circular edge: Database (s1) -> get_user (s4)
    circle_edge = DependencyEdge(scan_id=scan.id, source_symbol_id=s1.id, target_symbol_id=s4.id, edge_type=EdgeType.CALL)
    db.add(circle_edge)
    db.commit()

    # Traversal should not enter an infinite loop
    result = ImpactAnalysisService.analyze_impact(
        db=db,
        scan_id=scan.id,
        target_symbol_id=s1.id,
    )
    assert result["total_affected_symbols"] == 2
