import MonacoEditor from "@monaco-editor/react";

const getLang = (filename) => {
  if (filename.endsWith(".py")) return "python";
  if (filename.endsWith(".js") || filename.endsWith(".jsx")) return "javascript";
  if (filename.endsWith(".ts") || filename.endsWith(".tsx")) return "typescript";
  if (filename.endsWith(".css")) return "css";
  if (filename.endsWith(".html")) return "html";
  if (filename.endsWith(".json")) return "json";
  if (filename.endsWith(".md")) return "markdown";
  return "plaintext";
};

export default function Editor({ value, onChange, filename }) {
  return (
    <div className="flex-1 overflow-hidden">
      <MonacoEditor
        height="100%"
        language={getLang(filename)}
        value={value}
        onChange={(val) => onChange(val || "")}
        theme="vs-dark"
        options={{
          fontSize: 14,
          fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
          fontLigatures: true,
          minimap: { enabled: true },
          scrollBeyondLastLine: false,
          padding: { top: 16 },
          smoothScrolling: true,
          cursorBlinking: "smooth",
          renderLineHighlight: "all",
          lineNumbers: "on",
        }}
      />
    </div>
  );
}