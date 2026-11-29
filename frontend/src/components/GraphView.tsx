import React, { useState } from "react";
import { DependencyGraph, DependencyNode } from "../types";

interface GraphViewProps {
  graph: DependencyGraph | null;
  onSelectSymbolForImpact: (symbolId: number) => void;
}

export const GraphView: React.FC<GraphViewProps> = ({ graph, onSelectSymbolForImpact }) => {
  const [search, setSearch] = useState("");
  const [selectedNode, setSelectedNode] = useState<DependencyNode | null>(null);

  if (!graph || graph.nodes.length === 0) {
    return (
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-12 text-center text-slate-400">
        <p className="text-sm">No dependency graph available for this repository yet.</p>
        <p className="text-xs text-slate-500 mt-1">Run a scan to generate code symbols and dependency edges.</p>
      </div>
    );
  }

  const filteredNodes = graph.nodes.filter(
    (n) =>
      n.name.toLowerCase().includes(search.toLowerCase()) ||
      n.path.toLowerCase().includes(search.toLowerCase())
  );

  // Group nodes by file path
  const nodesByFile: Record<string, DependencyNode[]> = {};
  for (const n of filteredNodes) {
    nodesByFile[n.path] = nodesByFile[n.path] || [];
    nodesByFile[n.path].push(n);
  }

  return (
    <div className="space-y-6">
      {/* Search & Overview Header */}
      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-bold text-white flex items-center gap-2">
            <span>Dependency Graph Explorer</span>
            <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800/60 text-xs">
              {graph.nodes.length} Nodes • {graph.edges.length} Edges
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Browse extracted symbols and click any component to simulate its downstream impact.
          </p>
        </div>

        <input
          type="text"
          placeholder="Filter nodes by symbol or file..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 outline-none focus:border-cyan-500 w-64"
        />
      </div>

      {/* Main Graph Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Node Groups List */}
        <div className="lg:col-span-2 space-y-4 max-h-[600px] overflow-y-auto pr-2">
          {Object.entries(nodesByFile).map(([filePath, nodes]) => (
            <div key={filePath} className="bg-slate-900/50 border border-slate-800/80 rounded-xl p-4">
              <div className="flex items-center justify-between mb-3 border-b border-slate-800/60 pb-2">
                <span className="font-mono text-xs font-semibold text-cyan-400 truncate" title={filePath}>
                  {filePath}
                </span>
                <span className="text-[11px] text-slate-500">
                  {nodes.length} symbol{nodes.length > 1 ? "s" : ""}
                </span>
              </div>

              <div className="flex flex-wrap gap-2">
                {nodes.map((node) => {
                  const isSelected = selectedNode?.id === node.id;
                  return (
                    <button
                      key={node.id}
                      onClick={() => setSelectedNode(node)}
                      className={`text-xs px-2.5 py-1 rounded-lg border font-mono transition text-left flex items-center gap-1.5 ${
                        isSelected
                          ? "bg-cyan-500 text-white border-cyan-400 shadow-md shadow-cyan-500/20"
                          : "bg-slate-800/80 hover:bg-slate-800 text-slate-200 border-slate-700/80"
                      }`}
                    >
                      <span className="text-[10px] opacity-70 uppercase font-sans">
                        {node.type.slice(0, 2)}
                      </span>
                      <span>{node.name}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>

        {/* Selected Node Details Card */}
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 flex flex-col justify-between h-[350px] sticky top-24">
          {selectedNode ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs uppercase font-bold text-slate-400">Selected Node</span>
                <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-cyan-300 uppercase">
                  {selectedNode.type}
                </span>
              </div>

              <div>
                <h3 className="text-xl font-bold text-white break-words">{selectedNode.name}</h3>
                <p className="font-mono text-xs text-slate-400 mt-1 break-all">{selectedNode.path}</p>
              </div>

              <div className="pt-4 border-t border-slate-800 text-xs text-slate-300 space-y-1">
                <p>Node ID: #{selectedNode.id}</p>
                <p>
                  Connected Edges in Scan:{" "}
                  {graph.edges.filter((e) => e.target_symbol_id === selectedNode.id).length} incoming,{" "}
                  {graph.edges.filter((e) => e.source_symbol_id === selectedNode.id).length} outgoing
                </p>
              </div>

              <button
                onClick={() => onSelectSymbolForImpact(selectedNode.id)}
                className="w-full mt-4 py-2 px-4 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 hover:from-blue-500 hover:to-cyan-400 text-white font-bold text-xs transition shadow-lg shadow-cyan-500/10 flex items-center justify-center gap-2"
              >
                <span>Simulate Impact for {selectedNode.name}</span>
                <span>➔</span>
              </button>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-center text-slate-500 text-xs">
              <span className="text-2xl mb-2">🔍</span>
              <span>Select any symbol from the left to view connections & simulate change impact.</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
