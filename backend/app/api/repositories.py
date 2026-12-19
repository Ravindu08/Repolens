"""Repository API endpoints."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Repository, Scan, ScanStatus, File, Symbol, DependencyEdge
from app.schemas import (
    RepositoryCreate,
    RepositoryResponse,
    ScanCreate,
    ScanResponse,
    DependencyGraphResponse,
    DependencyNode,
    DependencyEdgeResponse,
    ImpactAnalysisRequest,
    ImpactAnalysisResponse,
)
from app.services.repository_service import RepositoryIngestionService
from app.services.scan_execution_service import ScanExecutionService
from app.services.scan_progress import get_scan_progress
from app.analysis.impact_analysis import ImpactAnalysisService
from app.analysis.ai_explanation import AIExplanationService


router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.post("", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
def create_repository(
    repo_data: RepositoryCreate,
    db: Session = Depends(get_db),
) -> RepositoryResponse:
    """Create a new repository."""
    try:
        RepositoryIngestionService.parse_github_url(repo_data.github_url)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    existing = (
        db.query(Repository)
        .filter(Repository.github_url == repo_data.github_url)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Repository already exists",
        )

    repo = RepositoryIngestionService.create_repository(
        db,
        repo_data.github_url,
        repo_data.description,
    )

    return RepositoryResponse.model_validate(repo)


@router.get("", response_model=list[RepositoryResponse])
def list_repositories(
    db: Session = Depends(get_db),
) -> list[RepositoryResponse]:
    """List all repositories."""
    repos = db.query(Repository).order_by(Repository.created_at.desc()).all()
    return [RepositoryResponse.model_validate(repo) for repo in repos]


@router.get("/{repository_id}", response_model=RepositoryResponse)
def get_repository(
    repository_id: int,
    db: Session = Depends(get_db),
) -> RepositoryResponse:
    """Get a repository by ID."""
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found",
        )
    return RepositoryResponse.model_validate(repo)


@router.delete("/{repository_id}", status_code=status.HTTP_200_OK)
def delete_repository(
    repository_id: int,
    db: Session = Depends(get_db),
) -> dict:
    """Delete a repository and all associated scan data."""
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found",
        )

    scan_ids = [s.id for s in db.query(Scan.id).filter(Scan.repository_id == repository_id).all()]
    if scan_ids:
        db.query(DependencyEdge).filter(DependencyEdge.scan_id.in_(scan_ids)).delete(synchronize_session=False)
        db.query(Symbol).filter(Symbol.scan_id.in_(scan_ids)).delete(synchronize_session=False)

    db.delete(repo)
    db.commit()
    return {"status": "deleted", "repository_id": repository_id}


@router.post("/{repository_id}/scan", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
def trigger_scan(
    repository_id: int,
    scan_data: ScanCreate,
    db: Session = Depends(get_db),
) -> ScanResponse:
    """Trigger a repository scan."""
    try:
        scan = ScanExecutionService.execute_scan(
            db, repository_id, scan_data.commit_sha
        )
        return ScanResponse.model_validate(scan)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Scan execution failed: {str(e)}",
        )


@router.get("/{repository_id}/scan-progress", response_model=dict)
def get_repository_scan_progress(repository_id: int) -> dict:
    """Get live scan progress for a repository."""
    return get_scan_progress(repository_id)


@router.get("/{repository_id}/scans", response_model=list[ScanResponse])
def list_repository_scans(
    repository_id: int,
    db: Session = Depends(get_db),
) -> list[ScanResponse]:
    """List all scans for a repository."""
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found",
        )

    scans = db.query(Scan).filter(Scan.repository_id == repository_id).order_by(Scan.created_at.desc()).all()
    return [ScanResponse.model_validate(scan) for scan in scans]


@router.get("/scans/{scan_id}", response_model=ScanResponse)
def get_scan(
    scan_id: int,
    db: Session = Depends(get_db),
) -> ScanResponse:
    """Get scan details."""
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found",
        )
    return ScanResponse.model_validate(scan)


@router.get("/{repository_id}/files", response_model=list[dict])
def list_repository_files(
    repository_id: int,
    scan_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[dict]:
    """List files in a repository."""
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found",
        )

    if scan_id:
        files = db.query(File).filter(
            File.repository_id == repository_id,
            File.scan_id == scan_id
        ).order_by(File.path).all()
    else:
        latest_scan = (
            db.query(Scan)
            .filter(
                Scan.repository_id == repository_id,
                Scan.status == ScanStatus.COMPLETED
            )
            .order_by(Scan.created_at.desc())
            .first()
        )

        if not latest_scan:
            return []

        files = db.query(File).filter(File.scan_id == latest_scan.id).order_by(File.path).all()

    return [
        {
            "id": f.id,
            "path": f.path,
            "language": f.language,
            "size": f.size,
            "symbols_count": len(f.symbols),
        }
        for f in files
    ]


@router.get("/{repository_id}/symbols", response_model=list[dict])
def list_repository_symbols(
    repository_id: int,
    scan_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[dict]:
    """List symbols in a repository."""
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found",
        )

    if scan_id:
        symbols = (
            db.query(Symbol)
            .filter(Symbol.scan_id == scan_id)
            .order_by(Symbol.name)
            .all()
        )
    else:
        latest_scan = (
            db.query(Scan)
            .filter(
                Scan.repository_id == repository_id,
                Scan.status == ScanStatus.COMPLETED
            )
            .order_by(Scan.created_at.desc())
            .first()
        )

        if not latest_scan:
            return []

        symbols = (
            db.query(Symbol)
            .filter(Symbol.scan_id == latest_scan.id)
            .order_by(Symbol.name)
            .all()
        )

    return [
        {
            "id": s.id,
            "name": s.name,
            "type": s.type,
            "file_path": s.file.path if s.file else None,
            "line_start": s.line_start,
            "line_end": s.line_end,
            "parent_symbol": s.parent.name if s.parent else None,
        }
        for s in symbols
    ]


@router.get("/{repository_id}/graph", response_model=DependencyGraphResponse)
def get_dependency_graph(
    repository_id: int,
    scan_id: int | None = None,
    db: Session = Depends(get_db),
) -> DependencyGraphResponse:
    """Get dependency graph for a repository."""
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found",
        )

    if scan_id:
        symbols = db.query(Symbol).filter(Symbol.scan_id == scan_id).all()
        edges = db.query(DependencyEdge).filter(DependencyEdge.scan_id == scan_id).all()
    else:
        latest_scan = (
            db.query(Scan)
            .filter(
                Scan.repository_id == repository_id,
                Scan.status == ScanStatus.COMPLETED
            )
            .order_by(Scan.created_at.desc())
            .first()
        )

        if not latest_scan:
            return DependencyGraphResponse(nodes=[], edges=[])

        symbols = db.query(Symbol).filter(Symbol.scan_id == latest_scan.id).all()
        edges = db.query(DependencyEdge).filter(DependencyEdge.scan_id == latest_scan.id).all()

    nodes = [
        DependencyNode(
            id=s.id,
            name=s.name,
            type=s.type,
            path=s.file.path if s.file else "unknown",
        )
        for s in symbols
    ]

    graph_edges = [
        DependencyEdgeResponse(
            id=e.id,
            source_symbol_id=e.source_symbol_id,
            target_symbol_id=e.target_symbol_id,
            edge_type=e.edge_type,
            created_at=e.created_at,
        )
        for e in edges
    ]

    return DependencyGraphResponse(nodes=nodes, edges=graph_edges)


@router.post("/{repository_id}/impact-analysis", response_model=ImpactAnalysisResponse)
def analyze_change_impact(
    repository_id: int,
    request: ImpactAnalysisRequest,
    scan_id: int | None = None,
    db: Session = Depends(get_db),
) -> ImpactAnalysisResponse:
    """Analyze the downstream impact of changing a symbol or file.

    Identifies which components, files, and modules may be affected,
    tracing direct and indirect dependency paths.
    """
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found",
        )

    # Determine which scan to analyze
    target_scan_id = scan_id
    if not target_scan_id:
        latest_scan = (
            db.query(Scan)
            .filter(
                Scan.repository_id == repository_id,
                Scan.status == ScanStatus.COMPLETED,
            )
            .order_by(Scan.created_at.desc())
            .first()
        )
        if not latest_scan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No completed scan found for this repository",
            )
        target_scan_id = latest_scan.id

    # If file_path was provided instead of file_id, resolve it
    target_file_id = request.file_id
    if not target_file_id and request.file_path:
        # Match normalized path
        matching_file = (
            db.query(File)
            .filter(
                File.scan_id == target_scan_id,
                File.path.ilike(f"%{request.file_path.replace('/', '%')}%")
            )
            .first()
        )
        if matching_file:
            target_file_id = matching_file.id
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File '{request.file_path}' not found in scan",
            )

    if not request.symbol_id and not target_file_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either symbol_id, file_id, or file_path must be provided",
        )

    try:
        result = ImpactAnalysisService.analyze_impact(
            db=db,
            scan_id=target_scan_id,
            target_symbol_id=request.symbol_id,
            target_file_id=target_file_id,
            max_depth=request.max_depth,
        )
        # Generate grounded AI architectural explanation
        ai_explanation = AIExplanationService.explain_impact(result)
        result["ai_explanation"] = ai_explanation

        return ImpactAnalysisResponse.model_validate(result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
