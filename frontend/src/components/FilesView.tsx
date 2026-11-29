import React, { useState } from "react";
import { FileItem, SymbolItem } from "../types";

interface FilesViewProps {
  files: FileItem[];
  symbols: SymbolItem[];
  onSelectSymbolForImpact: (symbolId: number) => void;
}

export const FilesView: React.FC<FilesViewProps> = ({ files, symbols, onSelectSymbolForImpact }) => {
  const [fileFilter, setFileFilter] = useState("");

  const filteredFiles = files.filter((f) =>
    f.path.toLowerCase().includes(fileFilter.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-bold text-white">Repository Files & Symbols</h2>
          <p className="text-xs text-slate-400 mt-1">
            Browse all analyzed files and the symbols extracted within each file.
          </p>
        </div>

        <input
          type="text"
          placeholder="Filter files by path..."
          value={fileFilter}
          onChange={(e) => setFileFilter(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 outline-none focus:border-cyan-500 w-64"
        />
      </div>

      <div className="space-y-4">
        {filteredFiles.map((f) => {
          const fileSymbols = symbols.filter((s) => s.file_path === f.path);
          return (
            <div key={f.id} className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3 mb-3">
                <div className="flex items-center gap-2">
                  <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">
                    {f.language}
                  </span>
                  <span className="font-mono text-sm font-semibold text-white">{f.path}</span>
                </div>
                <span className="text-xs text-slate-400">
                  {f.size} bytes • {fileSymbols.length} symbol{fileSymbols.length !== 1 ? "s" : ""}
                </span>
              </div>

              {fileSymbols.length === 0 ? (
                <p className="text-xs text-slate-500 italic">No exported symbols found in this file.</p>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
                  {fileSymbols.map((s) => (
                    <div
                      key={s.id}
                      className="bg-slate-800/40 border border-slate-800 hover:border-slate-700 rounded-lg p-2.5 flex items-center justify-between"
                    >
                      <div className="truncate mr-2">
                        <span className="text-xs font-semibold text-slate-200 block truncate">
                          {s.name}
                        </span>
                        <span className="text-[10px] text-slate-500">
                          {s.type} • L{s.line_start}-{s.line_end}
                        </span>
                      </div>
                      <button
                        onClick={() => onSelectSymbolForImpact(s.id)}
                        title="Simulate Change Impact"
                        className="text-[11px] px-2 py-1 rounded bg-blue-600/20 hover:bg-blue-600/40 text-blue-300 transition flex-shrink-0"
                      >
                        Impact ➔
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
