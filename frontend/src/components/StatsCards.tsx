import React from "react";
import { Repository, Scan, DependencyGraph } from "../types";

interface StatsCardsProps {
  repo: Repository;
  latestScan: Scan | null;
  graph: DependencyGraph | null;
}

export const StatsCards: React.FC<StatsCardsProps> = ({ repo, latestScan, graph }) => {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
      {/* Card 1: Repository Info */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
        <p className="text-xs uppercase font-semibold text-slate-400">Target Repository</p>
        <p className="text-lg font-bold text-white mt-1 truncate" title={repo.name}>
          {repo.name}
        </p>
        <a
          href={repo.github_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-xs text-cyan-400 hover:underline flex items-center gap-1 mt-1 truncate"
        >
          {repo.github_url.replace("https://github.com/", "")} ↗
        </a>
      </div>

      {/* Card 2: Analyzed Files */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
        <p className="text-xs uppercase font-semibold text-slate-400">Analyzed Files</p>
        <p className="text-2xl font-bold text-cyan-400 mt-1">
          {latestScan?.analyzed_files ?? 0}
        </p>
        <p className="text-xs text-slate-500 mt-1">
          Total in repository: {latestScan?.total_files ?? 0}
        </p>
      </div>

      {/* Card 3: Symbols Extracted */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
        <p className="text-xs uppercase font-semibold text-slate-400">Code Symbols</p>
        <p className="text-2xl font-bold text-blue-400 mt-1">
          {latestScan?.total_symbols ?? graph?.nodes.length ?? 0}
        </p>
        <p className="text-xs text-slate-500 mt-1">Functions, classes & methods</p>
      </div>

      {/* Card 4: Dependency Edges */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
        <p className="text-xs uppercase font-semibold text-slate-400">Dependency Edges</p>
        <p className="text-2xl font-bold text-emerald-400 mt-1">
          {latestScan?.total_dependencies ?? graph?.edges.length ?? 0}
        </p>
        <p className="text-xs text-slate-500 mt-1">Deterministic import & call links</p>
      </div>

      {/* Card 5: Scan Status */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
        <p className="text-xs uppercase font-semibold text-slate-400">Scan Pipeline Status</p>
        <div className="flex items-center gap-2 mt-2">
          <span
            className={`w-2.5 h-2.5 rounded-full ${
              latestScan?.status === "completed"
                ? "bg-emerald-400 shadow-sm shadow-emerald-400/50"
                : latestScan?.status === "in_progress"
                ? "bg-amber-400 animate-pulse"
                : "bg-rose-400"
            }`}
          />
          <span className="text-sm font-semibold capitalize text-slate-200">
            {latestScan?.status ?? "Pending"}
          </span>
        </div>
        <p className="text-xs text-slate-500 mt-1">
          {latestScan?.languages_detected ? `Lang: ${latestScan.languages_detected}` : "No languages"}
        </p>
      </div>
    </div>
  );
};
