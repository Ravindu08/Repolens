export interface Repository {
  id: number;
  name: string;
  owner: string;
  github_url: string;
  description: string | null;
  created_at: string;
  updated_at: string;
  last_scanned_at: string | null;
}

export interface Scan {
  id: number;
  repository_id: number;
  commit_sha: string;
  status: "pending" | "in_progress" | "completed" | "failed";
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  total_files: number;
  analyzed_files: number;
  skipped_files: number;
  total_symbols: number;
  total_dependencies: number;
  languages_detected: string;
  error_message: string | null;
}

export interface SymbolItem {
  id: number;
  name: string;
  type: string;
  file_path: string | null;
  line_start: number;
  line_end: number;
  parent_symbol: string | null;
}

export interface FileItem {
  id: number;
  path: string;
  language: string;
  size: number;
  symbols_count: number;
}

export interface DependencyNode {
  id: number;
  name: string;
  type: string;
  path: string;
}

export interface DependencyEdge {
  id: number;
  source_symbol_id: number | null;
  target_symbol_id: number | null;
  edge_type: string;
  created_at?: string | null;
}

export interface DependencyGraph {
  nodes: DependencyNode[];
  edges: DependencyEdge[];
}

export interface AffectedComponent {
  symbol_id: number;
  symbol_name: string;
  symbol_type: string;
  file_path: string;
  depth: number;
  is_direct: boolean;
  dependency_path: string[];
  reasons: string[];
}

export interface AIExplanation {
  executive_summary: string;
  architectural_context: string;
  key_risks: string[];
  mitigation_plan: string[];
  is_live_llm: boolean;
}

export interface ImpactAnalysisResult {
  target_id: number;
  target_name: string;
  target_type: "symbol" | "file";
  target_path: string;
  total_affected_symbols: number;
  total_affected_files: number;
  direct_dependents_count: number;
  indirect_dependents_count: number;
  max_depth: number;
  risk_score: number;
  risk_level: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  risk_factors: string[];
  recommended_actions: string[];
  ai_explanation?: AIExplanation | null;
  affected_components: AffectedComponent[];
}

export interface ScanProgress {
  repository_id: number;
  repo_name: string;
  status: "idle" | "in_progress" | "completed" | "failed";
  stage: "idle" | "cloning" | "discovering" | "extracting_symbols" | "building_graph" | "completed" | "failed";
  message: string;
  current_file: string | null;
  scanned_files: number;
  total_files: number;
  symbols_found: number;
  dependencies_found: number;
  recent_files: string[];
}
