import { useState, useEffect, useRef, useCallback } from "react";
import IDEWrapper from "./components/IDEWrapper";

const API = "/api/v1";

// ─── DESIGN SYSTEM ────────────────────────────────────────────────────────────
const COLORS = {
  bg: "#0a0c0f", surface: "#111418", surfaceAlt: "#161b22",
  border: "#21262d", borderBright: "#30363d",
  amber: "#f0a500", amberDim: "#7a5200",
  green: "#39d353", greenDim: "#1a4a1f",
  red: "#f85149", blue: "#58a6ff", purple: "#bc8cff",
  text: "#e6edf3", textMuted: "#8b949e", textDim: "#484f58",
};

const STYLES = `
  @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Barlow+Condensed:wght@400;600;700;800&display=swap');
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: ${COLORS.bg}; color: ${COLORS.text}; font-family: 'Barlow Condensed', sans-serif; min-height: 100vh; }
  .mono { font-family: 'JetBrains Mono', monospace; }
  ::-webkit-scrollbar { width: 4px; } ::-webkit-scrollbar-track { background: ${COLORS.bg}; } ::-webkit-scrollbar-thumb { background: ${COLORS.borderBright}; border-radius: 2px; }
  @keyframes pulse-amber { 0%,100%{opacity:1} 50%{opacity:.4} }
  @keyframes slide-in { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
  @keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }
  @keyframes stream-in { from{opacity:0;transform:translateX(-4px)} to{opacity:1;transform:translateX(0)} }
  .badge{display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:3px;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-family:'JetBrains Mono',monospace}
  .btn{display:inline-flex;align-items:center;gap:6px;padding:8px 16px;border-radius:4px;font-family:'Barlow Condensed',sans-serif;font-size:14px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;cursor:pointer;border:none;transition:all .15s ease}
  .btn:disabled{opacity:.4;cursor:not-allowed}
  .btn-primary{background:${COLORS.amber};color:#000} .btn-primary:hover:not(:disabled){background:#ffc107}
  .btn-ghost{background:transparent;color:${COLORS.textMuted};border:1px solid ${COLORS.border}} .btn-ghost:hover:not(:disabled){border-color:${COLORS.borderBright};color:${COLORS.text}}
  .btn-danger{background:transparent;color:${COLORS.red};border:1px solid ${COLORS.red}44} .btn-danger:hover:not(:disabled){background:${COLORS.red}22}
  .card{background:${COLORS.surface};border:1px solid ${COLORS.border};border-radius:6px}
  .input-field{background:${COLORS.bg};border:1px solid ${COLORS.border};border-radius:4px;color:${COLORS.text};font-family:'Barlow Condensed',sans-serif;font-size:15px;padding:8px 12px;width:100%;transition:border-color .15s;outline:none}
  .input-field:focus{border-color:${COLORS.amber}} .input-field::placeholder{color:${COLORS.textDim}}
  select.input-field option{background:${COLORS.surface}}
  .tab-bar{display:flex;border-bottom:1px solid ${COLORS.border}}
  .tab{padding:10px 20px;font-size:13px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;cursor:pointer;color:${COLORS.textMuted};border-bottom:2px solid transparent;transition:all .15s;font-family:'Barlow Condensed',sans-serif;background:none;border-top:none;border-left:none;border-right:none}
  .tab.active{color:${COLORS.amber};border-bottom-color:${COLORS.amber}} .tab:hover:not(.active){color:${COLORS.text}}
  .module-card{background:${COLORS.surfaceAlt};border:1px solid ${COLORS.border};border-radius:6px;transition:all .15s}
  .module-card:hover{border-color:${COLORS.borderBright}} .module-card.selected{border-color:${COLORS.amber};box-shadow:0 0 0 1px ${COLORS.amber}33}
  .log-line{font-family:'JetBrains Mono',monospace;font-size:12px;line-height:1.6;animation:stream-in .1s ease both;display:flex;gap:10px}
  .cursor-blink{animation:blink 1s step-end infinite}
  .sidebar{background:${COLORS.surface};border-right:1px solid ${COLORS.border};height:calc(100vh - 52px);overflow-y:auto;position:sticky;top:52px;padding:16px}
  .sidebar-item{padding:10px 12px;border-radius:6px;cursor:pointer;transition:all .15s;border:1px solid transparent}
  .sidebar-item:hover{background:${COLORS.surfaceAlt};border-color:${COLORS.borderBright}}
  .sidebar-item.active{border-color:${COLORS.amber};background:${COLORS.amber}0d}
  .score-gauge{display:flex;flex-direction:column;align-items:center;gap:4px;flex:1;padding:16px 12px;border-radius:6px;background:${COLORS.surfaceAlt};border:1px solid ${COLORS.border}}
`;

// ─── BUILT-IN MODULE DEFINITIONS (UI metadata only) ──────────────────────────
const BUILT_IN_MODULES = [
  { id:"requirements", name:"Requirements Analysis", type:"prompt", icon:"📋", description:"Generates functional & security requirements", llmHint:"gemini", color:"#58a6ff", what:"Extracts functional + security requirements from your project description using a structured LLM prompt.", why:"Security requirements as the FIRST step — before any code is written.", defaultCriteria:"Output must contain both functional requirements AND security requirements sections with at least 5 items each." },
  { id:"design", name:"Design Generation", type:"prompt", icon:"🏗️", description:"System architecture and component breakdown", llmHint:"gemini", color:"#bc8cff", what:"Generates architecture, data flows, and API boundaries from requirements.", why:"Catches insecure design patterns before they're baked into code.", defaultCriteria:"Output must describe system components, data flows, and API boundaries." },
  { id:"threat_model", name:"Threat Modeling", type:"tool+prompt", icon:"🎯", description:"STRIDE/DREAD + live Tavily threat intelligence", llmHint:"gemini", color:"#f0a500", what:"Searches for live CVEs via Tavily, then runs STRIDE/DREAD analysis with real-world context.", why:"Context-aware threat analysis using current CVEs, not generic checklists.", defaultCriteria:"Output must include STRIDE analysis with specific threats identified and DREAD severity ratings." },
  { id:"secure_code", name:"Secure Code Generation", type:"prompt", icon:"⚡", description:"Code generation with OWASP controls baked in", llmHint:"groq", color:"#39d353", what:"Generates code with the threat model as explicit context so mitigations are baked in.", why:"Groq LLaMA used here for 10x faster code generation.", defaultCriteria:"Output must contain actual code with security controls (input validation, auth, error handling)." },
  { id:"sast", name:"SAST Scan", type:"tool", icon:"🔍", description:"Semgrep static analysis", llmHint:null, color:"#f85149", what:"Runs Semgrep on generated code, returns findings by severity.", why:"Deterministic — catches what LLMs miss, no hallucinations.", defaultCriteria:"Output must contain a findings summary with severity levels." },
  { id:"report", name:"Security Report", type:"prompt", icon:"📊", description:"Executive security report from all outputs", llmHint:"gemini", color:"#58a6ff", what:"Aggregates all module outputs into an executive report with risk matrix and remediation roadmap.", why:"One document for stakeholders, auditors, and the dev team.", defaultCriteria:"Output must have an executive summary, risk matrix, and remediation recommendations." },
];

// ─── COMPONENTS ──────────────────────────────────────────────────────────────
const StatusBadge = ({ status }) => {
  const cfgs = {
    pass:{bg:"#1a4a1f",color:"#39d353",label:"PASS"}, fail:{bg:"#3d0f0a",color:"#f85149",label:"FAIL"},
    running:{bg:"#1a2a3d",color:"#58a6ff",label:"RUNNING"}, pending:{bg:"#21262d",color:"#8b949e",label:"PENDING"},
    complete:{bg:"#1a4a1f",color:"#39d353",label:"COMPLETE"}, failed:{bg:"#3d0f0a",color:"#f85149",label:"FAILED"},
    prompt:{bg:"#1a1a3d",color:"#bc8cff",label:"PROMPT"}, tool:{bg:"#1a2a1a",color:"#39d353",label:"TOOL"},
    "tool+prompt":{bg:"#2a1a0a",color:"#f0a500",label:"TOOL+LLM"}, custom:{bg:"#1a1a2a",color:"#bc8cff",label:"CUSTOM"},
  };
  const c = cfgs[status] || cfgs.pending;
  return <span className="badge" style={{background:c.bg,color:c.color}}>{c.label}</span>;
};

const LogLine = ({ log }) => {
  const colors = {system:COLORS.amber,info:COLORS.textMuted,llm:COLORS.blue,tool:COLORS.purple,warn:"#ffa657",pass:COLORS.green,fail:COLORS.red,module:COLORS.text,error:COLORS.red,routing:"#2dd4bf"};
  return (
    <div className="log-line" style={{color:colors[log.type]||COLORS.textMuted}}>
      <span style={{color:COLORS.textDim,flexShrink:0}}>›</span>
      <span>{log.msg}</span>
    </div>
  );
};

const BackendStatus = ({ status }) => (
  <div style={{display:"flex",alignItems:"center",gap:6,fontSize:12,fontFamily:"'JetBrains Mono'"}}>
    <div style={{width:7,height:7,borderRadius:"50%",background:status==="connected"?COLORS.green:status==="checking"?COLORS.amber:COLORS.red,animation:status==="checking"?"pulse-amber 1s infinite":"none"}}/>
    <span style={{color:status==="connected"?COLORS.green:status==="checking"?COLORS.amber:COLORS.red}}>
      {status==="connected"?"API CONNECTED":status==="checking"?"CONNECTING...":"API OFFLINE"}
    </span>
  </div>
);


// ─── UTILS ────────────────────────────────────────────────────────────────────
const parseMarkdownToFiles = (markdown) => {
  const files = {};
  const codeBlockRegex = /```(\w+)?\n([\s\S]*?)```/g;
  let match;
  let fileCount = 1;
  while ((match = codeBlockRegex.exec(markdown)) !== null) {
    const lang = match[1] || "txt";
    const content = match[2];
    let ext = lang;
    if (lang === "javascript") ext = "js";
    if (lang === "python") ext = "py";
    if (lang === "typescript") ext = "ts";
    if (lang === "json") ext = "json";
    if (lang === "javascriptreact" || lang === "jsx") ext = "jsx";
    if (lang === "bash" || lang === "sh") ext = "sh";
    files[`file${fileCount}.${ext}`] = content;
    fileCount++;
  }
  if (Object.keys(files).length === 0) {
    files["output.md"] = markdown;
  }
  return files;
};

// ─── MAIN APP ─────────────────────────────────────────────────────────────────
export default function App() {
  const [tab, setTab] = useState("builder");
  const [backendStatus, setBackendStatus] = useState("checking");
  const [notifyOnComplete, setNotifyOnComplete] = useState(false);

  // ── Workflow state ─────────────────────────────────────────────────────────
  const [savedWorkflows, setSavedWorkflows] = useState([]);
  const [selectedModules, setSelectedModules] = useState([
    {id:"requirements",llm:"gemini",retries:3,completion_criteria:"",require_approval:false},
    {id:"design",llm:"gemini",retries:3,completion_criteria:"",require_approval:false},
    {id:"threat_model",llm:"gemini",retries:2,completion_criteria:"",require_approval:false},
    {id:"secure_code",llm:"groq",retries:2,completion_criteria:"",require_approval:false},
    {id:"sast",llm:null,retries:1,completion_criteria:"",require_approval:false},
    {id:"report",llm:"gemini",retries:2,completion_criteria:"",require_approval:false},
  ]);
  const [pendingApproval, setPendingApproval] = useState(null);  // {module_id, output_preview}
  const [runningCost, setRunningCost] = useState(0);
  const [runningTokens, setRunningTokens] = useState(0);
  const [workflowName, setWorkflowName] = useState("My SSDLC Workflow");
  const [projectInput, setProjectInput] = useState("A REST API for a financial transaction system with user authentication, payment processing, and audit logging.");
  const [expandedModule, setExpandedModule] = useState(null);
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState("");

  // ── Execution state ────────────────────────────────────────────────────────
  const [running, setRunning] = useState(false);
  const [runComplete, setRunComplete] = useState(false);
  const [logs, setLogs] = useState([]);
  const [runStats, setRunStats] = useState(null);
  const [moduleStatuses, setModuleStatuses] = useState({});
  const [currentRunId, setCurrentRunId] = useState(null);
  const [runError, setRunError] = useState("");
  const [runResults, setRunResults] = useState(null);
  const [viewingOutput, setViewingOutput] = useState(null);
  const [showIDE, setShowIDE] = useState(false);
  const logsRef = useRef(null);
  const esRef = useRef(null);
  const notifyRef = useRef(false);
  useEffect(() => { notifyRef.current = notifyOnComplete; }, [notifyOnComplete]);

  // ── Custom modules state ───────────────────────────────────────────────────
  const [customModules, setCustomModules] = useState([]);
  const [showCustomForm, setShowCustomForm] = useState(false);
  const [editingCustom, setEditingCustom] = useState(null);
  const [customForm, setCustomForm] = useState({
    name:"", description:"", icon:"🔧", color:"#8b949e",
    prompt_template:"", llm_provider:"gemini",
    completion_criteria:"", use_full_context:true, tags:"",
  });
  const [customSaving, setCustomSaving] = useState(false);
  const [customError, setCustomError] = useState("");

  // ── Auto-scroll logs ───────────────────────────────────────────────────────
  useEffect(() => {
    if (logsRef.current) logsRef.current.scrollTop = logsRef.current.scrollHeight;
  }, [logs]);

  // ── Check backend health on mount ─────────────────────────────────────────
  useEffect(() => {
    const check = async () => {
      try {
        const r = await fetch(`${API}/health/live`, {signal: AbortSignal.timeout(3000)});
        setBackendStatus(r.ok ? "connected" : "offline");
      } catch { setBackendStatus("offline"); }
    };
    check();
    const t = setInterval(check, 10000);
    return () => clearInterval(t);
  }, []);

  // ── Load saved workflows and custom modules ────────────────────────────────
  useEffect(() => {
    if (backendStatus !== "connected") return;
    fetch(`${API}/workflows/`).then(r=>r.json()).then(setSavedWorkflows).catch(()=>{});
    fetch(`${API}/modules/custom`).then(r=>r.json()).then(d=>setCustomModules(Array.isArray(d)?d:[])).catch(()=>{});
  }, [backendStatus]);

  // ── Helpers ────────────────────────────────────────────────────────────────
  const allModulesMeta = [
    ...BUILT_IN_MODULES,
    ...customModules.map(m => ({id:m.slug,name:m.name,type:"custom",icon:m.icon,color:m.color,description:m.description||"Custom module",llmHint:m.llm_provider})),
  ];

  const orderedSelected = selectedModules.map(sel => {
    const meta = allModulesMeta.find(m => m.id === sel.id) || {id:sel.id,name:sel.id,type:"custom",icon:"🔧",color:"#8b949e"};
    return {...meta, config: sel};
  });

  const toggleModule = (id) => {
    if (selectedModules.find(m => m.id === id)) {
      setSelectedModules(p => p.filter(m => m.id !== id));
    } else {
      const meta = allModulesMeta.find(m => m.id === id);
      setSelectedModules(p => [...p, {id, llm: meta?.llmHint || "gemini", retries: 2, completion_criteria: "", require_approval: false}]);
    }
  };

  const updateModuleConfig = (id, key, value) => {
    setSelectedModules(p => p.map(m => m.id === id ? {...m, [key]: value} : m));
  };

  // ── Save workflow to backend ───────────────────────────────────────────────
  const saveWorkflow = async () => {
    if (backendStatus !== "connected") { setSaveMsg("Backend offline"); return; }
    setSaving(true); setSaveMsg("");
    try {
      const payload = {
        name: workflowName,
        modules: selectedModules.map((m, i) => ({id: m.id, llm: m.llm, retries: m.retries, position: i, completion_criteria: m.completion_criteria || null, require_approval: m.require_approval || false})),
      };
      const r = await fetch(`${API}/workflows/`, {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify(payload),
      });
      if (!r.ok) throw new Error(await r.text());
      const wf = await r.json();
      setSavedWorkflows(p => [wf, ...p]);
      setSaveMsg(`Saved as ID #${wf.id}`);
    } catch (e) { setSaveMsg("Save failed: " + e.message); }
    finally { setSaving(false); setTimeout(() => setSaveMsg(""), 4000); }
  };

  // ── Execute workflow (real backend call) ───────────────────────────────────
  const startRun = async () => {
    if (running || selectedModules.length === 0) return;
    if (backendStatus !== "connected") {
      setRunError("Backend is offline. Start the backend with: uvicorn main:app --reload");
      return;
    }

    setTab("execution");
    setRunning(true);
    setRunComplete(false);
    setLogs([]);
    setRunStats(null);
    setRunError("");
    setRunResults(null);
    setViewingOutput(null);
    setModuleStatuses({});
    setRunningCost(0);
    setRunningTokens(0);

    // Close any existing SSE stream
    if (esRef.current) esRef.current.close();

    try {
      // Step 1: Save workflow if not saved, or use existing
      addLog("system", "🚀 Saving workflow configuration...");
      const wfPayload = {
        name: workflowName,
        modules: selectedModules.map((m, i) => ({id: m.id, llm: m.llm, retries: m.retries, position: i, completion_criteria: m.completion_criteria || null, require_approval: m.require_approval || false})),
      };
      const wfRes = await fetch(`${API}/workflows/`, {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify(wfPayload),
      });
      if (!wfRes.ok) throw new Error("Failed to save workflow: " + await wfRes.text());
      const wf = await wfRes.json();
      addLog("info", `✓ Workflow saved (ID: ${wf.id})`);

      // Step 2: Normalize input
      addLog("system", "📡 Normalizing project input...");
      const inputRes = await fetch(`${API}/input/normalize`, {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({description: projectInput}),
      });
      if (!inputRes.ok) throw new Error("Input normalization failed: " + await inputRes.text());
      const projectContext = await inputRes.json();
      addLog("info", `✓ Input normalized — project: "${projectContext.project_name}"`);

      // Step 3: Start the run
      addLog("system", `🔧 Starting execution (${selectedModules.length} modules)...`);
      const runRes = await fetch(`${API}/executions/${wf.id}/run`, {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({project_input: projectContext}),
      });
      if (!runRes.ok) throw new Error("Failed to start run: " + await runRes.text());
      const run = await runRes.json();
      setCurrentRunId(run.id);
      addLog("info", `✓ Run started (ID: ${run.id})`);

      // Step 4: Stream logs via SSE
      addLog("system", "📡 Connecting to live log stream...");
      const es = new EventSource(`${API}/executions/${run.id}/stream`);
      esRef.current = es;

      es.onmessage = (event) => {
        try {
          const entry = JSON.parse(event.data);

          if (entry.type === "done") {
            es.close();
            setRunning(false);
            setRunComplete(true);
            setPendingApproval(null);
            fetch(`${API}/executions/${run.id}`)
              .then(r => r.json())
              .then(finalRun => {
                const totalTokens = (finalRun.total_input_tokens || 0) + (finalRun.total_output_tokens || 0);
                const totalCost = finalRun.estimated_cost_usd || 0;
                setRunStats({
                  tokens: totalTokens,
                  cost: totalCost,
                  status: finalRun.status,
                  moduleCount: selectedModules.length,
                  securityScore: finalRun.security_score,
                  accuracyScore: finalRun.accuracy_score,
                  semgrepResults: finalRun.semgrep_results,
                });
                if (finalRun.results) {
                  setRunResults(finalRun.results);
                  const firstKey = Object.keys(finalRun.results)[0];
                  if (firstKey) setViewingOutput(firstKey);
                }
                if (finalRun.status === "failed") {
                  setRunError(finalRun.error_message || "Workflow failed");
                }
                // Browser notification
                if (notifyRef.current && Notification.permission === "granted") {
                  const status = finalRun.status === "failed" ? "❌ FAILED" : "✅ Complete";
                  new Notification(`SSDLC Workflow ${status}`, {
                    body: `${workflowName}\nTokens: ${totalTokens.toLocaleString()} · Cost: $${totalCost < 0.001 ? '<0.001' : totalCost.toFixed(3)}`,
                    icon: "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><text y='28' font-size='28'>🛡️</text></svg>",
                    tag: `ssdlc-run-${run.id}`,
                  });
                }
              })
              .catch(() => { setRunning(false); setRunComplete(true); });
            return;
          }

          // Human approval gate
          if (entry.type === "approval_required") {
            setPendingApproval({ module_id: entry.module_id, output_preview: entry.output_preview });
            addLog("system", `⏸ ${entry.msg}`, entry.module_id);
            return;
          }

          // Update module status tracking
          if (entry.module_id) {
            if (entry.type === "pass") {
              setModuleStatuses(p => ({...p, [entry.module_id]: "pass"}));
              // Track running cost/tokens
              if (entry.cost_usd) setRunningCost(p => p + entry.cost_usd);
              if (entry.tokens) setRunningTokens(p => p + entry.tokens);
            } else if (["llm","tool","info","warn"].includes(entry.type)) {
              setModuleStatuses(p => ({...p, [entry.module_id]: p[entry.module_id] === "pass" ? "pass" : "running"}));
            } else if (entry.type === "fail") {
              setModuleStatuses(p => ({...p, [entry.module_id]: "fail"}));
            }
          }

          addLog(entry.type || "info", entry.msg || "", entry.module_id);
        } catch {}
      };

      es.onerror = () => {
        es.close();
        setRunning(false);
        setRunComplete(true);
        addLog("warn", "⚠ Log stream disconnected — run may still be processing");
      };

    } catch (e) {
      setRunning(false);
      setRunComplete(true);
      setRunError(e.message);
      addLog("fail", `✗ ${e.message}`);
    }
  };

  const addLog = (type, msg, moduleId = null) => {
    setLogs(p => [...p, {type, msg, mod: moduleId, ts: Date.now()}]);
  };

  const cancelRun = async () => {
    if (esRef.current) esRef.current.close();
    if (currentRunId) {
      await fetch(`${API}/executions/${currentRunId}/cancel`, {method:"POST"}).catch(()=>{});
    }
    setRunning(false);
    addLog("warn", "⚠ Run cancelled by user");
  };

  // ── Custom module handlers ─────────────────────────────────────────────────
  const resetCustomForm = () => {
    setCustomForm({name:"",description:"",icon:"🔧",color:"#8b949e",prompt_template:"",llm_provider:"gemini",completion_criteria:"",use_full_context:true,tags:""});
    setEditingCustom(null); setCustomError("");
  };

  const saveCustomModule = async () => {
    if (!customForm.name.trim()) { setCustomError("Name is required"); return; }
    if (!customForm.prompt_template.trim()) { setCustomError("Prompt template is required"); return; }
    if (backendStatus !== "connected") { setCustomError("Backend is offline"); return; }
    setCustomSaving(true); setCustomError("");
    try {
      const payload = {...customForm, tags: customForm.tags ? customForm.tags.split(",").map(t=>t.trim()).filter(Boolean) : []};
      const url = editingCustom ? `${API}/modules/custom/${editingCustom.id}` : `${API}/modules/custom`;
      const method = editingCustom ? "PUT" : "POST";
      const res = await fetch(url, {method, headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
      if (!res.ok) throw new Error(await res.text());
      const saved = await res.json();
      if (editingCustom) {
        setCustomModules(p => p.map(m => m.id === saved.id ? saved : m));
      } else {
        setCustomModules(p => [saved, ...p]);
      }
      setShowCustomForm(false); resetCustomForm();
    } catch (e) { setCustomError(e.message || "Save failed"); }
    finally { setCustomSaving(false); }
  };

  const deleteCustomModule = async (mod) => {
    if (!confirm(`Delete "${mod.name}"?`)) return;
    await fetch(`${API}/modules/custom/${mod.id}`, {method:"DELETE"});
    setCustomModules(p => p.filter(m => m.id !== mod.id));
    setSelectedModules(p => p.filter(m => m.id !== mod.slug));
  };

  const addCustomToWorkflow = (mod) => {
    if (!selectedModules.find(m => m.id === mod.slug)) {
      setSelectedModules(p => [...p, {id:mod.slug, llm:mod.llm_provider, retries:2}]);
    }
    setTab("builder");
  };

  // ─── RENDER ────────────────────────────────────────────────────────────────
  return (
    <>
      <style>{STYLES}</style>
      <div style={{minHeight:"100vh",background:COLORS.bg}}>

        {/* TOP BAR */}
        <div style={{background:COLORS.surface,borderBottom:`1px solid ${COLORS.border}`,padding:"0 24px",display:"flex",alignItems:"center",gap:16,height:52,position:"sticky",top:0,zIndex:100}}>
          <div style={{display:"flex",alignItems:"center",gap:10,marginRight:8}}>
            <div style={{width:28,height:28,background:COLORS.amber,borderRadius:4,display:"flex",alignItems:"center",justifyContent:"center",fontSize:14,fontWeight:900,color:"#000",fontFamily:"'Barlow Condensed'"}}>S</div>
            <span style={{fontFamily:"'Barlow Condensed'",fontSize:18,fontWeight:800,letterSpacing:"0.04em"}}>SSDLC<span style={{color:COLORS.amber}}>·</span>BUILDER</span>
          </div>
          <div className="tab-bar" style={{border:"none",flex:1}}>
            {[
              {id:"builder",label:"⚙ Workflow Builder"},
              {id:"execution",label:"▶ Execution"},
              {id:"custom",label:"🧩 Custom Modules"},
              {id:"runs",label:"📋 Run History"},
            ].map(t => (
              <button key={t.id} className={`tab ${tab===t.id?"active":""}`} onClick={()=>setTab(t.id)}>{t.label}</button>
            ))}
          </div>
          <div style={{marginLeft:"auto",display:"flex",alignItems:"center",gap:12}}>
            <BackendStatus status={backendStatus}/>
            {running && <div style={{display:"flex",alignItems:"center",gap:6,color:COLORS.amber,fontSize:13,fontFamily:"'JetBrains Mono'"}}>
              <div style={{width:8,height:8,background:COLORS.amber,borderRadius:"50%",animation:"pulse-amber 1s infinite"}}/>RUNNING
            </div>}
            {runComplete && !running && <div style={{color:COLORS.green,fontSize:13,fontFamily:"'JetBrains Mono'"}}>✓ COMPLETE</div>}
          </div>
        </div>

        {/* Backend offline banner */}
        {backendStatus === "offline" && (
          <div style={{background:"#3d0f0a",borderBottom:`1px solid ${COLORS.red}44`,padding:"10px 24px",display:"flex",alignItems:"center",gap:10}}>
            <span style={{color:COLORS.red,fontSize:13,fontFamily:"'JetBrains Mono'"}}>⚠ Backend offline.</span>
            <span style={{color:COLORS.textMuted,fontSize:13}}>Start it with:</span>
            <code style={{background:COLORS.bg,padding:"2px 10px",borderRadius:3,color:COLORS.green,fontFamily:"'JetBrains Mono'",fontSize:12}}>cd backend && uvicorn main:app --reload</code>
          </div>
        )}

        {/* ── BUILDER TAB ── */}
        {tab === "builder" && (
          <div style={{display:"flex",minHeight:"calc(100vh - 52px)"}}>
            {/* ── Left Sidebar: Saved Workflows ── */}
            <div className="sidebar" style={{width:280,minWidth:280,flexShrink:0}}>
              <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",marginBottom:16}}>
                <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",textTransform:"uppercase"}}>Saved Workflows</div>
                <span className="badge" style={{background:COLORS.amber+'22',color:COLORS.amber}}>{savedWorkflows.length}</span>
              </div>
              <div style={{display:"flex",gap:6,marginBottom:12}}>
                <button className="btn btn-ghost" style={{flex:1,padding:"6px 8px",fontSize:11,justifyContent:"center"}} onClick={() => document.getElementById("import-wf-input").click()} disabled={backendStatus!=="connected"}>
                  📂 Import
                </button>
                <input id="import-wf-input" type="file" accept=".json" style={{display:"none"}} onChange={async (e) => {
                  const file = e.target.files?.[0];
                  if (!file) return;
                  try {
                    const text = await file.text();
                    const json = JSON.parse(text);
                    const res = await fetch(`${API}/workflows/import`, {
                      method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify(json)
                    });
                    if (!res.ok) throw new Error("Import failed");
                    const imported = await res.json();
                    setSavedWorkflows(p => [...p, imported]);
                    setSaveMsg(`✓ Imported "${imported.name}"`);
                    setTimeout(() => setSaveMsg(""), 3000);
                  } catch(err) { setSaveMsg(`Import failed: ${err.message}`); }
                  e.target.value = "";
                }}/>
              </div>
              {saveMsg && <div style={{fontSize:11,color:saveMsg.includes("failed")?COLORS.red:COLORS.green,fontFamily:"'JetBrains Mono'",marginBottom:8,padding:"4px 8px",borderRadius:4,background:saveMsg.includes("failed")?COLORS.red+'11':COLORS.green+'11'}}>{saveMsg}</div>}
              {savedWorkflows.length === 0 ? (
                <div style={{padding:"24px 12px",textAlign:"center"}}>
                  <div style={{fontSize:28,marginBottom:8,opacity:0.4}}>📁</div>
                  <div style={{fontSize:12,color:COLORS.textDim,lineHeight:1.5}}>No saved workflows yet.<br/>Build a pipeline and click Save.</div>
                </div>
              ) : (
                <div style={{display:"flex",flexDirection:"column",gap:4}}>
                  {savedWorkflows.map(wf => (
                    <div key={wf.id} className="sidebar-item" onClick={() => {
                      setWorkflowName(wf.name);
                      setSelectedModules(wf.modules.map(m => ({id:m.module_id,llm:m.llm_provider,retries:m.retry_limit,completion_criteria:m.completion_criteria||"",require_approval:m.require_approval||false})));
                    }}>
                      <div style={{display:"flex",alignItems:"center",gap:6,marginBottom:4}}>
                        <span style={{fontSize:13,fontWeight:700,color:COLORS.text,flex:1,overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"}}>{wf.name}</span>
                      </div>
                      <div style={{display:"flex",alignItems:"center",gap:6}}>
                        <span style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim}}>#{wf.id} · {wf.modules?.length || 0} modules</span>
                        <div style={{marginLeft:"auto",display:"flex",gap:4}}>
                          <button style={{background:"none",border:"none",cursor:"pointer",fontSize:12,padding:"2px 4px",borderRadius:3,color:COLORS.textMuted,transition:"color .15s"}} title="Export" onClick={async (e) => {
                            e.stopPropagation();
                            try {
                              const res = await fetch(`${API}/workflows/${wf.id}/export`);
                              const data = await res.json();
                              const blob = new Blob([JSON.stringify(data, null, 2)], {type:"application/json"});
                              const url = URL.createObjectURL(blob);
                              const a = document.createElement("a");
                              a.href = url; a.download = `workflow_${wf.name.replace(/\s+/g,"_")}.json`; a.click();
                              URL.revokeObjectURL(url);
                            } catch(e) { setSaveMsg("Export failed"); }
                          }}>📤</button>
                          <button style={{background:"none",border:"none",cursor:"pointer",fontSize:12,padding:"2px 4px",borderRadius:3,color:COLORS.red,opacity:0.6,transition:"opacity .15s"}} title="Delete" onClick={async (e) => {
                            e.stopPropagation();
                            if (!confirm(`Delete workflow "${wf.name}"?`)) return;
                            try {
                              await fetch(`${API}/workflows/${wf.id}`, {method:"DELETE"});
                              setSavedWorkflows(p => p.filter(w => w.id !== wf.id));
                            } catch(e) { setSaveMsg("Delete failed"); }
                          }}>🗑</button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* ── Main Content Area ── */}
            <div style={{flex:1,padding:"24px",maxWidth:1100,margin:"0 auto"}}>
              <div className="card" style={{padding:20,marginBottom:20}}>
                <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",textTransform:"uppercase",marginBottom:12}}>Workflow Configuration</div>
                <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:16,marginBottom:16}}>
                  <div>
                    <label style={{fontSize:12,color:COLORS.textMuted,display:"block",marginBottom:6}}>WORKFLOW NAME</label>
                    <input className="input-field" value={workflowName} onChange={e=>setWorkflowName(e.target.value)}/>
                  </div>
                  <div>
                    <label style={{fontSize:12,color:COLORS.textMuted,display:"block",marginBottom:6}}>COMPLETION JUDGE</label>
                    <select className="input-field"><option>Ollama (Local — Free)</option><option>Gemini Flash</option></select>
                  </div>
                </div>
                <div style={{marginBottom:16}}>
                  <label style={{fontSize:12,color:COLORS.textMuted,display:"block",marginBottom:6}}>PROJECT INPUT (sent to first module)</label>
                  <textarea className="input-field" rows={3} value={projectInput} onChange={e=>setProjectInput(e.target.value)} style={{resize:"vertical"}}/>
                </div>
                <div style={{display:"flex",gap:10,alignItems:"center",flexWrap:"wrap"}}>
                  <button className="btn btn-ghost" onClick={saveWorkflow} disabled={saving||backendStatus!=="connected"}>
                    {saving ? "Saving..." : "💾 Save Workflow"}
                  </button>
                  <label style={{display:"flex",alignItems:"center",gap:6,cursor:"pointer",fontSize:12,fontFamily:"'JetBrains Mono'",color:notifyOnComplete?COLORS.green:COLORS.textMuted}}>
                    <input type="checkbox" checked={notifyOnComplete} onChange={async(e)=>{
                      if(e.target.checked && Notification.permission!=="granted"){
                        const perm = await Notification.requestPermission();
                        if(perm!=="granted"){setNotifyOnComplete(false);return;}
                      }
                      setNotifyOnComplete(e.target.checked);
                    }} style={{accentColor:COLORS.green}}/>
                    🔔 NOTIFY ON COMPLETE
                  </label>
                </div>
              </div>

              <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:20}}>
                {/* Module Library */}
                <div>
                  <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",textTransform:"uppercase",marginBottom:12}}>Module Library</div>
                  <div style={{display:"flex",flexDirection:"column",gap:8}}>
                    {allModulesMeta.map(mod => {
                      const isSelected = !!selectedModules.find(m => m.id === mod.id);
                      const isExpanded = expandedModule === mod.id;
                      return (
                        <div key={mod.id} className={`module-card ${isSelected?"selected":""}`} style={{overflow:"hidden"}}>
                          <div style={{padding:"12px 16px",display:"flex",alignItems:"center",gap:12,cursor:"pointer"}} onClick={()=>setExpandedModule(isExpanded?null:mod.id)}>
                            <span style={{fontSize:20}}>{mod.icon}</span>
                            <div style={{flex:1,minWidth:0}}>
                              <div style={{display:"flex",alignItems:"center",gap:8,marginBottom:2}}>
                                <span style={{fontSize:15,fontWeight:700,color:isSelected?mod.color:COLORS.text}}>{mod.name}</span>
                                <StatusBadge status={mod.type}/>
                              </div>
                              <div style={{fontSize:12,color:COLORS.textMuted}}>{mod.description}</div>
                            </div>
                            <button className={isSelected?"btn btn-danger":"btn btn-primary"} style={{flexShrink:0,padding:"6px 12px",fontSize:12}}
                              onClick={e=>{e.stopPropagation();toggleModule(mod.id);}}>
                              {isSelected?"Remove":"+ Add"}
                            </button>
                          </div>
                          {isExpanded && mod.what && (
                            <div style={{padding:"0 16px 16px",borderTop:`1px solid ${COLORS.border}`,animation:"slide-in .15s ease"}}>
                              <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:12,marginTop:12}}>
                                <div>
                                  <div style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",marginBottom:6}}>WHAT IT DOES</div>
                                  <p style={{fontSize:12,color:COLORS.textMuted,lineHeight:1.5}}>{mod.what}</p>
                                </div>
                                <div>
                                  <div style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",marginBottom:6}}>WHY IT EXISTS</div>
                                  <p style={{fontSize:12,color:COLORS.textMuted,lineHeight:1.5}}>{mod.why}</p>
                                </div>
                              </div>
                            </div>
                          )}
                        </div>
                      );
                    })}
                    <button className="btn btn-ghost" style={{justifyContent:"center",marginTop:4}} onClick={()=>setTab("custom")}>
                      + Create Custom Module
                    </button>
                  </div>
                </div>

                {/* Pipeline */}
                <div>
                  <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",textTransform:"uppercase",marginBottom:12}}>
                    Pipeline ({selectedModules.length} modules)
                  </div>
                  {orderedSelected.length === 0 && (
                    <div className="card" style={{padding:32,textAlign:"center"}}>
                      <div style={{fontSize:32,marginBottom:8}}>🔧</div>
                      <div style={{color:COLORS.textMuted,fontSize:14}}>Add modules from the library</div>
                    </div>
                  )}
                  <div style={{display:"flex",flexDirection:"column",gap:8}}>
                    {orderedSelected.map((mod,i) => (
                      <div key={mod.id} className="card" style={{padding:"12px 16px",borderLeft:`3px solid ${mod.color}`}}>
                        <div style={{display:"flex",alignItems:"center",gap:10,marginBottom:8}}>
                          <span style={{fontFamily:"'JetBrains Mono'",fontSize:11,color:COLORS.textDim,width:16}}>{i+1}.</span>
                          <span style={{fontSize:16}}>{mod.icon}</span>
                          <span style={{fontWeight:700,fontSize:14,color:mod.color,flex:1}}>{mod.name}</span>
                          <StatusBadge status={mod.type}/>
                        </div>
                        <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:8,paddingLeft:26}}>
                          <div>
                            <label style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:4}}>LLM</label>
                            <select className="input-field" style={{fontSize:12,padding:"5px 8px"}} value={mod.config.llm||""} onChange={e=>updateModuleConfig(mod.id,"llm",e.target.value)} disabled={mod.type==="tool"}>
                              {mod.type!=="tool"&&<><option value="gemini">Gemini Flash</option><option value="groq">Groq LLaMA</option><option value="ollama">Ollama (Local)</option><option value="auto">🤖 Auto (Smart Routing)</option></>}
                              {mod.type==="tool"&&<option value="">N/A (Tool only)</option>}
                            </select>
                          </div>
                          <div>
                            <label style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:4}}>RETRIES</label>
                            <select className="input-field" style={{fontSize:12,padding:"5px 8px"}} value={mod.config.retries} onChange={e=>updateModuleConfig(mod.id,"retries",Number(e.target.value))}>
                              {[1,2,3,5].map(n=><option key={n} value={n}>{n}</option>)}
                            </select>
                          </div>
                        </div>
                        <div style={{paddingLeft:26,marginTop:8}}>
                          <label style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:4}}>COMPLETION CRITERIA</label>
                          <input className="input-field" style={{fontSize:12,padding:"5px 8px"}} placeholder={mod.defaultCriteria || "Output must be complete, coherent, and directly address the task."} value={mod.config.completion_criteria||""} onChange={e=>updateModuleConfig(mod.id,"completion_criteria",e.target.value)}/>
                        </div>
                        <div style={{paddingLeft:26,marginTop:8,display:"flex",alignItems:"center",gap:8}}>
                          <label style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",cursor:"pointer",display:"flex",alignItems:"center",gap:6}}>
                            <input type="checkbox" checked={mod.config.require_approval||false} onChange={e=>updateModuleConfig(mod.id,"require_approval",e.target.checked)} style={{accentColor:COLORS.amber}}/>
                            REQUIRE HUMAN APPROVAL
                          </label>
                        </div>
                      </div>
                    ))}
                  </div>
                  {orderedSelected.length > 0 && (
                    <button className="btn btn-primary" style={{width:"100%",marginTop:16,padding:"12px",fontSize:15,justifyContent:"center"}} onClick={startRun} disabled={running}>
                      {running?"⟳ Running...":"▶ Execute Workflow"}
                    </button>
                  )}
                  {runError && <div style={{marginTop:10,padding:"8px 12px",background:"#3d0f0a",border:`1px solid ${COLORS.red}44`,borderRadius:4,color:COLORS.red,fontSize:13}}>{runError}</div>}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ── EXECUTION TAB ── */}
        {tab === "execution" && (
          <div style={{maxWidth:1100,margin:"0 auto",padding:"24px"}}>
            <div style={{display:"grid",gridTemplateColumns:"280px 1fr",gap:20}}>
              {/* Module status sidebar */}
              <div>
                <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",textTransform:"uppercase",marginBottom:12}}>Module Status</div>
                <div style={{display:"flex",flexDirection:"column",gap:6}}>
                  {orderedSelected.map(mod => {
                    const status = moduleStatuses[mod.id];
                    const borderColor = status==="pass"?COLORS.green:status==="fail"?COLORS.red:status==="running"?COLORS.amber:COLORS.border;
                    return (
                      <div key={mod.id} className="card" style={{padding:"10px 14px",borderLeft:`3px solid ${borderColor}`}}>
                        <div style={{display:"flex",alignItems:"center",gap:8}}>
                          <span style={{fontSize:18}}>{mod.icon}</span>
                          <div style={{flex:1}}>
                            <div style={{fontSize:13,fontWeight:700,color:status==="pass"?COLORS.green:status==="fail"?COLORS.red:status==="running"?COLORS.amber:COLORS.textMuted}}>{mod.name}</div>
                            <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim}}>
                              {status==="pass"?"✓ PASS":status==="fail"?"✗ FAIL":status==="running"?<span style={{color:COLORS.amber}}>⟳ running<span className="cursor-blink">_</span></span>:"○ pending"}
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                <div style={{marginTop:16,display:"flex",flexDirection:"column",gap:8}}>
                  {!running && !runComplete && (
                    <button className="btn btn-primary" style={{justifyContent:"center"}} onClick={startRun} disabled={selectedModules.length===0||backendStatus!=="connected"}>
                      ▶ Start Run
                    </button>
                  )}
                  {running && (
                    <div className="card" style={{padding:10,borderColor:COLORS.amber+'44',background:COLORS.amber+'0d'}}>
                      <div style={{display:"flex",justifyContent:"space-between",alignItems:"center"}}>
                        <div style={{fontSize:12,fontFamily:"'JetBrains Mono'",color:COLORS.amber}}>⏳ Running...</div>
                        <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textMuted}}>
                          Tokens: {runningTokens.toLocaleString()}
                          {runningCost > 0 && <> · Cost: ${runningCost < 0.001 ? '<0.001' : runningCost.toFixed(4)}</>}
                        </div>
                      </div>
                    </div>
                  )}
                  {running && !pendingApproval && (
                    <button className="btn btn-danger" style={{justifyContent:"center"}} onClick={cancelRun}>
                      ⬛ Cancel Run
                    </button>
                  )}
                  {pendingApproval && (
                    <div className="card" style={{padding:14,borderColor:COLORS.amber,background:"#2d2200"}}>
                      <div style={{fontSize:13,fontFamily:"'JetBrains Mono'",color:COLORS.amber,marginBottom:8}}>⏸ APPROVAL REQUIRED — {pendingApproval.module_id}</div>
                      {pendingApproval.output_preview && <pre style={{fontSize:11,color:COLORS.textMuted,background:COLORS.bg,padding:"8px 12px",borderRadius:4,maxHeight:100,overflow:"auto",whiteSpace:"pre-wrap",margin:"0 0 10px 0"}}>{pendingApproval.output_preview}</pre>}
                      <div style={{marginBottom:10}}>
                        <label style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:4}}>FEEDBACK FOR RETRY <span style={{color:COLORS.textDim,fontWeight:400}}>(tell the model what to fix — this gets injected into the prompt)</span></label>
                        <textarea className="input-field" rows={2} placeholder="e.g. Add more security requirements, include OWASP top 10, cover authentication edge cases…" value={pendingApproval.feedback || ""} onChange={e => setPendingApproval(p => ({...p, feedback: e.target.value}))} style={{fontSize:12,resize:"vertical"}}/>
                      </div>
                      <div style={{display:"flex",gap:10}}>
                        <button className="btn btn-primary" style={{flex:1,justifyContent:"center"}} onClick={async()=>{
                          await fetch(`${API}/executions/${currentRunId}/approve`,{method:"POST"});
                          setPendingApproval(null);
                          addLog("pass","✓ Approved — continuing execution",pendingApproval.module_id);
                        }}>✓ Approve & Continue</button>
                        <button className="btn btn-danger" style={{flex:1,justifyContent:"center"}} onClick={async()=>{
                          const feedback = pendingApproval.feedback || "";
                          await fetch(`${API}/executions/${currentRunId}/reject`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({feedback})});
                          setPendingApproval(null);
                          addLog("warn",`↻ Rejected — retrying with feedback: ${feedback || "(no feedback)"}`,pendingApproval.module_id);
                        }}>↻ Reject & Retry with Feedback</button>
                      </div>
                    </div>
                  )}
                  {runComplete && runStats && (
                    <div className="card" style={{padding:14,borderColor:runStats.status==="failed"?COLORS.red:COLORS.green}}>
                      <div style={{fontSize:12,fontFamily:"'JetBrains Mono'",color:runStats.status==="failed"?COLORS.red:COLORS.green,marginBottom:8}}>
                        {runStats.status==="failed"?"✗ FAILED":"✓ COMPLETE"}
                      </div>
                      <div style={{fontSize:12,color:COLORS.textMuted}}>Modules: {runStats.moduleCount}</div>
                      <div style={{fontSize:12,color:COLORS.textMuted}}>Tokens: {runStats.tokens.toLocaleString()}</div>
                      {runStats.cost > 0 && <div style={{fontSize:12,color:COLORS.textMuted}}>Cost: ${runStats.cost < 0.001 ? '<0.001' : runStats.cost.toFixed(3)}</div>}
                      {runStats.securityScore != null && (
                        <div style={{marginTop:8}}>
                          <div style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.08em",marginBottom:4}}>SECURITY SCORE</div>
                          <div style={{display:"flex",alignItems:"center",gap:8}}>
                            <div style={{flex:1,height:6,background:COLORS.bg,borderRadius:3,overflow:"hidden"}}>
                              <div style={{width:`${runStats.securityScore}%`,height:"100%",borderRadius:3,background:runStats.securityScore>=80?COLORS.green:runStats.securityScore>=50?COLORS.amber:COLORS.red,transition:"width .5s ease"}}/>
                            </div>
                            <span style={{fontSize:13,fontWeight:800,fontFamily:"'JetBrains Mono'",color:runStats.securityScore>=80?COLORS.green:runStats.securityScore>=50?COLORS.amber:COLORS.red}}>{runStats.securityScore}/100</span>
                          </div>
                        </div>
                      )}
                      {runStats.accuracyScore != null && (
                        <div style={{marginTop:6}}>
                          <div style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.08em",marginBottom:4}}>ACCURACY</div>
                          <div style={{display:"flex",alignItems:"center",gap:8}}>
                            <div style={{flex:1,height:6,background:COLORS.bg,borderRadius:3,overflow:"hidden"}}>
                              <div style={{width:`${runStats.accuracyScore}%`,height:"100%",borderRadius:3,background:runStats.accuracyScore>=80?COLORS.green:runStats.accuracyScore>=50?COLORS.amber:COLORS.red,transition:"width .5s ease"}}/>
                            </div>
                            <span style={{fontSize:13,fontWeight:800,fontFamily:"'JetBrains Mono'",color:runStats.accuracyScore>=80?COLORS.green:runStats.accuracyScore>=50?COLORS.amber:COLORS.red}}>{runStats.accuracyScore}/100</span>
                          </div>
                        </div>
                      )}
                      {currentRunId && <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,marginTop:6}}>Run ID: #{currentRunId}</div>}
                    </div>
                  )}
                  {runError && <div style={{padding:"8px 12px",background:"#3d0f0a",border:`1px solid ${COLORS.red}44`,borderRadius:4,color:COLORS.red,fontSize:12}}>{runError}</div>}
                </div>
              </div>

              {/* Live log terminal */}
              <div>
                <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",marginBottom:12}}>
                  <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",textTransform:"uppercase"}}>Live Execution Logs</div>
                  {logs.length>0 && <button className="btn btn-ghost" style={{padding:"4px 10px",fontSize:11}} onClick={()=>setLogs([])}>Clear</button>}
                </div>
                <div className="card" style={{background:"#050709",padding:16,height:560,overflow:"auto"}} ref={logsRef}>
                  {logs.length===0 && (
                    <div style={{color:COLORS.textDim,fontFamily:"'JetBrains Mono'",fontSize:12}}>
                      {backendStatus==="offline"
                        ? <span style={{color:COLORS.red}}>⚠ Backend offline — start with: uvicorn main:app --reload</span>
                        : <>Waiting for execution...<span className="cursor-blink">_</span></>
                      }
                    </div>
                  )}
                  {logs.map((log,i) => <LogLine key={i} log={log}/>)}
                  {running && <div className="log-line" style={{color:COLORS.textDim}}><span></span><span className="cursor-blink">█</span></div>}
                </div>
              </div>
            </div>

            {/* ── Score Overview Card ── */}
            {runComplete && runStats && (runStats.securityScore != null || runStats.accuracyScore != null) && (
              <div style={{marginTop:20,marginBottom:20}}>
                <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",textTransform:"uppercase",marginBottom:12}}>Workflow Scores</div>
                <div style={{display:"flex",gap:16}}>
                  {runStats.securityScore != null && (
                    <div className="score-gauge">
                      <div style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.08em",textTransform:"uppercase"}}>Security</div>
                      <div style={{fontSize:36,fontWeight:900,fontFamily:"'JetBrains Mono'",color:runStats.securityScore>=80?COLORS.green:runStats.securityScore>=50?COLORS.amber:COLORS.red,lineHeight:1}}>{runStats.securityScore}</div>
                      <div style={{fontSize:11,color:COLORS.textDim,fontFamily:"'JetBrains Mono'"}}>/ 100</div>
                      <div style={{width:"100%",height:6,background:COLORS.bg,borderRadius:3,overflow:"hidden",marginTop:4}}>
                        <div style={{width:`${runStats.securityScore}%`,height:"100%",borderRadius:3,background:runStats.securityScore>=80?COLORS.green:runStats.securityScore>=50?COLORS.amber:COLORS.red,transition:"width .8s ease"}}/>
                      </div>
                      {runStats.semgrepResults && <div style={{fontSize:10,color:COLORS.textMuted,marginTop:4}}>{runStats.semgrepResults.total_findings || 0} SAST finding(s)</div>}
                    </div>
                  )}
                  {runStats.accuracyScore != null && (
                    <div className="score-gauge">
                      <div style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.08em",textTransform:"uppercase"}}>Accuracy</div>
                      <div style={{fontSize:36,fontWeight:900,fontFamily:"'JetBrains Mono'",color:runStats.accuracyScore>=80?COLORS.green:runStats.accuracyScore>=50?COLORS.amber:COLORS.red,lineHeight:1}}>{runStats.accuracyScore}</div>
                      <div style={{fontSize:11,color:COLORS.textDim,fontFamily:"'JetBrains Mono'"}}>/ 100</div>
                      <div style={{width:"100%",height:6,background:COLORS.bg,borderRadius:3,overflow:"hidden",marginTop:4}}>
                        <div style={{width:`${runStats.accuracyScore}%`,height:"100%",borderRadius:3,background:runStats.accuracyScore>=80?COLORS.green:runStats.accuracyScore>=50?COLORS.amber:COLORS.red,transition:"width .8s ease"}}/>
                      </div>
                      <div style={{fontSize:10,color:COLORS.textMuted,marginTop:4}}>Judge evaluation</div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* ── Module Output Viewer ── */}
            {runResults && Object.keys(runResults).length > 0 && (
              <div style={{marginTop:20}}>
                <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",marginBottom:12}}>
                  <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",textTransform:"uppercase"}}>Module Outputs</div>
                  <div style={{display:"flex",gap:8}}>
                      <button className="btn btn-ghost" style={{padding:"4px 12px",fontSize:11}} onClick={() => {
                        const files = parseMarkdownToFiles(runResults[viewingOutput]);
                        if (files) setShowIDE(files);
                      }}>💻 Open in IDE</button>
                    {runResults.report && (
                      <button className="btn btn-ghost" style={{padding:"4px 12px",fontSize:11}} onClick={() => {
                        const blob = new Blob([runResults.report], {type:"text/markdown"});
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement("a");
                        a.href = url; a.download = `security_report_run_${currentRunId}.md`; a.click();
                        URL.revokeObjectURL(url);
                      }}>📥 Download Report</button>
                    )}
                    <button className="btn btn-ghost" style={{padding:"4px 12px",fontSize:11}} onClick={() => {
                      const all = Object.entries(runResults).map(([k,v]) => `# ${k.toUpperCase()}\n\n${v}`).join("\n\n---\n\n");
                      const blob = new Blob([all], {type:"text/markdown"});
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement("a");
                      a.href = url; a.download = `full_ssdlc_output_run_${currentRunId}.md`; a.click();
                      URL.revokeObjectURL(url);
                    }}>📦 Download All</button>
                  </div>
                </div>
                <div className="card" style={{overflow:"hidden"}}>
                  <div style={{display:"flex",borderBottom:`1px solid ${COLORS.border}`,overflowX:"auto"}}>
                    {Object.keys(runResults).map(moduleId => {
                      const meta = allModulesMeta.find(m => m.id === moduleId);
                      const isActive = viewingOutput === moduleId;
                      return (
                        <button key={moduleId} onClick={() => setViewingOutput(moduleId)}
                          style={{padding:"10px 16px",fontSize:12,fontWeight:700,letterSpacing:"0.04em",textTransform:"uppercase",
                            cursor:"pointer",border:"none",borderBottom:`2px solid ${isActive ? (meta?.color || COLORS.amber) : "transparent"}`,
                            background:isActive ? COLORS.surfaceAlt : "transparent",
                            color:isActive ? (meta?.color || COLORS.amber) : COLORS.textMuted,
                            fontFamily:"'Barlow Condensed',sans-serif",whiteSpace:"nowrap",transition:"all .15s"
                          }}>
                          {meta?.icon || "🔧"} {meta?.name || moduleId}
                        </button>
                      );
                    })}
                    {runStats?.semgrepResults && (
                      <button onClick={() => setViewingOutput("_sast")}
                        style={{padding:"10px 16px",fontSize:12,fontWeight:700,letterSpacing:"0.04em",textTransform:"uppercase",
                          cursor:"pointer",border:"none",borderBottom:`2px solid ${viewingOutput==="_sast" ? "#e06c75" : "transparent"}`,
                          background:viewingOutput==="_sast" ? COLORS.surfaceAlt : "transparent",
                          color:viewingOutput==="_sast" ? "#e06c75" : COLORS.textMuted,
                          fontFamily:"'Barlow Condensed',sans-serif",whiteSpace:"nowrap",transition:"all .15s"
                        }}>
                        🛡 SAST Results
                      </button>
                    )}
                  </div>
                  {showIDE ? (
                    <div style={{padding: 16}}>
                      <IDEWrapper initialFiles={showIDE} onClose={() => setShowIDE(false)} />
                    </div>
                  ) : viewingOutput && runResults[viewingOutput] && viewingOutput !== "_sast" && (
                    <div style={{padding:16,maxHeight:500,overflow:"auto"}}>
                      <pre style={{fontFamily:"'JetBrains Mono',monospace",fontSize:12,lineHeight:1.7,color:COLORS.text,whiteSpace:"pre-wrap",wordWrap:"break-word",margin:0}}>
                        {runResults[viewingOutput]}
                      </pre>
                    </div>
                  )}
                  {viewingOutput === "_sast" && runStats?.semgrepResults && !showIDE && (
                    <div style={{padding:16,maxHeight:500,overflow:"auto"}}>
                      <div style={{display:"flex",alignItems:"center",gap:12,marginBottom:16}}>
                        <div style={{fontSize:32,fontWeight:900,fontFamily:"'JetBrains Mono'",color:runStats.securityScore>=80?COLORS.green:runStats.securityScore>=50?COLORS.amber:COLORS.red}}>{runStats.securityScore}/100</div>
                        <div>
                          <div style={{fontSize:13,fontWeight:700,color:COLORS.text}}>Security Score</div>
                          <div style={{fontSize:12,color:COLORS.textMuted}}>{runStats.semgrepResults.total_findings} finding(s) detected</div>
                        </div>
                      </div>
                      {runStats.semgrepResults.by_severity && Object.keys(runStats.semgrepResults.by_severity).length > 0 && (
                        <div style={{display:"flex",gap:10,marginBottom:16}}>
                          {Object.entries(runStats.semgrepResults.by_severity).map(([sev, count]) => (
                            <div key={sev} style={{padding:"6px 12px",borderRadius:4,fontSize:12,fontWeight:700,fontFamily:"'JetBrains Mono'",
                              background:sev==="ERROR"?COLORS.red+'22':sev==="WARNING"?COLORS.amber+'22':COLORS.textDim+'22',
                              color:sev==="ERROR"?COLORS.red:sev==="WARNING"?COLORS.amber:COLORS.textMuted,
                              border:`1px solid ${sev==="ERROR"?COLORS.red:sev==="WARNING"?COLORS.amber:COLORS.textDim}44`}}>
                              {sev}: {count}
                            </div>
                          ))}
                        </div>
                      )}
                      {runStats.semgrepResults.error && <div style={{padding:"8px 12px",background:"#3d0f0a",border:`1px solid ${COLORS.red}44`,borderRadius:4,color:COLORS.red,fontSize:12,marginBottom:12}}>{runStats.semgrepResults.error}</div>}
                      {runStats.semgrepResults.findings?.length > 0 && (
                        <div style={{display:"flex",flexDirection:"column",gap:6}}>
                          {runStats.semgrepResults.findings.map((f, i) => (
                            <div key={i} className="card" style={{padding:"10px 14px",borderLeft:`3px solid ${f.severity==="ERROR"?COLORS.red:f.severity==="WARNING"?COLORS.amber:COLORS.textDim}`}}>
                              <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:4}}>
                                <div style={{fontSize:12,fontWeight:700,fontFamily:"'JetBrains Mono'",color:f.severity==="ERROR"?COLORS.red:f.severity==="WARNING"?COLORS.amber:COLORS.textMuted}}>{f.severity}</div>
                                {f.line > 0 && <div style={{fontSize:11,color:COLORS.textDim,fontFamily:"'JetBrains Mono'"}}>Line {f.line}</div>}
                              </div>
                              <div style={{fontSize:12,color:COLORS.text,marginBottom:2}}>{f.rule}</div>
                              <div style={{fontSize:11,color:COLORS.textMuted}}>{f.message}</div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── CUSTOM MODULES TAB ── */}
        {tab === "custom" && (
          <div style={{maxWidth:1000,margin:"0 auto",padding:"24px"}}>
            <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",marginBottom:20}}>
              <div>
                <div style={{fontSize:20,fontWeight:800,color:COLORS.text,marginBottom:4}}>Custom Module Builder</div>
                <div style={{fontSize:13,color:COLORS.textMuted}}>Create prompt-based modules with your own logic — insertable anywhere in the pipeline.</div>
              </div>
              <button className="btn btn-primary" onClick={()=>{resetCustomForm();setShowCustomForm(true);}}>+ New Module</button>
            </div>

            <div className="card" style={{padding:16,marginBottom:20,borderLeft:`3px solid ${COLORS.amber}`,display:"flex",gap:16}}>
              <span style={{fontSize:24}}>💡</span>
              <div style={{fontSize:13,color:COLORS.textMuted,lineHeight:1.6}}>
                Your module receives <code style={{background:COLORS.bg,padding:"1px 6px",borderRadius:3,color:COLORS.green,fontFamily:"'JetBrains Mono'"}}>{"{project_context}"}</code> (name, description, tech stack) and <code style={{background:COLORS.bg,padding:"1px 6px",borderRadius:3,color:COLORS.green,fontFamily:"'JetBrains Mono'"}}>{"{previous_outputs}"}</code> (everything all prior modules produced) injected into your prompt automatically.
                The Ollama judge validates the output. The module slug becomes its pipeline ID.
              </div>
            </div>

            {/* Form */}
            {showCustomForm && (
              <div className="card" style={{padding:24,marginBottom:20,borderColor:COLORS.amber}}>
                <div style={{fontSize:14,fontWeight:700,color:COLORS.amber,marginBottom:16}}>
                  {editingCustom?`✏ Edit: ${editingCustom.name}`:"✦ New Custom Module"}
                </div>
                <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:16,marginBottom:16}}>
                  <div>
                    <label style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:6}}>MODULE NAME *</label>
                    <input className="input-field" placeholder="e.g. GDPR Compliance Check" value={customForm.name} onChange={e=>setCustomForm(p=>({...p,name:e.target.value}))}/>
                  </div>
                  <div>
                    <label style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:6}}>DESCRIPTION</label>
                    <input className="input-field" placeholder="What does this module do?" value={customForm.description} onChange={e=>setCustomForm(p=>({...p,description:e.target.value}))}/>
                  </div>
                </div>
                <div style={{display:"grid",gridTemplateColumns:"70px 160px 1fr 1fr",gap:12,marginBottom:16}}>
                  <div>
                    <label style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:6}}>ICON</label>
                    <input className="input-field" placeholder="🔧" maxLength={2} value={customForm.icon} onChange={e=>setCustomForm(p=>({...p,icon:e.target.value}))} style={{textAlign:"center",fontSize:18}}/>
                  </div>
                  <div>
                    <label style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:6}}>COLOR</label>
                    <div style={{display:"flex",gap:6,alignItems:"center"}}>
                      <input type="color" value={customForm.color} onChange={e=>setCustomForm(p=>({...p,color:e.target.value}))} style={{width:36,height:34,border:"none",background:"none",cursor:"pointer",borderRadius:4}}/>
                      <input className="input-field" value={customForm.color} style={{fontSize:12,fontFamily:"'JetBrains Mono'"}} onChange={e=>setCustomForm(p=>({...p,color:e.target.value}))}/>
                    </div>
                  </div>
                  <div>
                    <label style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:6}}>LLM PROVIDER</label>
                    <select className="input-field" value={customForm.llm_provider} onChange={e=>setCustomForm(p=>({...p,llm_provider:e.target.value}))}>
                      <option value="gemini">Gemini Flash (best reasoning)</option>
                      <option value="groq">Groq LLaMA (fastest)</option>
                      <option value="ollama">Ollama (local / free)</option>
                    </select>
                  </div>
                  <div>
                    <label style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:6}}>CONTEXT MODE</label>
                    <select className="input-field" value={customForm.use_full_context?"full":"last"} onChange={e=>setCustomForm(p=>({...p,use_full_context:e.target.value==="full"}))}>
                      <option value="full">Full (all previous outputs)</option>
                      <option value="last">Last module only</option>
                    </select>
                  </div>
                </div>
                <div style={{marginBottom:16}}>
                  <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",marginBottom:6}}>
                    <label style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em"}}>PROMPT TEMPLATE *</label>
                    <div style={{display:"flex",gap:6}}>
                      {["{project_context}","{previous_outputs}"].map(ph=>(
                        <button key={ph} className="btn btn-ghost" style={{padding:"2px 8px",fontSize:11,fontFamily:"'JetBrains Mono'"}}
                          onClick={()=>setCustomForm(p=>({...p,prompt_template:p.prompt_template+ph}))}>+{ph}</button>
                      ))}
                    </div>
                  </div>
                  <textarea className="input-field mono" rows={9}
                    placeholder={`You are a security expert specializing in GDPR compliance.\n\nProject:\n{project_context}\n\nPrevious Analysis:\n{previous_outputs}\n\nEvaluate GDPR compliance and list:\n1. Data protection gaps\n2. Specific GDPR articles violated\n3. Remediation steps required`}
                    value={customForm.prompt_template}
                    onChange={e=>setCustomForm(p=>({...p,prompt_template:e.target.value}))}
                    style={{resize:"vertical",fontSize:13,lineHeight:1.5}}/>
                </div>
                <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:16,marginBottom:16}}>
                  <div>
                    <label style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:6}}>JUDGE CRITERIA (optional)</label>
                    <input className="input-field" placeholder="Must identify at least 3 GDPR articles and provide remediation steps" value={customForm.completion_criteria} onChange={e=>setCustomForm(p=>({...p,completion_criteria:e.target.value}))}/>
                  </div>
                  <div>
                    <label style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",display:"block",marginBottom:6}}>TAGS (comma-separated)</label>
                    <input className="input-field" placeholder="compliance, gdpr, legal" value={customForm.tags} onChange={e=>setCustomForm(p=>({...p,tags:e.target.value}))}/>
                  </div>
                </div>
                {customError && <div style={{padding:"8px 12px",background:"#3d0f0a",border:`1px solid ${COLORS.red}44`,borderRadius:4,color:COLORS.red,fontSize:13,marginBottom:12}}>✗ {customError}</div>}
                <div style={{display:"flex",gap:10}}>
                  <button className="btn btn-primary" onClick={saveCustomModule} disabled={customSaving||backendStatus!=="connected"}>
                    {customSaving?"Saving...":(editingCustom?"Update Module":"Save Module")}
                  </button>
                  <button className="btn btn-ghost" onClick={()=>{setShowCustomForm(false);resetCustomForm();}}>Cancel</button>
                  {backendStatus!=="connected"&&<span style={{fontSize:12,color:COLORS.red,alignSelf:"center"}}>Backend offline</span>}
                </div>
              </div>
            )}

            {customModules.length===0 && !showCustomForm && (
              <div className="card" style={{padding:48,textAlign:"center"}}>
                <div style={{fontSize:48,marginBottom:12}}>🧩</div>
                <div style={{fontSize:16,fontWeight:700,color:COLORS.text,marginBottom:8}}>No custom modules yet</div>
                <div style={{fontSize:14,color:COLORS.textMuted,marginBottom:20}}>Build GDPR checks, license audits, internal policy gates, custom DAST prompts...</div>
                <button className="btn btn-primary" onClick={()=>{resetCustomForm();setShowCustomForm(true);}}>+ Create Your First Module</button>
              </div>
            )}

            <div style={{display:"flex",flexDirection:"column",gap:12}}>
              {customModules.map(mod => (
                <div key={mod.id} className="card" style={{padding:"16px 20px",borderLeft:`3px solid ${mod.color}`}}>
                  <div style={{display:"flex",alignItems:"flex-start",gap:14}}>
                    <span style={{fontSize:28,lineHeight:1}}>{mod.icon}</span>
                    <div style={{flex:1}}>
                      <div style={{display:"flex",alignItems:"center",gap:10,marginBottom:4}}>
                        <span style={{fontWeight:800,fontSize:16,color:mod.color}}>{mod.name}</span>
                        <span className="badge" style={{background:mod.color+"20",color:mod.color}}>CUSTOM</span>
                        <span className="badge" style={{background:"#21262d",color:COLORS.textMuted}}>{mod.llm_provider}</span>
                      </div>
                      {mod.description&&<div style={{fontSize:13,color:COLORS.textMuted,marginBottom:8}}>{mod.description}</div>}
                      <div style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,marginBottom:8}}>
                        slug: <span style={{color:COLORS.green}}>{mod.slug}</span>
                        {mod.tags&&<> · tags: <span style={{color:COLORS.purple}}>{mod.tags}</span></>}
                      </div>
                      <div style={{background:COLORS.bg,borderRadius:4,padding:"8px 12px"}}>
                        <div style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em",marginBottom:4}}>PROMPT PREVIEW</div>
                        <pre style={{fontSize:12,fontFamily:"'JetBrains Mono'",color:COLORS.textMuted,whiteSpace:"pre-wrap",maxHeight:80,overflow:"hidden",margin:0}}>
                          {mod.prompt_template.slice(0,300)}{mod.prompt_template.length>300?"...":""}
                        </pre>
                      </div>
                      {mod.completion_criteria&&<div style={{marginTop:8,fontSize:12,color:COLORS.textMuted}}><span style={{color:COLORS.textDim,fontFamily:"'JetBrains Mono'",fontSize:10}}>JUDGE: </span>{mod.completion_criteria}</div>}
                    </div>
                    <div style={{display:"flex",flexDirection:"column",gap:6,flexShrink:0}}>
                      <button className="btn btn-primary" style={{padding:"6px 12px",fontSize:12}} onClick={()=>addCustomToWorkflow(mod)}>+ Add to Pipeline</button>
                      <button className="btn btn-ghost" style={{padding:"6px 12px",fontSize:12}} onClick={()=>{setEditingCustom(mod);setCustomForm({name:mod.name,description:mod.description||"",icon:mod.icon,color:mod.color,prompt_template:mod.prompt_template,llm_provider:mod.llm_provider,completion_criteria:mod.completion_criteria||"",use_full_context:mod.use_full_context,tags:mod.tags||""});setShowCustomForm(true);}}>Edit</button>
                      <button className="btn btn-danger" style={{padding:"6px 12px",fontSize:12}} onClick={()=>deleteCustomModule(mod)}>Delete</button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ── RUN HISTORY TAB ── */}
        {tab === "runs" && (
          <div style={{maxWidth:900,margin:"0 auto",padding:"24px"}}>
            <div style={{fontSize:20,fontWeight:800,color:COLORS.text,marginBottom:20}}>Run History</div>
            {backendStatus!=="connected" ? (
              <div className="card" style={{padding:32,textAlign:"center",color:COLORS.textMuted}}>Backend offline — start the server to view run history</div>
            ) : (
              <RunHistory API={API}/>
            )}
          </div>
        )}

        {/* Footer */}
        <div style={{borderTop:`1px solid ${COLORS.border}`,padding:"12px 24px",marginTop:40,display:"flex",alignItems:"center",justifyContent:"space-between"}}>
          <span className="mono" style={{fontSize:11,color:COLORS.textDim}}>Agentic SSDLC Workflow Builder · v0.1 · Connected to {API}</span>
          <BackendStatus status={backendStatus}/>
        </div>
      </div>
    </>
  );
}

// ─── RUN HISTORY COMPONENT ────────────────────────────────────────────────────
function RunHistory({ API }) {
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [expandedRun, setExpandedRun] = useState(null);

  useEffect(() => {
    // Load recent runs across all workflows
    fetch(`${API}/workflows/`)
      .then(r=>r.json())
      .then(async workflows => {
        const allRuns = [];
        for (const wf of (workflows||[]).slice(0,5)) {
          const r = await fetch(`${API}/executions/workflow/${wf.id}`).then(r=>r.json()).catch(()=>[]);
          (r||[]).forEach(run => allRuns.push({...run, workflowName: wf.name}));
        }
        allRuns.sort((a,b) => new Date(b.created_at) - new Date(a.created_at));
        setRuns(allRuns.slice(0,20));
      })
      .catch(()=>setRuns([]))
      .finally(()=>setLoading(false));
  }, []);

  if (loading) return <div style={{color:COLORS.textMuted,fontFamily:"'JetBrains Mono'",fontSize:13}}>Loading runs...</div>;
  if (runs.length===0) return <div className="card" style={{padding:32,textAlign:"center",color:COLORS.textMuted}}>No runs yet — execute a workflow to see history here.</div>;

  return (
    <div style={{display:"flex",flexDirection:"column",gap:10}}>
      {runs.map(run => {
        const statusColor = run.status==="complete"?COLORS.green:run.status==="failed"?COLORS.red:COLORS.amber;
        const isExpanded = expandedRun===run.id;
        return (
          <div key={run.id} className="card" style={{overflow:"hidden",borderLeft:`3px solid ${statusColor}`}}>
            <div style={{padding:"12px 16px",display:"flex",alignItems:"center",gap:12,cursor:"pointer"}} onClick={()=>setExpandedRun(isExpanded?null:run.id)}>
              <div style={{flex:1}}>
                <div style={{display:"flex",alignItems:"center",gap:10,marginBottom:4}}>
                  <span style={{fontWeight:700,fontSize:14,color:COLORS.text}}>{run.workflowName}</span>
                  <StatusBadge status={run.status}/>
                  <span style={{fontSize:11,fontFamily:"'JetBrains Mono'",color:COLORS.textDim}}>#{run.id}</span>
                </div>
                <div style={{fontSize:12,color:COLORS.textMuted,fontFamily:"'JetBrains Mono'"}}>
                  {new Date(run.created_at).toLocaleString()} ·
                  Tokens: {((run.total_input_tokens||0)+(run.total_output_tokens||0)).toLocaleString()}
                  {run.estimated_cost_usd > 0 && <> · Cost: ${run.estimated_cost_usd < 0.001 ? '<0.001' : run.estimated_cost_usd.toFixed(3)}</>}
                </div>
              </div>
              <button className="btn btn-ghost" style={{padding:"4px 10px",fontSize:11,color:COLORS.red}} onClick={async(e)=>{
                e.stopPropagation();
                if(!confirm("Delete this run?")) return;
                try {
                  await fetch(`${API}/executions/${run.id}`,{method:"DELETE"});
                  setRuns(p=>p.filter(r=>r.id!==run.id));
                } catch(err) { console.error(err); }
              }}>🗑</button>
              <span style={{color:COLORS.textDim}}>{isExpanded?"▲":"▼"}</span>
            </div>
            {isExpanded && run.results && (
              <div style={{borderTop:`1px solid ${COLORS.border}`,padding:"12px 16px"}}>
                <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",marginBottom:8}}>
                  <div style={{fontSize:10,fontFamily:"'JetBrains Mono'",color:COLORS.textDim,letterSpacing:"0.1em"}}>MODULE OUTPUTS</div>
                  <button className="btn btn-ghost" style={{padding:"4px 12px",fontSize:11}} onClick={(e) => {
                    e.stopPropagation();
                    const all = Object.entries(run.results).map(([k,v]) => `# ${k.toUpperCase()}\n\n${typeof v==="string"?v:JSON.stringify(v,null,2)}`).join("\n\n---\n\n");
                    const blob = new Blob([all], {type:"text/markdown"});
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = url; a.download = `ssdlc_output_run_${run.id}.md`; a.click();
                    URL.revokeObjectURL(url);
                  }}>📦 Download All</button>
                </div>
                {Object.entries(run.results).map(([moduleId, output]) => (
                  <div key={moduleId} style={{marginBottom:12}}>
                    <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",marginBottom:4}}>
                      <div style={{fontSize:12,fontFamily:"'JetBrains Mono'",color:COLORS.amber}}>{moduleId}</div>
                      <button className="btn btn-ghost" style={{padding:"2px 8px",fontSize:10}} onClick={(e) => {
                        e.stopPropagation();
                        const content = typeof output==="string"?output:JSON.stringify(output,null,2);
                        const blob = new Blob([content], {type:"text/markdown"});
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement("a");
                        a.href = url; a.download = `${moduleId}_run_${run.id}.md`; a.click();
                        URL.revokeObjectURL(url);
                      }}>📥 Download</button>
                    </div>
                    <pre style={{fontSize:11,color:COLORS.textMuted,background:COLORS.bg,padding:"8px 12px",borderRadius:4,maxHeight:120,overflow:"auto",whiteSpace:"pre-wrap",margin:0}}>
                      {typeof output==="string"?output.slice(0,500):JSON.stringify(output,null,2).slice(0,500)}
                      {(typeof output==="string"?output:JSON.stringify(output)).length>500?"...":""}
                    </pre>
                  </div>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
