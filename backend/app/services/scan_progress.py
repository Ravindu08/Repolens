"""In-memory live scan progress tracker for real-time UI feedback."""
from collections import deque
from threading import Lock
from typing import Any

_progress_lock = Lock()
_scan_progress: dict[int, dict[str, Any]] = {}


def reset_scan_progress(repository_id: int, repo_name: str = "") -> None:
    """Initialize fresh scan progress state for a repository."""
    with _progress_lock:
        _scan_progress[repository_id] = {
            "repository_id": repository_id,
            "repo_name": repo_name,
            "status": "in_progress",
            "stage": "cloning",
            "message": "Cloning repository from GitHub...",
            "current_file": None,
            "scanned_files": 0,
            "total_files": 0,
            "symbols_found": 0,
            "dependencies_found": 0,
            "recent_files": deque(maxlen=12),
        }


def update_scan_progress(
    repository_id: int,
    *,
    status: str | None = None,
    stage: str | None = None,
    message: str | None = None,
    current_file: str | None = None,
    scanned_files: int | None = None,
    total_files: int | None = None,
    symbols_found: int | None = None,
    dependencies_found: int | None = None,
    recent_file: str | None = None,
) -> None:
    """Update live scan progress fields for a repository."""
    with _progress_lock:
        state = _scan_progress.get(repository_id)
        if state is None:
            state = {
                "repository_id": repository_id,
                "repo_name": "",
                "status": "in_progress",
                "stage": "cloning",
                "message": "",
                "current_file": None,
                "scanned_files": 0,
                "total_files": 0,
                "symbols_found": 0,
                "dependencies_found": 0,
                "recent_files": deque(maxlen=12),
            }
            _scan_progress[repository_id] = state

        if status is not None:
            state["status"] = status
        if stage is not None:
            state["stage"] = stage
        if message is not None:
            state["message"] = message
        if current_file is not None:
            state["current_file"] = current_file
        if scanned_files is not None:
            state["scanned_files"] = scanned_files
        if total_files is not None:
            state["total_files"] = total_files
        if symbols_found is not None:
            state["symbols_found"] = symbols_found
        if dependencies_found is not None:
            state["dependencies_found"] = dependencies_found
        if recent_file is not None and recent_file not in state["recent_files"]:
            state["recent_files"].append(recent_file)


def get_scan_progress(repository_id: int) -> dict[str, Any]:
    """Return a JSON-serializable snapshot of scan progress."""
    with _progress_lock:
        state = _scan_progress.get(repository_id)
        if not state:
            return {
                "repository_id": repository_id,
                "repo_name": "",
                "status": "idle",
                "stage": "idle",
                "message": "",
                "current_file": None,
                "scanned_files": 0,
                "total_files": 0,
                "symbols_found": 0,
                "dependencies_found": 0,
                "recent_files": [],
            }
        return {
            **state,
            "recent_files": list(state["recent_files"]),
        }
