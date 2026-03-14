import { useState, useRef, useEffect } from "react";

export default function ChatPanel({ currentFile, currentCode, onApplyCode, onCreateFiles }) {
  const [messages, setMessages] = useState([
    { role: "assistant", content: "Hi! I can see your code. Ask me to explain, fix, or improve it!" }
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;
    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    setLoading(true);

    try {
      const systemPrompt = `You are an expert coding assistant inside Mini Cursor, a VS Code-like editor.

Current file: ${currentFile}
Current code:
\`\`\`
${currentCode}
\`\`\`

You can:
1. Update the current file using <UPDATED_CODE>...your full code...</UPDATED_CODE>
2. Create multiple files at once using:
<CREATE_FILES>
[
  {"path": "index.html", "content": "<!DOCTYPE html>..."},
  {"path": "style.css", "content": "body { margin: 0; }"},
  {"path": "script.js", "content": "console.log('hello')"}
]
</CREATE_FILES>

When a user asks you to build a project (like a website, app, or any multi-file project),
ALWAYS use <CREATE_FILES> to create all needed files with complete working code.
Never use placeholder comments like "// add code here".
Always write the full, complete code for every file.
For websites always create index.html, style.css, and script.js separately.`;

      const response = await fetch("https://api.groq.com/openai/v1/chat/completions", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${import.meta.env.VITE_GROQ_KEY}`,
        },
        body: JSON.stringify({
          model: "llama-3.3-70b-versatile",
          max_tokens: 4000,
          temperature: 0.7,
          messages: [
            { role: "system", content: systemPrompt },
            ...messages.map((m) => ({ role: m.role, content: m.content })),
            { role: "user", content: userMsg },
          ],
        }),
      });

      const data = await response.json();
      if (data.error) throw new Error(data.error.message);

      const reply = data.choices?.[0]?.message?.content || "Sorry, I couldn't respond.";

      // Handle multi-file creation
      if (reply.includes("<CREATE_FILES>")) {
        const match = reply.match(/<CREATE_FILES>([\s\S]*?)<\/CREATE_FILES>/);
        if (match) {
          try {
            const newFiles = JSON.parse(match[1].trim());
            onCreateFiles(newFiles);
            const fileList = newFiles.map(f => f.path).join(", ");
            setMessages((prev) => [...prev, {
              role: "assistant",
              content: `✅ Created ${newFiles.length} file(s): ${fileList}\n\nAll files are now in your explorer. Click each to view!`
            }]);
            setLoading(false);
            return;
          } catch (e) {
            // fall through to normal message
          }
        }
      }

      // Handle single file update
      if (reply.includes("<UPDATED_CODE>")) {
        const match = reply.match(/<UPDATED_CODE>([\s\S]*?)<\/UPDATED_CODE>/);
        if (match) onApplyCode(match[1].trim());
      }

      const clean = reply
        .replace(/<UPDATED_CODE>[\s\S]*?<\/UPDATED_CODE>/g, "✅ *Code applied to editor!*")
        .replace(/<CREATE_FILES>[\s\S]*?<\/CREATE_FILES>/g, "");

      setMessages((prev) => [...prev, { role: "assistant", content: clean }]);

    } catch (err) {
      setMessages((prev) => [...prev, { role: "assistant", content: `Error: ${err.message}` }]);
    }

    setLoading(false);
  };

  const renderMessage = (msg, i) => {
    const isUser = msg.role === "user";
    return (
      <div key={i} className={`flex ${isUser ? "justify-end" : "justify-start"} mb-3`}>
        <div className={`max-w-[85%] px-3 py-2 rounded-lg text-sm whitespace-pre-wrap leading-relaxed ${isUser ? "bg-[#1f6feb] text-white" : "bg-[#21262d] text-[#e6edf3] border border-[#30363d]"
          }`}>
          {msg.content}
        </div>
      </div>
    );
  };

  return (
    <div className="w-80 flex flex-col bg-[#161b22] border-l border-[#30363d]">
      <div className="px-4 py-2 border-b border-[#30363d] text-sm font-semibold text-[#58a6ff]">
        🤖 AI Assistant · Groq LLaMA
      </div>

      <div className="flex-1 overflow-y-auto p-3">
        {messages.map(renderMessage)}
        {loading && (
          <div className="flex justify-start mb-3">
            <div className="bg-[#21262d] border border-[#30363d] px-3 py-2 rounded-lg text-sm text-[#8b949e] animate-pulse">
              Thinking...
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="p-3 border-t border-[#30363d] flex gap-2">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && (e.preventDefault(), sendMessage())}
          placeholder="Ask about your code..."
          rows={2}
          className="flex-1 bg-[#0d1117] border border-[#30363d] rounded px-2 py-1.5 text-sm text-white outline-none resize-none focus:border-[#58a6ff] transition-colors"
        />
        <button
          onClick={sendMessage}
          disabled={loading}
          className="px-3 py-1 bg-[#1f6feb] hover:bg-[#388bfd] disabled:opacity-50 text-white rounded text-sm transition-colors"
        >
          ↑
        </button>
      </div>
    </div>
  );
}