"""Change Impact Analysis Service.

Performs deterministic dependency graph traversal to determine downstream
components affected when a specific symbol or file is modified.
"""
from collections import deque
from typing import Optional, Any
from sqlalchemy.orm import Session

from app.models import Symbol, DependencyEdge, File, Scan, ScanStatus
from app.analysis.risk_scoring import RiskScoringService


class ImpactAnalysisService:
    """Deterministic Change Impact Analysis Engine."""

    @staticmethod
    def analyze_impact(
        db: Session,
        scan_id: int,
        target_symbol_id: Optional[int] = None,
        target_file_id: Optional[int] = None,
        max_depth: int = 10,
    ) -> dict[str, Any]:
        """Analyze the downstream impact of changing a symbol or file.

        Traverses reverse dependency edges (who depends on the target).

        Args:
            db: Database session
            scan_id: ID of the scan
            target_symbol_id: Target symbol to analyze
            target_file_id: Target file to analyze (if analyzing whole file)
            max_depth: Maximum traversal depth (default: 10)

        Returns:
            Dictionary with structured impact analysis results
        """
        if target_symbol_id:
            return ImpactAnalysisService._analyze_symbol_impact(
                db=db,
                scan_id=scan_id,
                symbol_id=target_symbol_id,
                max_depth=max_depth,
            )
        elif target_file_id:
            return ImpactAnalysisService._analyze_file_impact(
                db=db,
                scan_id=scan_id,
                file_id=target_file_id,
                max_depth=max_depth,
            )
        else:
            raise ValueError("Either target_symbol_id or target_file_id must be provided")

    @staticmethod
    def _analyze_symbol_impact(
        db: Session,
        scan_id: int,
        symbol_id: int,
        max_depth: int = 10,
    ) -> dict[str, Any]:
        """Traverse graph starting from a specific target symbol."""
        target_symbol = (
            db.query(Symbol)
            .filter(Symbol.id == symbol_id, Symbol.scan_id == scan_id)
            .first()
        )
        if not target_symbol:
            raise ValueError(f"Symbol {symbol_id} not found in scan {scan_id}")

        target_file_path = target_symbol.file.path if target_symbol.file else "unknown"

        # Pre-load all edges for this scan to traverse in-memory quickly
        edges = (
            db.query(DependencyEdge)
            .filter(DependencyEdge.scan_id == scan_id)
            .all()
        )

        # Build reverse adjacency map: target_symbol_id -> list of (source_symbol_id, edge_type)
        reverse_graph: dict[int, list[tuple[int, str]]] = {}
        for edge in edges:
            if edge.target_symbol_id and edge.source_symbol_id:
                reverse_graph.setdefault(edge.target_symbol_id, []).append(
                    (edge.source_symbol_id, edge.edge_type.value if hasattr(edge.edge_type, 'value') else str(edge.edge_type))
                )

        # Pre-load symbols for rapid lookup
        symbols_by_id = {
            s.id: s
            for s in db.query(Symbol).filter(Symbol.scan_id == scan_id).all()
        }

        # BFS queue: (current_symbol_id, current_depth, path_names)
        queue: deque[tuple[int, int, list[str]]] = deque([
            (symbol_id, 0, [target_symbol.name])
        ])
        visited: set[int] = {symbol_id}

        affected_components: list[dict[str, Any]] = []
        affected_files: set[str] = set()
        max_depth_reached = 0

        while queue:
            curr_id, curr_depth, path = queue.popleft()

            if curr_depth >= max_depth:
                continue

            dependents = reverse_graph.get(curr_id, [])
            for dep_id, edge_type in dependents:
                if dep_id in visited:
                    continue

                visited.add(dep_id)
                dep_symbol = symbols_by_id.get(dep_id)
                if not dep_symbol:
                    continue

                next_depth = curr_depth + 1
                max_depth_reached = max(max_depth_reached, next_depth)
                file_path = dep_symbol.file.path if dep_symbol.file else "unknown"
                affected_files.add(file_path)

                new_path = path + [dep_symbol.name]
                is_direct = next_depth == 1

                reasons = []
                if is_direct:
                    reasons.append(
                        f"Directly {edge_type}s '{target_symbol.name}' from {file_path}"
                    )
                else:
                    reasons.append(
                        f"Indirectly depends on '{target_symbol.name}' via {' -> '.join(new_path[:-1])}"
                    )

                affected_components.append({
                    "symbol_id": dep_symbol.id,
                    "symbol_name": dep_symbol.name,
                    "symbol_type": dep_symbol.type.value if hasattr(dep_symbol.type, 'value') else str(dep_symbol.type),
                    "file_path": file_path,
                    "depth": next_depth,
                    "is_direct": is_direct,
                    "dependency_path": new_path,
                    "reasons": reasons,
                })

                queue.append((dep_id, next_depth, new_path))

        direct_count = sum(1 for c in affected_components if c["is_direct"])
        indirect_count = len(affected_components) - direct_count

        risk_data = RiskScoringService.calculate_risk(
            target_name=target_symbol.name,
            target_type=target_symbol.type.value if hasattr(target_symbol.type, 'value') else str(target_symbol.type),
            target_path=target_file_path,
            total_affected_symbols=len(affected_components),
            total_affected_files=len(affected_files),
            direct_dependents_count=direct_count,
            indirect_dependents_count=indirect_count,
            max_depth=max_depth_reached,
            affected_components=affected_components,
        )

        return {
            "target_id": target_symbol.id,
            "target_name": target_symbol.name,
            "target_type": "symbol",
            "target_path": target_file_path,
            "total_affected_symbols": len(affected_components),
            "total_affected_files": len(affected_files),
            "direct_dependents_count": direct_count,
            "indirect_dependents_count": indirect_count,
            "max_depth": max_depth_reached,
            "risk_score": risk_data["risk_score"],
            "risk_level": risk_data["risk_level"],
            "risk_factors": risk_data["risk_factors"],
            "recommended_actions": risk_data["recommended_actions"],
            "affected_components": affected_components,
        }

    @staticmethod
    def _analyze_file_impact(
        db: Session,
        scan_id: int,
        file_id: int,
        max_depth: int = 10,
    ) -> dict[str, Any]:
        """Traverse graph starting from all symbols belonging to a target file."""
        target_file = (
            db.query(File)
            .filter(File.id == file_id, File.scan_id == scan_id)
            .first()
        )
        if not target_file:
            raise ValueError(f"File {file_id} not found in scan {scan_id}")

        file_symbols = (
            db.query(Symbol)
            .filter(Symbol.file_id == file_id, Symbol.scan_id == scan_id)
            .all()
        )

        all_affected: dict[int, dict[str, Any]] = {}
        max_depth_reached = 0

        for sym in file_symbols:
            sym_impact = ImpactAnalysisService._analyze_symbol_impact(
                db=db,
                scan_id=scan_id,
                symbol_id=sym.id,
                max_depth=max_depth,
            )
            max_depth_reached = max(max_depth_reached, sym_impact["max_depth"])

            for comp in sym_impact["affected_components"]:
                c_id = comp["symbol_id"]
                if c_id not in all_affected or comp["depth"] < all_affected[c_id]["depth"]:
                    all_affected[c_id] = comp

        affected_list = sorted(all_affected.values(), key=lambda x: x["depth"])
        affected_files = {c["file_path"] for c in affected_list}
        direct_count = sum(1 for c in affected_list if c["is_direct"])
        indirect_count = len(affected_list) - direct_count

        risk_data = RiskScoringService.calculate_risk(
            target_name=target_file.path,
            target_type="file",
            target_path=target_file.path,
            total_affected_symbols=len(affected_list),
            total_affected_files=len(affected_files),
            direct_dependents_count=direct_count,
            indirect_dependents_count=indirect_count,
            max_depth=max_depth_reached,
            affected_components=affected_list,
        )

        return {
            "target_id": target_file.id,
            "target_name": target_file.path,
            "target_type": "file",
            "target_path": target_file.path,
            "total_affected_symbols": len(affected_list),
            "total_affected_files": len(affected_files),
            "direct_dependents_count": direct_count,
            "indirect_dependents_count": indirect_count,
            "max_depth": max_depth_reached,
            "risk_score": risk_data["risk_score"],
            "risk_level": risk_data["risk_level"],
            "risk_factors": risk_data["risk_factors"],
            "recommended_actions": risk_data["recommended_actions"],
            "affected_components": affected_list,
        }
