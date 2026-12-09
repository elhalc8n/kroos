export const API_BASE = "http://127.0.0.1:8765";

export interface HealthResponse {
  ok: boolean;
  version: string;
  assistant_name: string;
  user_name: string;
  os: string;
  ollama: {
    ok: boolean;
    reachable: boolean;
    model_available: boolean;
    models: string[];
    configured_model?: string;
  };
  whisper_model: string;
  tts_enabled: boolean;
  tts_ready: boolean;
  recorder_backend: string | null;
  player_backend: string | null;
  recording: boolean;
  system: {
    local_time: string;
    cpu_cores: number;
    cpu_percent: number;
    memory_total_gb: number;
    memory_available_gb: number;
    memory_used_percent: number;
  };
}

export interface ProjectSummary {
  name: string;
  path: string;
  is_git: boolean;
  branch?: string;
  dirty_files_count?: number;
  last_commit?: string;
}

export interface ToolEvent {
  name: string;
  arguments: Record<string, unknown>;
  result: Record<string, unknown>;
}

export interface ChatResponse {
  ok: boolean;
  reply?: string;
  transcript?: string;
  spoken?: boolean;
  tool_events?: ToolEvent[];
  error?: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  return (await res.json()) as T;
}

export const kroosApi = {
  health: () => request<HealthResponse>("/api/health"),
  projects: () => request<{ ok: boolean; projects: ProjectSummary[] }>("/api/projects"),
  openApp: (appName: string) =>
    request<{ ok: boolean; launched?: string; error?: string }>("/api/apps/open", {
      method: "POST",
      body: JSON.stringify({ app_name: appName }),
    }),
  openTerminal: () =>
    request<{ ok: boolean; terminal?: string; error?: string }>("/api/terminal/open", {
      method: "POST",
    }),
  chat: (message: string, speak = true) =>
    request<ChatResponse>("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message, speak }),
    }),
  voiceStart: () => request<{ ok: boolean; recording?: boolean; error?: string }>("/api/voice/start", { method: "POST" }),
  voiceStop: () => request<ChatResponse>("/api/voice/stop", { method: "POST" }),
  reset: () => request<{ ok: boolean }>("/api/reset", { method: "POST" }),
  getSettings: () =>
    request<{ ok: boolean; settings: Record<string, unknown>; available_models: string[] }>("/api/settings"),
  saveSettings: (updates: Record<string, unknown>) =>
    request<{ ok: boolean }>("/api/settings", {
      method: "POST",
      body: JSON.stringify(updates),
    }),
};
