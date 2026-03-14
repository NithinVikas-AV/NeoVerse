import { useState } from "react";
import Sidebar from "./Sidebar";
import Editor from "./Editor";
import ChatPanel from "./ChatPanel";
import Toolbar from "./Toolbar";
import Terminal from "./Terminal";

export default function IDEWrapper({ initialFiles, onClose }) {
  // Convert standard markdown output blocks into a structure IDE can use if passed as flat object
  const [files, setFiles] = useState(initialFiles || {
    "main.py": "print('Hello World')",
  });
  
  // Set the first file as active by default
  const [activeFile, setActiveFile] = useState(Object.keys(files)[0] || "");
  const [chatOpen, setChatOpen] = useState(true);
  const [triggerRun, setTriggerRun] = useState(0);
  const [isRunning, setIsRunning] = useState(false);

  const updateFile = (content) => {
    setFiles((prev) => ({ ...prev, [activeFile]: content }));
  };

  const createFiles = (newFiles) => {
    setFiles((prev) => {
      const updated = { ...prev };
      newFiles.forEach(({ path, content }) => {
        updated[path] = content;
      });
      return updated;
    });
    if (newFiles.length > 0) setActiveFile(newFiles[0].path);
  };

  const runCode = () => {
    setIsRunning(true);
    setTriggerRun((n) => n + 1);
    setTimeout(() => setIsRunning(false), 10000);
  };

  return (
    <div className="flex flex-col h-[80vh] w-full bg-[#0d1117] text-[#e6edf3] border border-[#30363d] rounded-md overflow-hidden shadow-2xl">
      <div className="flex items-center justify-between px-4 py-2 bg-[#161b22] border-b border-[#30363d] text-sm">
        <div className="flex items-center gap-3">
            <span className="text-[#58a6ff] font-bold text-base">⚡ IDE Mode</span>
            <span className="text-[#8b949e]">/</span>
            <span className="text-[#e6edf3]">{activeFile}</span>
        </div>
        <div className="flex items-center gap-2">
            <button
            onClick={runCode}
            disabled={isRunning}
            className="px-3 py-1 rounded bg-[#238636] hover:bg-[#2ea043] disabled:opacity-50 text-white border border-[#2ea043] transition-colors flex items-center gap-1"
            >
            {isRunning ? "⏳ Running..." : "▶ Run"}
            </button>
            <button
            onClick={() => setChatOpen(!chatOpen)}
            className="px-3 py-1 rounded bg-[#21262d] hover:bg-[#30363d] text-[#58a6ff] border border-[#30363d] transition-colors"
            >
            {chatOpen ? "Hide AI" : "Open AI"}
            </button>
            <button
            onClick={onClose}
            className="ml-4 px-3 py-1 rounded bg-transparent hover:bg-[#f85149] text-[#f85149] hover:text-white border border-[#f85149] transition-colors"
            >
            Close IDE
            </button>
        </div>
      </div>
      
      <div className="flex flex-1 overflow-hidden">
        <Sidebar
          files={files}
          activeFile={activeFile}
          setActiveFile={setActiveFile}
          setFiles={setFiles}
        />
        <div className="flex flex-col flex-1 overflow-hidden">
          <Editor
            value={files[activeFile] || ""}
            onChange={updateFile}
            filename={activeFile}
          />
          <Terminal
            code={files[activeFile]}
            filename={activeFile}
            triggerRun={triggerRun}
            files={files}
          />
        </div>
        {chatOpen && (
          <ChatPanel
            currentFile={activeFile}
            currentCode={files[activeFile]}
            onApplyCode={updateFile}
            onCreateFiles={createFiles}
          />
        )}
      </div>
    </div>
  );
}
