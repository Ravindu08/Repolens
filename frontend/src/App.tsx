import React, { useEffect, useState } from "react";
import {
  Repository,
  Scan,
  FileItem,
  SymbolItem,
  DependencyGraph,
  ImpactAnalysisResult,
  ScanProgress,
} from "./types";
import {
  fetchRepositories,
  createRepository,
  deleteRepository,
  triggerScan,
  fetchScans,
  fetchScanProgress,
  fetchFiles,
  fetchSymbols,
  fetchGraph,
  runImpactAnalysis,
} from "./api/client";
import { Header } from "./components/Header";
import { StatsCards } from "./components/StatsCards";
import { ImpactAnalysisView } from "./components/ImpactAnalysisView";
import { GraphView } from "./components/GraphView";
import { FilesView } from "./components/FilesView";
import { IngestModal } from "./components/IngestModal";
import { ScanProgressOverlay } from "./components/ScanProgressOverlay";

export default function App() {
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [selectedRepo, setSelectedRepo] = useState<Repository | null>(null);
  const [latestScan, setLatestScan] = useState<Scan | null>(null);
  const [files, setFiles] = useState<FileItem[]>([]);
  const [symbols, setSymbols] = useState<SymbolItem[]>([]);
  const [graph, setGraph] = useState<DependencyGraph | null>(null);
  const [impactResult, setImpactResult] = useState<ImpactAnalysisResult | null>(null);

  const [activeTab, setActiveTab] = useState<"impact" | "graph" | "files">("impact");
  const [scanning, setScanning] = useState(false);
  const [scanProgress, setScanProgress] = useState<ScanProgress | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [ingestModalOpen, setIngestModalOpen] = useState(false);
  const [pageLoading, setPageLoading] = useState(true);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  // Load repositories on startup
  useEffect(() => {
    loadRepositories();
  }, []);

  // When selected repo changes, load all its assets
  useEffect(() => {
    if (selectedRepo) {
      loadRepoDetails(selectedRepo.id);
    }
  }, [selectedRepo]);

  const loadRepositories = async () => {
    try {
      setPageLoading(true);
      setErrorBanner(null);
      const repos = await fetchRepositories();
      setRepositories(repos);
      if (repos.length > 0) {
        // Default to the repo with the most activity, e.g. databases if present
        const dbRepo = repos.find((r) => r.name.toLowerCase().includes("database")) || repos[repos.length - 1];
        setSelectedRepo(dbRepo);
      }
    } catch (err: any) {
      setErrorBanner(err.message || "Failed to connect to RepoLens backend on port 8001");
    } finally {
      setPageLoading(false);
    }
  };

  const loadRepoDetails = async (repoId: number) => {
    try {
      setErrorBanner(null);
      const [scansData, filesData, symbolsData, graphData] = await Promise.all([
        fetchScans(repoId).catch(() => []),
        fetchFiles(repoId).catch(() => []),
        fetchSymbols(repoId).catch(() => []),
        fetchGraph(repoId).catch(() => ({ nodes: [], edges: [] })),
      ]);

      const completed = scansData.find((s) => s.status === "completed") || scansData[0] || null;
      setLatestScan(completed);
      setFiles(filesData);
      setSymbols(symbolsData);
      setGraph(graphData);

      // Auto-run impact analysis on the most significant symbol (e.g. Database class if found)
      const notableSymbol =
        symbolsData.find((s) => s.name === "Database" || s.type === "class") || symbolsData[0];
      if (notableSymbol) {
        handleAnalyze({ symbol_id: notableSymbol.id });
      } else {
        setImpactResult(null);
      }
    } catch (err: any) {
      setErrorBanner(err.message || "Failed to load repository details");
    }
  };

  const handleIngest = async (githubUrl: string, description?: string) => {
    const newRepo = await createRepository(githubUrl, description);
    setRepositories((prev) => [...prev, newRepo]);
    setSelectedRepo(newRepo);
    setIngestModalOpen(false);
    // Trigger initial scan with live progress overlay
    await handleTriggerScan(newRepo.id);
  };

  const handleTriggerScan = async (repoId?: number) => {
    const targetId = repoId || selectedRepo?.id;
    if (!targetId) return;

    let pollTimer: number | undefined;

    try {
      setScanning(true);
      setScanProgress(null);
      setErrorBanner(null);

      pollTimer = window.setInterval(async () => {
        try {
          const prog = await fetchScanProgress(targetId);
          setScanProgress(prog);
        } catch {
          // Ignore transient polling errors while scan starts
        }
      }, 250);

      await triggerScan(targetId);
      const finalProg = await fetchScanProgress(targetId).catch(() => null);
      if (finalProg) setScanProgress(finalProg);
      await loadRepoDetails(targetId);
    } catch (err: any) {
      setErrorBanner(err.message || "Scan failed");
    } finally {
      if (pollTimer !== undefined) {
        window.clearInterval(pollTimer);
      }
      setScanning(false);
    }
  };

  const handleDeleteRepo = async () => {
    if (!selectedRepo) return;
    const confirmed = window.confirm(
      `Remove "${selectedRepo.owner}/${selectedRepo.name}" and all its scan data?`
    );
    if (!confirmed) return;

    try {
      setErrorBanner(null);
      await deleteRepository(selectedRepo.id);
      const remaining = repositories.filter((r) => r.id !== selectedRepo.id);
      setRepositories(remaining);
      if (remaining.length > 0) {
        setSelectedRepo(remaining[0]);
      } else {
        setSelectedRepo(null);
        setLatestScan(null);
        setFiles([]);
        setSymbols([]);
        setGraph(null);
        setImpactResult(null);
      }
    } catch (err: any) {
      setErrorBanner(err.message || "Failed to remove repository");
    }
  };

  const handleAnalyze = async (params: { symbol_id?: number; file_path?: string }) => {
    if (!selectedRepo) return;
    try {
      setAnalyzing(true);
      setErrorBanner(null);
      const res = await runImpactAnalysis(selectedRepo.id, params);
      setImpactResult(res);
    } catch (err: any) {
      setErrorBanner(err.message || "Impact analysis calculation failed");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSelectSymbolFromOtherView = (symbolId: number) => {
    setActiveTab("impact");
    handleAnalyze({ symbol_id: symbolId });
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans selection:bg-cyan-500 selection:text-white">
      {/* Header */}
      <Header
        repositories={repositories}
        selectedRepo={selectedRepo}
        onSelectRepo={setSelectedRepo}
        onOpenIngest={() => setIngestModalOpen(true)}
        onTriggerScan={() => handleTriggerScan()}
        onDeleteRepo={handleDeleteRepo}
        scanning={scanning}
      />

      {/* Main Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-8 space-y-8">
        {/* Error Alert */}
        {errorBanner && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center justify-between">
            <span>⚠ {errorBanner}</span>
            <button onClick={() => setErrorBanner(null)} className="text-slate-400 hover:text-white">
              ✕
            </button>
          </div>
        )}

        {pageLoading ? (
          <div className="flex flex-col items-center justify-center py-24 space-y-4 text-slate-400">
            <span className="w-8 h-8 rounded-full border-2 border-cyan-400 border-t-transparent animate-spin" />
            <p className="text-sm">Connecting to RepoLens backend...</p>
          </div>
        ) : !selectedRepo ? (
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-16 text-center space-y-4">
            <div className="w-16 h-16 rounded-2xl bg-cyan-500/10 text-cyan-400 text-3xl flex items-center justify-center mx-auto">
              🔍
            </div>
            <h2 className="text-2xl font-bold text-white">No Repositories Ingested</h2>
            <p className="text-sm text-slate-400 max-w-md mx-auto">
              Ingest a public GitHub repository to shallow clone, parse AST, and explore deterministic change impact.
            </p>
            <button
              onClick={() => setIngestModalOpen(true)}
              className="px-6 py-2.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-white font-bold text-xs shadow-lg shadow-cyan-500/20 transition"
            >
              + Ingest First Repository
            </button>
          </div>
        ) : (
          <>
            {/* Top Stats Overview */}
            <StatsCards repo={selectedRepo} latestScan={latestScan} graph={graph} />

            {/* Navigation Tabs */}
            <div className="border-b border-slate-800 flex items-center justify-between">
              <nav className="flex space-x-8" aria-label="Tabs">
                <button
                  onClick={() => setActiveTab("impact")}
                  className={`pb-4 text-sm font-bold border-b-2 transition flex items-center gap-2 ${
                    activeTab === "impact"
                      ? "border-cyan-400 text-cyan-400"
                      : "border-transparent text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <span>⚡ Change Impact & Risk Engine</span>
                  <span className="text-[10px] uppercase font-bold px-1.5 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800/60">
                    Core
                  </span>
                </button>

                <button
                  onClick={() => setActiveTab("graph")}
                  className={`pb-4 text-sm font-bold border-b-2 transition flex items-center gap-2 ${
                    activeTab === "graph"
                      ? "border-cyan-400 text-cyan-400"
                      : "border-transparent text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <span>🕸 Dependency Graph Explorer</span>
                  <span className="text-[10px] text-slate-500">
                    ({graph?.nodes.length || 0} nodes)
                  </span>
                </button>

                <button
                  onClick={() => setActiveTab("files")}
                  className={`pb-4 text-sm font-bold border-b-2 transition flex items-center gap-2 ${
                    activeTab === "files"
                      ? "border-cyan-400 text-cyan-400"
                      : "border-transparent text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <span>📁 Files & Symbols</span>
                  <span className="text-[10px] text-slate-500">
                    ({files.length} files)
                  </span>
                </button>
              </nav>
            </div>

            {/* Active Tab Content */}
            <div className="pt-2">
              {activeTab === "impact" && (
                <ImpactAnalysisView
                  symbols={symbols}
                  files={files}
                  graph={graph}
                  onAnalyze={handleAnalyze}
                  result={impactResult}
                  loading={analyzing}
                />
              )}

              {activeTab === "graph" && (
                <GraphView
                  graph={graph}
                  onSelectSymbolForImpact={handleSelectSymbolFromOtherView}
                />
              )}

              {activeTab === "files" && (
                <FilesView
                  files={files}
                  symbols={symbols}
                  onSelectSymbolForImpact={handleSelectSymbolFromOtherView}
                />
              )}
            </div>
          </>
        )}
      </main>

      {/* Ingest Repository Modal */}
      <IngestModal
        isOpen={ingestModalOpen}
        onClose={() => setIngestModalOpen(false)}
        onSubmit={handleIngest}
      />

      {/* Live Scan Progress Animation Overlay */}
      <ScanProgressOverlay
        isOpen={scanning}
        progress={scanProgress}
        repoName={selectedRepo?.name}
      />
    </div>
  );
}
