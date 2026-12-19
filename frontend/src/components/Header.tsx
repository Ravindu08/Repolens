import React from "react";
import { Repository } from "../types";

interface HeaderProps {
  repositories: Repository[];
  selectedRepo: Repository | null;
  onSelectRepo: (repo: Repository) => void;
  onOpenIngest: () => void;
  onTriggerScan: () => void;
  onDeleteRepo: () => void;
  scanning: boolean;
}

export const Header: React.FC<HeaderProps> = ({
  repositories,
  selectedRepo,
  onSelectRepo,
  onOpenIngest,
  onTriggerScan,
  onDeleteRepo,
  scanning,
}) => {
  return (
    <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-30 px-6 py-4">
      <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
        {/* Brand */}
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20 text-white font-bold text-xl">
            RL
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-xl font-bold tracking-tight text-white">RepoLens</h1>
              <span className="text-[10px] font-semibold uppercase px-2 py-0.5 rounded-full bg-cyan-950 text-cyan-400 border border-cyan-800/60">
                Deterministic Engine
              </span>
            </div>
            <p className="text-xs text-slate-400">AI-Powered Change Impact Analysis Platform</p>
          </div>
        </div>

        {/* Repository Switcher & Action Controls */}
        <div className="flex items-center flex-wrap gap-3">
          {/* Repo Select */}
          <div className="flex items-center bg-slate-800/80 border border-slate-700 rounded-lg px-3 py-1.5">
            <span className="text-xs text-slate-400 mr-2">Repository:</span>
            <select
              value={selectedRepo?.id || ""}
              onChange={(e) => {
                const found = repositories.find((r) => r.id === Number(e.target.value));
                if (found) onSelectRepo(found);
              }}
              className="bg-transparent text-sm font-medium text-slate-100 outline-none cursor-pointer"
            >
              {repositories.length === 0 && <option value="">No repositories yet</option>}
              {repositories.map((repo) => (
                <option key={repo.id} value={repo.id} className="bg-slate-900 text-slate-100">
                  {repo.owner}/{repo.name}
                </option>
              ))}
            </select>
          </div>

          {/* Run Scan & Delete Repo Buttons */}
          {selectedRepo && (
            <>
              <button
                onClick={onTriggerScan}
                disabled={scanning}
                className={`flex items-center space-x-2 text-xs font-semibold px-3 py-2 rounded-lg border transition ${
                  scanning
                    ? "bg-slate-800 text-slate-400 border-slate-700 cursor-not-allowed"
                    : "bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 border-blue-500/40"
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${scanning ? "bg-amber-400 animate-ping" : "bg-blue-400"}`} />
                <span>{scanning ? "Scanning Repository..." : "Run Re-Scan"}</span>
              </button>

              <button
                onClick={onDeleteRepo}
                disabled={scanning}
                title={`Remove ${selectedRepo.owner}/${selectedRepo.name}`}
                className={`flex items-center space-x-1.5 text-xs font-semibold px-3 py-2 rounded-lg border transition ${
                  scanning
                    ? "bg-slate-800 text-slate-500 border-slate-700 cursor-not-allowed"
                    : "bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 border-rose-500/30"
                }`}
              >
                <span>🗑️</span>
                <span>Remove</span>
              </button>
            </>
          )}

          {/* Ingest New Repo */}
          <button
            onClick={onOpenIngest}
            className="flex items-center space-x-1.5 text-xs font-semibold px-3.5 py-2 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white shadow-md shadow-cyan-500/10 transition"
          >
            <span>+</span>
            <span>Ingest Repo</span>
          </button>
        </div>
      </div>
    </header>
  );
};
