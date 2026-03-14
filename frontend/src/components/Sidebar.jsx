import { useState } from "react";

const getIcon = (filename) => {
  if (filename.endsWith(".py")) return "🐍";
  if (filename.endsWith(".js") || filename.endsWith(".jsx")) return "📜";
  if (filename.endsWith(".md")) return "📝";
  if (filename.endsWith(".css")) return "🎨";
  if (filename.endsWith(".html")) return "🌐";
  if (filename.endsWith(".ts") || filename.endsWith(".tsx")) return "📘";
  if (filename.endsWith(".json")) return "📋";
  return "📄";
};

export default function Sidebar({ files, activeFile, setActiveFile, setFiles }) {
  const [newFileName, setNewFileName] = useState("");
  const [creating, setCreating] = useState(false);

  const createFile = () => {
    if (newFileName.trim()) {
      setFiles((prev) => ({ ...prev, [newFileName]: "" }));
      setActiveFile(newFileName);
      setNewFileName("");
      setCreating(false);
    }
  };

  const deleteFile = (name, e) => {
    e.stopPropagation();
    const updated = { ...files };
    delete updated[name];
    setFiles(updated);
    if (activeFile === name) setActiveFile(Object.keys(updated)[0] || "");
  };

  // Group files by folder
  const grouped = {};
  Object.keys(files).forEach((filepath) => {
    const parts = filepath.split("/");
    if (parts.length > 1) {
      const folder = parts[0];
      if (!grouped[folder]) grouped[folder] = [];
      grouped[folder].push(filepath);
    } else {
      if (!grouped["__root__"]) grouped["__root__"] = [];
      grouped["__root__"].push(filepath);
    }
  });

  return (
    <div className="w-52 bg-[#161b22] border-r border-[#30363d] flex flex-col">
      <div className="flex items-center justify-between px-3 py-2 border-b border-[#30363d]">
        <span className="text-xs text-[#8b949e] uppercase tracking-widest">Explorer</span>
        <button onClick={() => setCreating(true)} className="text-[#58a6ff] hover:text-white text-lg leading-none">+</button>
      </div>

      {creating && (
        <div className="px-2 py-1 border-b border-[#30363d]">
          <input
            autoFocus
            value={newFileName}
            onChange={(e) => setNewFileName(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && createFile()}
            onBlur={() => setCreating(false)}
            placeholder="folder/filename.py"
            className="w-full bg-[#0d1117] border border-[#58a6ff] rounded px-2 py-1 text-xs text-white outline-none"
          />
        </div>
      )}

      <div className="flex-1 overflow-y-auto py-1">
        {/* Root files first */}
        {(grouped["__root__"] || []).map((name) => (
          <div
            key={name}
            onClick={() => setActiveFile(name)}
            className={`group flex items-center justify-between px-3 py-1.5 cursor-pointer text-sm transition-colors ${activeFile === name
                ? "bg-[#21262d] text-white"
                : "text-[#8b949e] hover:bg-[#21262d] hover:text-white"
              }`}
          >
            <span className="truncate">{getIcon(name)} {name}</span>
            <button
              onClick={(e) => deleteFile(name, e)}
              className="hidden group-hover:block text-[#f85149] text-xs ml-1"
            >✕</button>
          </div>
        ))}

        {/* Folders */}
        {Object.keys(grouped)
          .filter((f) => f !== "__root__")
          .map((folder) => (
            <div key={folder}>
              <div className="flex items-center gap-1 px-3 py-1 text-xs text-[#8b949e] uppercase tracking-wide mt-1">
                📁 {folder}
              </div>
              {grouped[folder].map((filepath) => {
                const name = filepath.split("/").pop();
                return (
                  <div
                    key={filepath}
                    onClick={() => setActiveFile(filepath)}
                    className={`group flex items-center justify-between pl-6 pr-3 py-1.5 cursor-pointer text-sm transition-colors ${activeFile === filepath
                        ? "bg-[#21262d] text-white"
                        : "text-[#8b949e] hover:bg-[#21262d] hover:text-white"
                      }`}
                  >
                    <span className="truncate">{getIcon(name)} {name}</span>
                    <button
                      onClick={(e) => deleteFile(filepath, e)}
                      className="hidden group-hover:block text-[#f85149] text-xs ml-1"
                    >✕</button>
                  </div>
                );
              })}
            </div>
          ))}
      </div>
    </div>
  );
}