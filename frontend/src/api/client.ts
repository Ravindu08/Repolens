import {
  Repository,
  Scan,
  FileItem,
  SymbolItem,
  DependencyGraph,
  ImpactAnalysisResult,
  ScanProgress,
} from "../types";

const API_BASE = "http://127.0.0.1:8001/repositories";

export async function fetchRepositories(): Promise<Repository[]> {
  const res = await fetch(`${API_BASE}`);
  if (!res.ok) throw new Error("Failed to fetch repositories");
  return res.json();
}

export async function createRepository(github_url: string, description?: string): Promise<Repository> {
  const res = await fetch(`${API_BASE}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ github_url, description }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Failed to create repository" }));
    throw new Error(err.detail || "Failed to create repository");
  }
  return res.json();
}

export async function deleteRepository(repoId: number): Promise<void> {
  const res = await fetch(`${API_BASE}/${repoId}`, {
    method: "DELETE",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Failed to delete repository" }));
    throw new Error(err.detail || "Failed to delete repository");
  }
}

export async function triggerScan(repoId: number, commit_sha: string = "HEAD"): Promise<Scan> {
  const res = await fetch(`${API_BASE}/${repoId}/scan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ commit_sha }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Scan failed" }));
    throw new Error(err.detail || "Scan failed");
  }
  return res.json();
}

export async function fetchScans(repoId: number): Promise<Scan[]> {
  const res = await fetch(`${API_BASE}/${repoId}/scans`);
  if (!res.ok) throw new Error("Failed to fetch scans");
  return res.json();
}

export async function fetchScanProgress(repoId: number): Promise<ScanProgress> {
  const res = await fetch(`${API_BASE}/${repoId}/scan-progress`);
  if (!res.ok) throw new Error("Failed to fetch scan progress");
  return res.json();
}

export async function fetchFiles(repoId: number): Promise<FileItem[]> {
  const res = await fetch(`${API_BASE}/${repoId}/files`);
  if (!res.ok) throw new Error("Failed to fetch files");
  return res.json();
}

export async function fetchSymbols(repoId: number): Promise<SymbolItem[]> {
  const res = await fetch(`${API_BASE}/${repoId}/symbols`);
  if (!res.ok) throw new Error("Failed to fetch symbols");
  return res.json();
}

export async function fetchGraph(repoId: number): Promise<DependencyGraph> {
  const res = await fetch(`${API_BASE}/${repoId}/graph`);
  if (!res.ok) throw new Error("Failed to fetch dependency graph");
  return res.json();
}

export async function runImpactAnalysis(
  repoId: number,
  params: { symbol_id?: number; file_id?: number; file_path?: string; max_depth?: number }
): Promise<ImpactAnalysisResult> {
  const res = await fetch(`${API_BASE}/${repoId}/impact-analysis`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Impact analysis failed" }));
    throw new Error(err.detail || "Impact analysis failed");
  }
  return res.json();
}
