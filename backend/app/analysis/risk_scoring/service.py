"""Deterministic Risk Scoring Service.

Computes a transparent, explainable risk score (0-100) and risk level
(LOW, MEDIUM, HIGH, CRITICAL) based on dependency graph signals,
fan-out metrics, ripple depth, and module criticality.
"""
from typing import Any
from enum import Enum


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class RiskScoringService:
    """Calculates deterministic risk scores for code changes."""

    # Keywords that indicate sensitive or core components
    SECURITY_KEYWORDS = {"auth", "login", "token", "jwt", "crypto", "security", "password", "permission"}
    PAYMENT_KEYWORDS = {"pay", "payment", "checkout", "billing", "order", "invoice", "price"}
    CORE_KEYWORDS = {"core", "db", "database", "backend", "model", "schema", "base", "engine"}

    @classmethod
    def calculate_risk(
        cls,
        target_name: str,
        target_type: str,
        target_path: str,
        total_affected_symbols: int,
        total_affected_files: int,
        direct_dependents_count: int,
        indirect_dependents_count: int,
        max_depth: int,
        affected_components: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calculates risk score, level, factors, and recommendations.

        Args:
            target_name: Name of symbol or file
            target_type: 'symbol' or 'file'
            target_path: Path to target file
            total_affected_symbols: Total count of impacted symbols
            total_affected_files: Total count of impacted files
            direct_dependents_count: Number of direct dependents
            indirect_dependents_count: Number of transitive dependents
            max_depth: Deepest ripple depth
            affected_components: List of affected component dicts

        Returns:
            Dictionary with risk_score, risk_level, risk_factors, recommended_actions
        """
        score = 0
        risk_factors: list[str] = []
        recommended_actions: list[str] = []

        # 1. Direct Fan-Out Metric (Weight: up to 30 points)
        if direct_dependents_count == 0:
            score += 0
        elif direct_dependents_count <= 2:
            score += 10
            risk_factors.append(f"Low direct fan-out ({direct_dependents_count} direct dependent(s)).")
        elif direct_dependents_count <= 5:
            score += 20
            risk_factors.append(f"Moderate direct fan-out ({direct_dependents_count} direct dependents).")
        else:
            score += 30
            risk_factors.append(f"High direct fan-out ({direct_dependents_count} direct dependents depend on this target).")

        # 2. Blast Radius (Cross-file impact) (Weight: up to 25 points)
        if total_affected_files <= 1:
            score += 5
            risk_factors.append("Localized blast radius (confined to a single file).")
        elif total_affected_files <= 4:
            score += 15
            risk_factors.append(f"Cross-file impact ({total_affected_files} files affected).")
        else:
            score += 25
            risk_factors.append(f"Widespread blast radius ({total_affected_files} separate files affected across the repo).")

        # 3. Dependency Depth / Cascade Effect (Weight: up to 20 points)
        if max_depth == 0:
            score += 0
        elif max_depth == 1:
            score += 5
            risk_factors.append("Shallow impact chain (direct dependents only, depth 1).")
        elif max_depth == 2:
            score += 12
            risk_factors.append("Cascading impact (ripples 2 layers deep through the dependency graph).")
        else:
            score += 20
            risk_factors.append(f"Deep cascading ripple effect ({max_depth} layers deep in dependency chain).")

        # 4. Critical / Sensitive Module Exposure (Weight: up to 15 points)
        path_lower = target_path.lower()
        name_lower = target_name.lower()
        combined_text = f"{path_lower} {name_lower}"

        is_security = any(kw in combined_text for kw in cls.SECURITY_KEYWORDS)
        is_payment = any(kw in combined_text for kw in cls.PAYMENT_KEYWORDS)
        is_core = any(kw in combined_text for kw in cls.CORE_KEYWORDS)

        if is_security:
            score += 15
            risk_factors.append("Target resides in or relates to security/authentication logic.")
        elif is_payment:
            score += 15
            risk_factors.append("Target resides in or relates to financial/payment processing logic.")
        elif is_core:
            score += 10
            risk_factors.append(f"Target resides in foundational/core module ('{target_path}').")

        # 5. Component Type Structural Weight (Weight: up to 10 points)
        if target_type == "class":
            score += 10
            risk_factors.append("Modifying a class has higher risk due to internal state, methods, and polymorphism.")
        elif target_type == "file":
            score += 10
            risk_factors.append("Modifying an entire file affects all symbols declared within it.")
        elif target_type in ("function", "async_function"):
            score += 5

        # Bound score between 0 and 100
        final_score = min(100, max(0, score))

        # Determine Risk Level
        if final_score < 30:
            level = RiskLevel.LOW
        elif final_score < 60:
            level = RiskLevel.MEDIUM
        elif final_score < 80:
            level = RiskLevel.HIGH
        else:
            level = RiskLevel.CRITICAL

        # Generate Actionable Recommendations
        if final_score >= 80:
            recommended_actions.append("Critical risk: Architecture review required before merging.")
            recommended_actions.append("Verify public API backwards compatibility for breaking contract changes.")
        elif final_score >= 60:
            recommended_actions.append("High risk: Ensure thorough integration and regression test coverage.")

        if total_affected_files > 1:
            recommended_actions.append(f"Run tests across all {total_affected_files} affected files.")

        if indirect_dependents_count > 0:
            recommended_actions.append(f"Check {indirect_dependents_count} indirect downstream dependent(s) for unexpected regressions.")

        if not recommended_actions:
            recommended_actions.append("Low risk: Standard unit testing is sufficient.")

        return {
            "risk_score": final_score,
            "risk_level": level.value,
            "risk_factors": risk_factors,
            "recommended_actions": recommended_actions,
        }
