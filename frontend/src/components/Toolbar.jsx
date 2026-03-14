export default function Toolbar({ activeFile, chatOpen, setChatOpen, onRun, isRunning }) {
  return (
    <div className="flex items-center justify-between px-4 py-2 bg-[#161b22] border-b border-[#30363d] text-sm">
      <div className="flex items-center gap-3">
        <span className="text-[#58a6ff] font-bold text-base">⚡ Mini Cursor</span>
        <span className="text-[#8b949e]">/</span>
        <span className="text-[#e6edf3]">{activeFile}</span>
      </div>
      <div className="flex items-center gap-2">
        <button
          onClick={onRun}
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
      </div>
    </div>
  );
}