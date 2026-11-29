import React, { useState, useEffect, useMemo } from "react";
import { SymbolItem, FileItem, ImpactAnalysisResult, DependencyGraph } from "../types";

interface ImpactAnalysisViewProps {
  symbols: SymbolItem[];
  files: FileItem[];
  graph?: DependencyGraph | null;
  onAnalyze: (params: { symbol_id?: number; file_path?: string }) => Promise<void>;
  result: ImpactAnalysisResult | null;
  loading: boolean;
}

export const ImpactAnalysisView: React.FC<ImpactAnalysisViewProps> = ({
  symbols,
  files,
  graph,
  onAnalyze,
  result,
  loading,
}) => {
  const [mode, setMode] = useState<"symbol" | "file">("symbol");
  const [searchQuery, setSearchQuery] = useState("");

  // Calculate direct dependents count for each symbol from graph edges
  const symbolDependentsMap = useMemo(() => {
    const map: Record<number, number> = {};
    if (graph?.edges) {
      for (const e of graph.edges) {
        if (e.target_symbol_id) {
          map[e.target_symbol_id] = (map[e.target_symbol_id] || 0) + 1;
        }
      }
    }
    return map;
  }, [graph]);

  // Calculate dependents for files
  const fileDependentsMap = useMemo(() => {
    const map: Record<string, number> = {};
    for (const s of symbols) {
      if (s.file_path && symbolDependentsMap[s.id]) {
        map[s.file_path] = (map[s.file_path] || 0) + symbolDependentsMap[s.id];
      }
    }
    return map;
  }, [symbols, symbolDependentsMap]);

  // Sort symbols by dependents count descending
  const sortedSymbols = useMemo(() => {
    return [...symbols].sort((a, b) => {
      const depA = symbolDependentsMap[a.id] || 0;
      const depB = symbolDependentsMap[b.id] || 0;
      return depB - depA;
    });
  }, [symbols, symbolDependentsMap]);

  // Sort files by dependents count descending
  const sortedFiles = useMemo(() => {
    return [...files].sort((a, b) => {
      const depA = fileDependentsMap[a.path] || 0;
      const depB = fileDependentsMap[b.path] || 0;
      return depB - depA;
    });
  }, [files, fileDependentsMap]);

  const topImpactSymbols = useMemo(() => {
    return sortedSymbols.filter((s) => (symbolDependentsMap[s.id] || 0) > 0).slice(0, 6);
  }, [sortedSymbols, symbolDependentsMap]);

  const [selectedSymbolId, setSelectedSymbolId] = useState<number | "">("");
  const [selectedFilePath, setSelectedFilePath] = useState<string>("");

  useEffect(() => {
    if (sortedSymbols.length > 0 && !selectedSymbolId) {
      setSelectedSymbolId(sortedSymbols[0].id);
    }
  }, [sortedSymbols]);

  useEffect(() => {
    if (sortedFiles.length > 0 && !selectedFilePath) {
      setSelectedFilePath(sortedFiles[0].path);
    }
  }, [sortedFiles]);

  const filteredSymbols = sortedSymbols.filter(
    (s) =>
      s.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (s.file_path && s.file_path.toLowerCase().includes(searchQuery.toLowerCase()))
  );

  const handleRun = () => {
    if (mode === "symbol" && selectedSymbolId) {
      onAnalyze({ symbol_id: Number(selectedSymbolId) });
    } else if (mode === "file" && selectedFilePath) {
      onAnalyze({ file_path: selectedFilePath });
    }
  };

  const getRiskBadgeColor = (level: string) => {
    switch (level) {
      case "CRITICAL":
        return "bg-rose-500/20 text-rose-300 border-rose-500/40";
      case "HIGH":
        return "bg-amber-500/20 text-amber-300 border-amber-500/40";
      case "MEDIUM":
        return "bg-yellow-500/20 text-yellow-300 border-yellow-500/40";
      case "LOW":
        return "bg-emerald-500/20 text-emerald-300 border-emerald-500/40";
      default:
        return "bg-slate-700 text-slate-300 border-slate-600";
    }
  };

  return (
    <div className="space-y-6">
      {/* Target Selection Panel */}
      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-5">
          <div>
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              <span>Change Impact Analysis</span>
              <span className="text-[11px] font-normal px-2 py-0.5 rounded bg-blue-900/60 text-blue-300 border border-blue-700/50">
                Deterministic
              </span>
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Select any function, class, or file to simulate the downstream blast radius and risk.
            </p>
          </div>

          {/* Mode Switcher */}
          <div className="flex bg-slate-800 p-1 rounded-lg border border-slate-700">
            <button
              onClick={() => setMode("symbol")}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition ${
                mode === "symbol"
                  ? "bg-cyan-500 text-white shadow-sm"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Analyze Symbol (Class / Function)
            </button>
            <button
              onClick={() => setMode("file")}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition ${
                mode === "file"
                  ? "bg-cyan-500 text-white shadow-sm"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Analyze Entire File
            </button>
          </div>
        </div>

        {/* Quick-Select High Impact Targets */}
        {topImpactSymbols.length > 0 && mode === "symbol" && (
          <div className="mb-4 p-3 rounded-xl bg-slate-950/60 border border-slate-800 flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-bold text-amber-400 uppercase tracking-wide mr-1">
              High Impact Targets:
            </span>
            {topImpactSymbols.map((s) => {
              const deps = symbolDependentsMap[s.id] || 0;
              const isSelected = selectedSymbolId === s.id;
              return (
                <button
                  key={s.id}
                  onClick={() => {
                    setSelectedSymbolId(s.id);
                    onAnalyze({ symbol_id: s.id });
                  }}
                  className={`text-xs px-2.5 py-1 rounded-lg border font-mono transition flex items-center gap-1.5 ${
                    isSelected
                      ? "bg-cyan-500 text-white border-cyan-400 shadow-md shadow-cyan-500/20"
                      : "bg-slate-800 hover:bg-slate-750 text-slate-200 border-slate-700"
                  }`}
                >
                  <span className="font-bold">{s.name}</span>
                  <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-slate-900 text-amber-300 font-sans">
                    {deps} {deps === 1 ? "dep" : "deps"}
                  </span>
                </button>
              );
            })}
          </div>
        )}

        {/* Input Controls */}
        <div className="flex flex-wrap items-center gap-4">
          {mode === "symbol" ? (
            <div className="flex-1 min-w-[280px] flex items-center gap-2">
              <input
                type="text"
                placeholder="Search symbol by name or file..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-1/3 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white placeholder-slate-500 outline-none focus:border-cyan-500"
              />
              <select
                value={selectedSymbolId}
                onChange={(e) => setSelectedSymbolId(Number(e.target.value))}
                className="flex-1 bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white outline-none focus:border-cyan-500 cursor-pointer font-mono"
              >
                {filteredSymbols.map((s) => {
                  const deps = symbolDependentsMap[s.id] || 0;
                  return (
                    <option key={s.id} value={s.id}>
                      {deps > 0 ? `🔥 [${deps} dependents] ` : "[0 dependents] "}
                      [{s.type}] {s.name} — {s.file_path || "unknown"}
                    </option>
                  );
                })}
              </select>
            </div>
          ) : (
            <div className="flex-1 min-w-[280px]">
              <select
                value={selectedFilePath}
                onChange={(e) => setSelectedFilePath(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white outline-none focus:border-cyan-500 cursor-pointer font-mono"
              >
                {sortedFiles.map((f) => {
                  const deps = fileDependentsMap[f.path] || 0;
                  return (
                    <option key={f.id} value={f.path}>
                      {deps > 0 ? `🔥 [${deps} dependents] ` : "[0 dependents] "}
                      {f.path} ({f.symbols_count} symbols)
                    </option>
                  );
                })}
              </select>
            </div>
          )}

          <button
            onClick={handleRun}
            disabled={loading}
            className={`px-5 py-2 rounded-lg text-xs font-bold transition flex items-center gap-2 shadow-lg ${
              loading
                ? "bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700"
                : "bg-gradient-to-r from-blue-600 to-cyan-500 hover:from-blue-500 hover:to-cyan-400 text-white shadow-cyan-500/20"
            }`}
          >
            {loading ? (
              <>
                <span className="w-3 h-3 rounded-full border-2 border-slate-400 border-t-transparent animate-spin" />
                <span>Simulating Impact...</span>
              </>
            ) : (
              <span>Simulate Change Impact</span>
            )}
          </button>
        </div>
      </div>

      {/* Results Section */}
      {result && (
        <div className="space-y-6 animate-fadeIn">
          {/* Top Metric Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {/* Risk Score Card */}
            <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 flex flex-col justify-between">
              <span className="text-xs uppercase font-bold text-slate-400">Risk Assessment</span>
              <div className="my-3 flex items-baseline gap-3">
                <span className="text-4xl font-extrabold text-white">{result.risk_score}</span>
                <span className="text-slate-400 text-sm font-semibold">/ 100</span>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${getRiskBadgeColor(
                    result.risk_level
                  )}`}
                >
                  {result.risk_level}
                </span>
              </div>
              <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full ${
                    result.risk_score >= 80
                      ? "bg-rose-500"
                      : result.risk_score >= 60
                      ? "bg-amber-500"
                      : result.risk_score >= 30
                      ? "bg-yellow-400"
                      : "bg-emerald-400"
                  }`}
                  style={{ width: `${result.risk_score}%` }}
                />
              </div>
            </div>

            {/* Direct Dependents */}
            <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5">
              <span className="text-xs uppercase font-bold text-slate-400">Direct Dependents</span>
              <p className="text-3xl font-extrabold text-cyan-400 mt-2">
                {result.direct_dependents_count}
              </p>
              <p className="text-xs text-slate-500 mt-2">
                Components directly importing or invoking target
              </p>
            </div>

            {/* Indirect / Transitive */}
            <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5">
              <span className="text-xs uppercase font-bold text-slate-400">Indirect Dependents</span>
              <p className="text-3xl font-extrabold text-blue-400 mt-2">
                {result.indirect_dependents_count}
              </p>
              <p className="text-xs text-slate-500 mt-2">
                Transitive cascade beyond depth 1
              </p>
            </div>

            {/* Total Blast Radius */}
            <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5">
              <span className="text-xs uppercase font-bold text-slate-400">Total Blast Radius</span>
              <p className="text-3xl font-extrabold text-emerald-400 mt-2">
                {result.total_affected_files} <span className="text-sm font-normal text-slate-400">files</span>
              </p>
              <p className="text-xs text-slate-500 mt-2">
                Max ripple depth: {result.max_depth} layers
              </p>
            </div>
          </div>

          {/* AI Explanation Layer (Grounded in Graph Truth) */}
          {result.ai_explanation && (
            <div className="bg-gradient-to-r from-purple-950/40 via-slate-900 to-cyan-950/40 border border-purple-500/30 rounded-2xl p-6 shadow-xl relative overflow-hidden">
              <div className="flex items-center justify-between gap-4 mb-4">
                <div className="flex items-center gap-2">
                  <span className="w-6 h-6 rounded-lg bg-gradient-to-tr from-purple-500 to-cyan-400 flex items-center justify-center text-xs font-bold text-white shadow-md">
                    ✦
                  </span>
                  <h3 className="text-sm font-bold text-white">AI Architectural Impact Insights</h3>
                  <span className="text-[10px] font-semibold uppercase px-2 py-0.5 rounded-full bg-purple-900/60 text-purple-300 border border-purple-700/50">
                    {result.ai_explanation.is_live_llm ? "Live LLM Engine" : "Grounded Graph Synthesis"}
                  </span>
                </div>
                <span className="text-[11px] text-slate-400 italic">
                  Fact-Checked by Deterministic Dependency Graph
                </span>
              </div>

              {/* Executive Summary */}
              <div className="mb-4 bg-slate-950/50 border border-slate-800/80 rounded-xl p-4">
                <p className="text-xs uppercase font-bold text-purple-400 mb-1">Executive Summary</p>
                <p className="text-sm text-slate-100 font-medium leading-relaxed">
                  {result.ai_explanation.executive_summary}
                </p>
              </div>

              {/* Architectural Context & Downstream Impact */}
              <div className="text-xs text-slate-300 bg-slate-900/60 border border-slate-800/60 rounded-xl p-4 space-y-2">
                <p className="text-[11px] uppercase font-bold text-cyan-400">Architectural Context</p>
                <p className="leading-relaxed">{result.ai_explanation.architectural_context}</p>
              </div>
            </div>
          )}

          {/* Risk Factors & Recommendations */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Risk Factors */}
            <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5">
              <h3 className="text-sm font-bold text-slate-200 mb-3 flex items-center gap-2">
                <span className="text-amber-400">⚠</span>
                <span>Deterministic Risk Factors</span>
              </h3>
              <ul className="space-y-2">
                {result.risk_factors.map((factor, idx) => (
                  <li key={idx} className="text-xs text-slate-300 flex items-start gap-2">
                    <span className="text-cyan-400 mt-0.5">•</span>
                    <span>{factor}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Recommended Actions */}
            <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5">
              <h3 className="text-sm font-bold text-slate-200 mb-3 flex items-center gap-2">
                <span className="text-blue-400">🛡</span>
                <span>Recommended Engineering Actions</span>
              </h3>
              <ul className="space-y-2">
                {result.recommended_actions.map((act, idx) => (
                  <li key={idx} className="text-xs text-slate-300 flex items-start gap-2">
                    <span className="text-emerald-400 mt-0.5">✓</span>
                    <span>{act}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Affected Components Table */}
          <div className="bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden">
            <div className="p-4 border-b border-slate-800 flex items-center justify-between">
              <h3 className="text-sm font-bold text-white">
                Affected Components ({result.affected_components.length})
              </h3>
              <span className="text-xs text-slate-400">
                Sorted by dependency distance (depth)
              </span>
            </div>

            {result.affected_components.length === 0 ? (
              <div className="p-8 text-center text-slate-400 text-xs">
                No downstream components are affected by this target. Safe to modify!
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-800/80 bg-slate-950/60 text-slate-400">
                      <th className="py-3 px-4 font-semibold">Component</th>
                      <th className="py-3 px-4 font-semibold">Type</th>
                      <th className="py-3 px-4 font-semibold">File Location</th>
                      <th className="py-3 px-4 font-semibold">Distance</th>
                      <th className="py-3 px-4 font-semibold">Evidence Path</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/50">
                    {result.affected_components.map((c) => (
                      <tr key={c.symbol_id} className="hover:bg-slate-800/30 transition">
                        <td className="py-3 px-4 font-semibold text-white">
                          {c.symbol_name}
                        </td>
                        <td className="py-3 px-4 text-slate-400">
                          <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] uppercase font-mono">
                            {c.symbol_type}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-cyan-400 font-mono text-[11px]">
                          {c.file_path}
                        </td>
                        <td className="py-3 px-4">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                              c.is_direct
                                ? "bg-cyan-950 text-cyan-300 border border-cyan-800/50"
                                : "bg-purple-950 text-purple-300 border border-purple-800/50"
                            }`}
                          >
                            {c.is_direct ? "Depth 1 (Direct)" : `Depth ${c.depth} (Transitive)`}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-slate-300 font-mono text-[11px]">
                          {c.dependency_path.join(" ➔ ")}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
