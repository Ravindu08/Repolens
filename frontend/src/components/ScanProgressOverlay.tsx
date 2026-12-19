import React from "react";
import { ScanProgress } from "../types";

interface ScanProgressOverlayProps {
  isOpen: boolean;
  progress: ScanProgress | null;
  repoName?: string;
}

const STAGES = [
  { key: "cloning", label: "Cloning Repo", icon: "📦" },
  { key: "discovering", label: "Discovering Files", icon: "🔍" },
  { key: "extracting_symbols", label: "Parsing AST & Symbols", icon: "🧬" },
  { key: "building_graph", label: "Linking Dependencies", icon: "🕸️" },
];

export const ScanProgressOverlay: React.FC<ScanProgressOverlayProps> = ({
  isOpen,
  progress,
  repoName,
}) => {
  if (!isOpen) return null;

  const currentStage = progress?.stage || "cloning";
  const stageOrder = ["cloning", "discovering", "extracting_symbols", "building_graph", "completed"];
  const currentStageIdx = Math.max(0, stageOrder.indexOf(currentStage));

  const totalFiles = progress?.total_files || 0;
  const scannedFiles = progress?.scanned_files || 0;
  const percent =
    currentStage === "completed"
      ? 100
      : totalFiles > 0
      ? Math.min(99, Math.round((scannedFiles / totalFiles) * 100))
      : currentStage === "cloning"
      ? 12
      : 22;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/85 backdrop-blur-md p-4">
      <div className="bg-slate-900 border border-cyan-500/30 rounded-2xl w-full max-w-xl p-6 shadow-2xl shadow-cyan-500/10 relative overflow-hidden">
        {/* Top glowing scan beam */}
        <div className="absolute top-0 left-0 right-0 h-1 bg-slate-800 overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-cyan-400 via-blue-500 to-emerald-400 transition-all duration-300"
            style={{ width: `${percent}%` }}
          />
        </div>

        {/* Header */}
        <div className="flex items-center justify-between mb-5 mt-1">
          <div className="flex items-center gap-3">
            <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-500/15 border border-cyan-500/30">
              <span className="animate-ping absolute inline-flex h-6 w-6 rounded-full bg-cyan-400 opacity-30" />
              <span className="text-lg relative">⚡</span>
            </div>
            <div>
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                Scanning Repository
                <span className="text-xs font-mono px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
                  {progress?.repo_name || repoName || "Repository"}
                </span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                {progress?.message || "Initializing repository analysis pipeline..."}
              </p>
            </div>
          </div>
          <div className="text-right">
            <div className="text-xl font-black font-mono text-cyan-400">{percent}%</div>
            <div className="text-[10px] text-slate-500 uppercase tracking-wider">Progress</div>
          </div>
        </div>

        {/* Stage Pills */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-5">
          {STAGES.map((stage, idx) => {
            const isDone = currentStageIdx > idx || currentStage === "completed";
            const isActive = currentStageIdx === idx && currentStage !== "completed";
            return (
              <div
                key={stage.key}
                className={`px-3 py-2 rounded-xl border text-xs transition-all flex items-center gap-2 ${
                  isActive
                    ? "bg-cyan-500/15 border-cyan-400/60 text-cyan-200 shadow-sm shadow-cyan-500/20"
                    : isDone
                    ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                    : "bg-slate-800/50 border-slate-800 text-slate-500"
                }`}
              >
                <span className={isActive ? "animate-pulse" : ""}>
                  {isDone ? "✓" : stage.icon}
                </span>
                <span className="font-semibold truncate">{stage.label}</span>
              </div>
            );
          })}
        </div>

        {/* Live Currently Scanning File */}
        <div className="bg-slate-950/90 border border-slate-800 rounded-xl p-3.5 mb-4">
          <div className="flex items-center justify-between text-[11px] text-slate-400 mb-1.5">
            <span className="uppercase tracking-wider font-semibold text-slate-500">
              Currently Scanning File
            </span>
            {totalFiles > 0 && (
              <span className="font-mono text-cyan-400">
                {scannedFiles} / {totalFiles} files
              </span>
            )}
          </div>
          <div className="flex items-center gap-2.5 font-mono text-xs text-cyan-300 min-h-[20px]">
            <span className="inline-block h-2 w-2 rounded-full bg-cyan-400 animate-pulse shrink-0" />
            <span className="truncate">
              {progress?.current_file || progress?.message || "Preparing files..."}
            </span>
          </div>
        </div>

        {/* Live Counters */}
        <div className="grid grid-cols-3 gap-3 mb-4">
          <div className="bg-slate-800/50 border border-slate-800 rounded-xl p-3 text-center">
            <div className="text-lg font-bold font-mono text-white">
              {totalFiles > 0 ? `${scannedFiles}/${totalFiles}` : "..."}
            </div>
            <div className="text-[11px] text-slate-400">Files</div>
          </div>
          <div className="bg-slate-800/50 border border-slate-800 rounded-xl p-3 text-center">
            <div className="text-lg font-bold font-mono text-amber-300">
              {progress?.symbols_found ?? 0}
            </div>
            <div className="text-[11px] text-slate-400">Symbols</div>
          </div>
          <div className="bg-slate-800/50 border border-slate-800 rounded-xl p-3 text-center">
            <div className="text-lg font-bold font-mono text-emerald-300">
              {progress?.dependencies_found ?? 0}
            </div>
            <div className="text-[11px] text-slate-400">Dependencies</div>
          </div>
        </div>

        {/* Recently Scanned Files Feed */}
        {progress?.recent_files && progress.recent_files.length > 0 && (
          <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-3">
            <div className="text-[10px] uppercase tracking-wider font-semibold text-slate-500 mb-2">
              Recent Activity
            </div>
            <div className="space-y-1 max-h-28 overflow-y-auto font-mono text-[11px]">
              {[...progress.recent_files].reverse().map((file) => (
                <div key={file} className="flex items-center gap-2 text-slate-300 truncate">
                  <span className="text-emerald-400 shrink-0">✓</span>
                  <span className="truncate">{file}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
