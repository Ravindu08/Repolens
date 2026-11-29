"""Tests for Deterministic Risk Scoring Engine."""
from app.analysis.risk_scoring.service import RiskScoringService, RiskLevel


def test_low_risk_calculation():
    """Test safe, localized change calculation."""
    res = RiskScoringService.calculate_risk(
        target_name="format_date",
        target_type="function",
        target_path="utils/helpers.py",
        total_affected_symbols=1,
        total_affected_files=1,
        direct_dependents_count=1,
        indirect_dependents_count=0,
        max_depth=1,
        affected_components=[{"symbol_name": "render_card", "file_path": "utils/helpers.py"}],
    )

    assert res["risk_level"] == RiskLevel.LOW.value
    assert res["risk_score"] < 30
    assert len(res["risk_factors"]) > 0
    assert any("Low direct fan-out" in f for f in res["risk_factors"])


def test_high_critical_risk_calculation():
    """Test foundational core module with high fan-out and multi-file cascade."""
    res = RiskScoringService.calculate_risk(
        target_name="Database",
        target_type="class",
        target_path="databases/core.py",
        total_affected_symbols=8,
        total_affected_files=7,
        direct_dependents_count=7,
        indirect_dependents_count=1,
        max_depth=2,
        affected_components=[],
    )

    # 30 (fan-out > 5) + 25 (files >= 5) + 12 (depth 2) + 10 (core kw) + 10 (class) = 87 -> CRITICAL
    assert res["risk_level"] in (RiskLevel.HIGH.value, RiskLevel.CRITICAL.value)
    assert res["risk_score"] >= 70
    assert any("High direct fan-out" in f for f in res["risk_factors"])
    assert any("foundational/core" in f for f in res["risk_factors"])
    assert len(res["recommended_actions"]) > 0


def test_security_module_risk_boost():
    """Test that auth/security keyword in target path boosts risk score."""
    res = RiskScoringService.calculate_risk(
        target_name="validate_jwt_token",
        target_type="function",
        target_path="app/auth/security.py",
        total_affected_symbols=3,
        total_affected_files=3,
        direct_dependents_count=3,
        indirect_dependents_count=0,
        max_depth=1,
        affected_components=[],
    )

    # Has +15 security bonus
    assert any("security/authentication" in f for f in res["risk_factors"])
    assert res["risk_score"] >= 40
