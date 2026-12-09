import { useCallback, useEffect, useState } from "react";
import {
  FolderGit2,
  Mic,
  MicOff,
  Minimize2,
  Pin,
  PinOff,
  Send,
  Settings,
  SquareTerminal,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import { kroosApi, type HealthResponse, type ProjectSummary } from "./api";

type OrbState = "idle" | "listening" | "thinking" | "speaking" | "offline";
type ActivePanel = "none" | "text" | "projects" | "settings";

const QUICK_APPS = [
  { label: "Chrome", query: "chrome" },
  { label: "VS Code", query: "vscode" },
  { label: "Terminal", query: "terminal" },
  { label: "Files", query: "files" },
  { label: "Postman", query: "postman" },
];

async function withTauriWindow(action: (win: import("@tauri-apps/api/window").Window) => Promise<void>) {
  try {
    const { getCurrentWindow } = await import("@tauri-apps/api/window");
    await action(getCurrentWindow());
  } catch {
    // Running inside standard browser preview; ignore window API calls
  }
}

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [orbState, setOrbState] = useState<OrbState>("offline");
  const [activePanel, setActivePanel] = useState<ActivePanel>("none");
  const [pinned, setPinned] = useState(false);

  const [caption, setCaption] = useState("Menghubungkan ke mesin lokal Kroos...");
  const [transcript, setTranscript] = useState("");
  const [chatInput, setChatInput] = useState("");
  const [chatLog, setChatLog] = useState<Array<{ role: "user" | "kroos"; text: string }>>([]);

  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [selectedModel, setSelectedModel] = useState("qwen2.5:3b");
  const [availableModels, setAvailableModels] = useState<string[]>([]);

  const refreshHealth = useCallback(async () => {
    try {
      const data = await kroosApi.health();
      setHealth(data);
      setTtsEnabled(data.tts_enabled);
      setSelectedModel(data.ollama.configured_model || "qwen2.5:3b");
      setAvailableModels(data.ollama.models || []);
      setOrbState((prev) => (prev === "offline" ? "idle" : prev));
      setCaption((prev) =>
        prev.startsWith("Menghubungkan")
          ? `Siap • Klik orb falc8n untuk bicara (${data.ollama.configured_model || "Ollama"})`
          : prev,
      );
    } catch {
      setHealth(null);
      setOrbState("offline");
      setCaption("Engine belum aktif — jalankan `kroos serve`");
    }
  }, []);

  useEffect(() => {
    refreshHealth();
    const timer = setInterval(refreshHealth, 10000);
    return () => clearInterval(timer);
  }, [refreshHealth]);

  const handleToggleVoice = async () => {
    if (orbState === "offline" || orbState === "thinking") return;

    if (orbState !== "listening") {
      setActivePanel("none");
      setTranscript("");
      setCaption("Merekam suara... klik orb lagi untuk mengirim");
      const res = await kroosApi.voiceStart();
      if (res.ok) {
        setOrbState("listening");
      } else {
        setCaption(res.error || "Gagal membuka mikrofon.");
      }
      return;
    }

    setOrbState("thinking");
    setCaption("Mentranskripsi & berpikir...");
    try {
      const res = await kroosApi.voiceStop();
      if (res.transcript) {
        setTranscript(res.transcript);
      }
      if (res.ok && res.reply) {
        setChatLog((prev) => [
          ...prev.slice(-8),
          { role: "user", text: res.transcript || "(suara)" },
          { role: "kroos", text: res.reply || "" },
        ]);
        setCaption(res.reply);
        setOrbState(res.spoken ? "speaking" : "idle");
        if (res.spoken) {
          setTimeout(() => setOrbState("idle"), 4000);
        }
      } else {
        setCaption(res.error || "Tidak ada respon dari Kroos.");
        setOrbState("idle");
      }
    } catch {
      setCaption("Gagal memproses suara.");
      setOrbState("idle");
    }
  };

  const handleSendText = async () => {
    const msg = chatInput.trim();
    if (!msg || orbState === "thinking") return;
    setChatInput("");
    setChatLog((prev) => [...prev.slice(-8), { role: "user", text: msg }]);
    setOrbState("thinking");
    setCaption("Kroos sedang memproses...");
    try {
      const res = await kroosApi.chat(msg, ttsEnabled);
      const reply = res.reply || res.error || "Tidak ada respon.";
      setChatLog((prev) => [...prev.slice(-8), { role: "kroos", text: reply }]);
      setCaption(reply);
      setOrbState(ttsEnabled && res.ok ? "speaking" : "idle");
      if (ttsEnabled && res.ok) {
        setTimeout(() => setOrbState("idle"), 3500);
      }
    } catch {
      setCaption("Koneksi ke server lokal gagal.");
      setOrbState("idle");
    }
  };

  const handleOpenProjects = async () => {
    if (activePanel === "projects") {
      setActivePanel("none");
      return;
    }
    setActivePanel("projects");
    try {
      const res = await kroosApi.projects();
      if (res.ok) setProjects(res.projects);
    } catch {
      setCaption("Gagal membaca folder Projects.");
    }
  };

  const handleOpenApp = async (appName: string) => {
    setCaption(`Membuka ${appName}...`);
    const res = await kroosApi.openApp(appName);
    setCaption(res.ok ? `Berhasil membuka ${res.launched || appName}.` : res.error || "Gagal membuka aplikasi.");
  };

  const handleOpenTerminal = async () => {
    setCaption("Membuka terminal native Kroos...");
    const res = await kroosApi.openTerminal();
    setCaption(res.ok ? `Terminal (${res.terminal}) dibuka.` : res.error || "Gagal membuka terminal.");
  };

  const handleSaveSettings = async (nextTts: boolean, nextModel: string) => {
    setTtsEnabled(nextTts);
    setSelectedModel(nextModel);
    await kroosApi.saveSettings({ TTS_ENABLED: nextTts, OLLAMA_MODEL: nextModel });
    await refreshHealth();
    setCaption("Pengaturan disimpan.");
  };

  const togglePin = async () => {
    const next = !pinned;
    setPinned(next);
    await withTauriWindow((w) => w.setAlwaysOnTop(next));
  };

  return (
    <div className="hud-shell">
      {/* Top draggable glass pill */}
      <header
        className="hud-topbar"
        onMouseDown={() => withTauriWindow((w) => w.startDragging())}
      >
        <div className="brand-pill">
          <span className={`status-dot status-${orbState}`} />
          <span className="brand-title">falc8n // KROOS</span>
          {health && <span className="brand-os">{health.os}</span>}
        </div>
        <div className="window-controls" onMouseDown={(e) => e.stopPropagation()}>
          <button className="icon-btn" title="Pin Always on Top" onClick={togglePin}>
            {pinned ? <PinOff size={14} /> : <Pin size={14} />}
          </button>
          <button
            className="icon-btn"
            title="Minimize"
            onClick={() => withTauriWindow((w) => w.minimize())}
          >
            <Minimize2 size={14} />
          </button>
          <button
            className="icon-btn icon-close"
            title="Tutup"
            onClick={() => withTauriWindow((w) => w.close())}
          >
            <X size={14} />
          </button>
        </div>
      </header>

      {/* Main Radial Orbital Stage */}
      <main className="radial-stage">
        <div className="orbit-ring" />
        <div className="orbit-ring orbit-ring-inner" />

        {/* TOP: Voice Mode */}
        <button
          className={`orbit-node node-top ${orbState === "listening" ? "node-active" : ""}`}
          onClick={handleToggleVoice}
          title="Voice Mode (Push-to-Talk)"
        >
          {orbState === "listening" ? <MicOff size={20} /> : <Mic size={20} />}
          <span>{orbState === "listening" ? "Stop" : "Voice"}</span>
        </button>

        {/* LEFT: Text / Terminal */}
        <button
          className={`orbit-node node-left ${activePanel === "text" ? "node-active" : ""}`}
          onClick={() => setActivePanel(activePanel === "text" ? "none" : "text")}
          title="Text Chat & Terminal"
        >
          <SquareTerminal size={20} />
          <span>Text / CLI</span>
        </button>

        {/* RIGHT: Projects & Apps */}
        <button
          className={`orbit-node node-right ${activePanel === "projects" ? "node-active" : ""}`}
          onClick={handleOpenProjects}
          title="Projects & Quick Apps"
        >
          <FolderGit2 size={20} />
          <span>Projects</span>
        </button>

        {/* BOTTOM: Settings & Doctor */}
        <button
          className={`orbit-node node-bottom ${activePanel === "settings" ? "node-active" : ""}`}
          onClick={() => setActivePanel(activePanel === "settings" ? "none" : "settings")}
          title="Settings & System Doctor"
        >
          <Settings size={20} />
          <span>Settings</span>
        </button>

        {/* CENTER CORE ORB: falc8n Logo */}
        <button
          className={`core-orb state-${orbState}`}
          onClick={handleToggleVoice}
          title="Klik untuk mulai / berhenti bicara dengan Kroos"
        >
          <span className="core-halo" />
          <span className="core-spinner" />
          <img src="/logo.png" alt="falc8n" className="core-logo" />
          <span className="core-label">
            {orbState === "listening"
              ? "MENDENGAR"
              : orbState === "thinking"
                ? "PROSES"
                : orbState === "speaking"
                  ? "BICARA"
                  : orbState === "offline"
                    ? "OFFLINE"
                    : "MULAI"}
          </span>
        </button>
      </main>

      {/* Glass Drawer Overlays (Text / Projects / Settings) */}
      {activePanel === "text" && (
        <section className="glass-drawer">
          <div className="drawer-header">
            <span>Quick Chat &amp; Terminal</span>
            <button className="mini-btn" onClick={handleOpenTerminal}>
              <SquareTerminal size={13} /> Buka Terminal
            </button>
          </div>
          <div className="chat-history">
            {chatLog.length === 0 ? (
              <p className="muted">Ketik perintah untuk Kroos, atau klik "Buka Terminal" untuk sesi CLI penuh.</p>
            ) : (
              chatLog.map((item, i) => (
                <div key={i} className={`chat-bubble bubble-${item.role}`}>
                  <strong>{item.role === "user" ? "Anda" : "Kroos"}:</strong> {item.text}
                </div>
              ))
            )}
          </div>
          <div className="chat-input-row">
            <input
              type="text"
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSendText()}
              placeholder="Contoh: buka chrome, cek proyek..."
            />
            <button className="send-btn" onClick={handleSendText}>
              <Send size={15} />
            </button>
          </div>
        </section>
      )}

      {activePanel === "projects" && (
        <section className="glass-drawer">
          <div className="drawer-header">
            <span>Quick Apps &amp; Projects</span>
            <button className="mini-btn" onClick={() => setActivePanel("none")}>
              Tutup
            </button>
          </div>
          <div className="quick-apps">
            {QUICK_APPS.map((app) => (
              <button key={app.query} className="app-chip" onClick={() => handleOpenApp(app.query)}>
                {app.label}
              </button>
            ))}
          </div>
          <div className="project-list">
            {projects.slice(0, 6).map((p) => (
              <div key={p.name} className="project-row">
                <div>
                  <div className="project-name">{p.name}</div>
                  <div className="project-sub">
                    {p.is_git ? `${p.branch} • ${p.last_commit || "-"}` : "Non-Git folder"}
                  </div>
                </div>
                {p.is_git && (
                  <span className={`git-badge ${(p.dirty_files_count || 0) > 0 ? "badge-warn" : "badge-ok"}`}>
                    {(p.dirty_files_count || 0) > 0 ? `${p.dirty_files_count} diubah` : "bersih"}
                  </span>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {activePanel === "settings" && (
        <section className="glass-drawer">
          <div className="drawer-header">
            <span>Settings &amp; System Doctor</span>
            <button className="mini-btn" onClick={refreshHealth}>
              Refresh
            </button>
          </div>
          <div className="doctor-grid">
            <div className="doctor-item">
              <span>Ollama</span>
              <strong className={health?.ollama.reachable ? "txt-ok" : "txt-err"}>
                {health?.ollama.reachable ? "ONLINE" : "OFFLINE"}
              </strong>
            </div>
            <div className="doctor-item">
              <span>Whisper STT</span>
              <strong className="txt-ok">{health?.whisper_model || "-"}</strong>
            </div>
            <div className="doctor-item">
              <span>Piper TTS</span>
              <strong className={health?.tts_ready ? "txt-ok" : "txt-warn"}>
                {health?.tts_ready ? "SIAP" : "MATI"}
              </strong>
            </div>
            <div className="doctor-item">
              <span>RAM Tersedia</span>
              <strong className="txt-ok">
                {health ? `${health.system.memory_available_gb} GB` : "-"}
              </strong>
            </div>
          </div>

          <div className="setting-row">
            <label>Model Ollama</label>
            <select
              value={selectedModel}
              onChange={(e) => handleSaveSettings(ttsEnabled, e.target.value)}
            >
              {(availableModels.length > 0 ? availableModels : [selectedModel]).map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>

          <div className="setting-row">
            <label>Balasan Suara (Piper TTS)</label>
            <button
              className={`mini-btn ${ttsEnabled ? "btn-active" : ""}`}
              onClick={() => handleSaveSettings(!ttsEnabled, selectedModel)}
            >
              {ttsEnabled ? <Volume2 size={14} /> : <VolumeX size={14} />}
              {ttsEnabled ? "Aktif" : "Nonaktif"}
            </button>
          </div>
        </section>
      )}

      {/* Live Speech / Status Caption Bar */}
      <footer className="hud-caption">
        {transcript && <div className="caption-user">“{transcript}”</div>}
        <div className="caption-kroos">{caption}</div>
      </footer>
    </div>
  );
}
