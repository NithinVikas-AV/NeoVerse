import { useState, useEffect, useRef } from "react";

export default function Terminal({ code, filename, triggerRun, files }) {
  const [lines, setLines] = useState([
    { text: "⚡ Mini Cursor Terminal", color: "#76e3ea" },
    { text: "Press ▶ Run to execute your code", color: "#8b949e" },
  ]);
  const [waitingInput, setWaitingInput] = useState(false);
  const [inputValue, setInputValue] = useState("");
  const [inputPrompt, setInputPrompt] = useState("");
  const inputResolveRef = useRef(null);
  const bottomRef = useRef(null);
  const codeRef = useRef(code);
  const filenameRef = useRef(filename);
  const filesRef = useRef(files);
  const isRunningRef = useRef(false);

  useEffect(() => { codeRef.current = code; }, [code]);
  useEffect(() => { filenameRef.current = filename; }, [filename]);
  useEffect(() => { filesRef.current = files; }, [files]);
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [lines]);

  const addLine = (text, color = "#e6edf3") => {
    setLines(prev => [...prev, { text, color }]);
  };

  const askInput = (prompt) => {
    return new Promise((resolve) => {
      setInputPrompt(prompt);
      setWaitingInput(true);
      inputResolveRef.current = resolve;
    });
  };

  const submitInput = () => {
    const val = inputValue;
    addLine(`${inputPrompt}${val}`, "#58a6ff");
    setInputValue("");
    setWaitingInput(false);
    setInputPrompt("");
    if (inputResolveRef.current) {
      inputResolveRef.current(val);
      inputResolveRef.current = null;
    }
  };

  const runCode = async () => {
    if (isRunningRef.current) return;
    isRunningRef.current = true;

    const code = codeRef.current;
    const filename = filenameRef.current;
    const ext = filename.split(".").pop();

    setLines([
      { text: "⚡ Mini Cursor Terminal", color: "#76e3ea" },
      { text: `$ running ${filename}...`, color: "#8b949e" },
    ]);

    const inputMatches = code.match(/input\s*\([^)]*\)/g) || [];
    const hasLoop = /while\s+(True|1)/i.test(code);
    let stdin = "";

    if (ext === "py" && inputMatches.length > 0) {
      let iterations = 1;
      if (hasLoop) {
        addLine("⚠ Loop detected. How many iterations?", "#d29922");
        const n = await askInput("iterations > ");
        iterations = Math.min(parseInt(n) || 1, 5);
      }

      addLine(`⚠ Enter ${inputMatches.length * iterations} input(s):`, "#d29922");
      const allInputs = [];
      for (let iter = 0; iter < iterations; iter++) {
        for (let i = 0; i < inputMatches.length; i++) {
          const promptMatch = inputMatches[i].match(/input\s*\(\s*["'](.+?)["']\s*\)/);
          const promptText = promptMatch ? promptMatch[1] : `input ${i + 1}: `;
          const val = await askInput(promptText);
          allInputs.push(val);
        }
      }
      stdin = allInputs.join("\n");
      addLine("Executing...", "#8b949e");
    }

    try {
      if (ext === "js") {
        addLine("Running JavaScript...", "#8b949e");
        addLine("──────────────────────────", "#30363d");

        const pairedHtml =
          Object.keys(filesRef.current).find(f => f === "index.html") ||
          Object.keys(filesRef.current).find(f => f.endsWith(".html"));

        if (pairedHtml) {
          addLine("📄 Found HTML file — launching full preview...", "#8b949e");
          let htmlContent = filesRef.current[pairedHtml];

          const pairedCss =
            Object.keys(filesRef.current).find(f => f === "style.css") ||
            Object.keys(filesRef.current).find(f => f.endsWith(".css"));

          if (pairedCss) {
            const cssContent = filesRef.current[pairedCss];
            htmlContent = htmlContent.replace("</head>", `<style>${cssContent}</style></head>`);
          }

          htmlContent = htmlContent.replace("</body>", `<script>${code}</script></body>`);

          const blob = new Blob([htmlContent], { type: "text/html" });
          const url = URL.createObjectURL(blob);
          window.open(url, "_blank");
          addLine("✅ Full webpage preview opened in new tab!", "#3fb950");
          addLine("HTML + CSS + JS combined.", "#8b949e");

        } else {
          const logs = [];
          const fakeConsole = {
            log: (...args) => logs.push(args.map(String).join(" ")),
            error: (...args) => logs.push("ERROR: " + args.map(String).join(" ")),
          };
          try {
            const fn = new Function("console", code);
            fn(fakeConsole);
            logs.forEach(l => addLine(l, "#3fb950"));
            if (logs.length === 0) addLine("✅ Done (no output)", "#3fb950");
          } catch (e) {
            addLine(`❌ ${e.message}`, "#f85149");
          }
        }

      } else if (ext === "py") {
        addLine("Loading Python runtime...", "#8b949e");
        addLine("──────────────────────────", "#30363d");

        await new Promise((resolve, reject) => {
          if (window.Sk) { resolve(); return; }
          const s1 = document.createElement("script");
          s1.src = "https://skulpt.org/js/skulpt.min.js";
          s1.onload = () => {
            const s2 = document.createElement("script");
            s2.src = "https://skulpt.org/js/skulpt-stdlib.js";
            s2.onload = resolve;
            s2.onerror = reject;
            document.head.appendChild(s2);
          };
          s1.onerror = reject;
          document.head.appendChild(s1);
        });

        addLine("Running Python...", "#8b949e");

        const stdinLines = stdin.split("\n");
        let stdinIndex = 0;

        window.Sk.configure({
          output: (text) => {
            const cleaned = text.replace(/\n$/, "");
            if (cleaned) addLine(cleaned, "#3fb950");
          },
          inputfun: () => {
            return Promise.resolve(stdinLines[stdinIndex++] || "");
          },
          inputfunTakesPrompt: true,
          read: (file) => {
            if (window.Sk.builtinFiles?.files[file] === undefined) {
              throw new Error(`File not found: '${file}'`);
            }
            return window.Sk.builtinFiles.files[file];
          },
        });

        await window.Sk.misceval.asyncToPromise(() =>
          window.Sk.importMainWithBody("<stdin>", false, code, true)
        ).catch((e) => {
          addLine(`❌ ${e.toString()}`, "#f85149");
        });

      } else if (ext === "html") {
        addLine("Opening HTML preview...", "#8b949e");
        addLine("──────────────────────────", "#30363d");

        let htmlContent = code;

        // Inject paired CSS if exists
        const pairedCss =
          Object.keys(filesRef.current).find(f => f === "style.css") ||
          Object.keys(filesRef.current).find(f => f.endsWith(".css"));
        if (pairedCss) {
          const cssContent = filesRef.current[pairedCss];
          htmlContent = htmlContent.replace("</head>", `<style>${cssContent}</style></head>`);
        }

        // Inject paired JS if exists
        const pairedJs =
          Object.keys(filesRef.current).find(f => f === "script.js") ||
          Object.keys(filesRef.current).find(f => f !== filename && f.endsWith(".js"));
        if (pairedJs) {
          const jsContent = filesRef.current[pairedJs];
          htmlContent = htmlContent.replace("</body>", `<script>${jsContent}</script></body>`);
        }

        const blob = new Blob([htmlContent], { type: "text/html" });
        const url = URL.createObjectURL(blob);
        window.open(url, "_blank");
        addLine("✅ HTML preview opened in new tab!", "#3fb950");
        if (pairedCss) addLine("🎨 CSS injected.", "#8b949e");
        if (pairedJs) addLine("📜 JS injected.", "#8b949e");

      } else if (ext === "css") {
        addLine("Previewing CSS...", "#8b949e");
        addLine("──────────────────────────", "#30363d");
        const html = `<!DOCTYPE html>
<html>
<head>
  <style>${code}</style>
</head>
<body>
  <div class="container">
    <h1>CSS Preview</h1>
    <h2>Heading 2</h2>
    <h3>Heading 3</h3>
    <p>This is a paragraph with some <strong>bold</strong> and <em>italic</em> text.</p>
    <a href="#">A link</a>
    <ul>
      <li>List item 1</li>
      <li>List item 2</li>
      <li>List item 3</li>
    </ul>
    <button>A Button</button>
    <div class="box">A div box</div>
    <input type="text" placeholder="An input field" />
  </div>
</body>
</html>`;
        const blob = new Blob([html], { type: "text/html" });
        const url = URL.createObjectURL(blob);
        window.open(url, "_blank");
        addLine("✅ CSS preview opened in new tab!", "#3fb950");
        addLine("Your styles applied to sample HTML elements.", "#8b949e");

      } else {
        addLine(`❌ Cannot run .${ext} in browser`, "#f85149");
        addLine(`Supported: .py .js .html .css`, "#d29922");
        addLine(`For C++, Java, Go — a backend server is needed.`, "#8b949e");
      }

      addLine("──────────────────────────", "#30363d");

    } catch (err) {
      addLine(`❌ Error: ${err.message}`, "#f85149");
    }

    isRunningRef.current = false;
  };

  useEffect(() => {
    if (triggerRun > 0) runCode();
  }, [triggerRun]);

  return (
    <div style={{ height: "240px", background: "#0d1117", borderTop: "1px solid #30363d", display: "flex", flexDirection: "column" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "4px 16px", background: "#161b22", borderBottom: "1px solid #30363d", flexShrink: 0 }}>
        <span style={{ fontSize: "11px", color: "#8b949e", textTransform: "uppercase", letterSpacing: "0.1em", display: "flex", alignItems: "center", gap: "6px" }}>
          <span style={{ width: "8px", height: "8px", borderRadius: "50%", background: "#3fb950", display: "inline-block" }}></span>
          Terminal
        </span>
        <button
          onClick={() => setLines([{ text: "⚡ Mini Cursor Terminal", color: "#76e3ea" }])}
          style={{ fontSize: "11px", color: "#ffffff", background: "none", border: "none", cursor: "pointer" }}
        >
          Clear
        </button>
      </div>

      <div style={{ flex: 1, overflowY: "auto", padding: "8px 12px", fontFamily: "monospace", fontSize: "13px", lineHeight: "1.6" }}>
        {lines.map((line, i) => (
          <div key={i} style={{ color: line.color, whiteSpace: "pre-wrap", wordBreak: "break-all" }}>
            {line.text}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {waitingInput && (
        <div style={{ display: "flex", alignItems: "center", padding: "6px 12px", borderTop: "1px solid #30363d", background: "#161b22", gap: "8px" }}>
          <span style={{ color: "#58a6ff", fontFamily: "monospace", fontSize: "13px", whiteSpace: "nowrap" }}>{inputPrompt}</span>
          <input
            autoFocus
            value={inputValue}
            onChange={e => setInputValue(e.target.value)}
            onKeyDown={e => e.key === "Enter" && submitInput()}
            style={{ flex: 1, background: "transparent", border: "none", outline: "none", color: "#e6edf3", fontFamily: "monospace", fontSize: "13px" }}
            placeholder="Type and press Enter..."
          />
          <button
            onClick={submitInput}
            style={{ background: "#1f6feb", border: "none", color: "white", padding: "2px 10px", borderRadius: "4px", cursor: "pointer", fontSize: "12px" }}
          >
            Enter
          </button>
        </div>
      )}
    </div>
  );
}