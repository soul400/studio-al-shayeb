function resolveApiBase(): string {
  if (typeof window !== 'undefined') {
    const params = new URLSearchParams(window.location.search);
    const port = params.get('apiPort');
    if (port) return `http://127.0.0.1:${port}`;
  }
  return process.env.NEXT_PUBLIC_API_BASE || 'http://127.0.0.1:8765';
}

export const API_BASE = resolveApiBase();
export const WS_STUDIO_URL = API_BASE.replace(/^http/, 'ws') + '/ws/studio';

export interface ObsState {
  connected: boolean;
  obs_version: string;
  ws_version: string;
  studio_mode: boolean;
  program_scene: string;
  preview_scene: string;
  virtual_cam_active: boolean;
  emergency_active: boolean;
  scenes: string[];
  inputs: Array<{ inputName: string; inputKind: string }>;
  last_error: string;
  updated_at_utc: string;
}

export interface ArenaSlot {
  slot_index: number;
  handle: string;
  display_name_ar: string;
  source_mode: 'browser_source' | 'window_capture' | 'fallback_slate' | 'simulated';
  obs_input_name: string;
  stream_url: string;
  is_authorized: number;
  is_active: number;
  muted: number;
  volume_db: number;
  status: 'CONNECTED' | 'BUFFERING' | 'FALLBACK' | 'BLOCKED' | 'SIMULATED' | 'OFFLINE';
  last_error: string;
  updated_at_utc: string;
}

export interface Competitor {
  id: number;
  handle: string;
  display_name_ar: string;
  league_tier: string;
  region: string;
  is_authorized_source: number;
  notes: string;
}

export interface RankingEntry {
  id: number;
  competitor_id: number;
  handle: string;
  display_name_ar: string;
  league_tier: string;
  rank: number;
  score: number;
  prev_rank: number | null;
  rank_delta: number | null;
  score_delta: number | null;
  entry_note: string;
}

export interface RankingBoardResponse {
  board_type: 'MENA_HOURLY' | 'A1_LEAGUE';
  snapshot: {
    id: number;
    board_type: string;
    slot_hour_utc: string;
    observed_at_utc: string;
    entered_at_utc: string;
    source_type: string;
    verification_status: string;
    revision: number;
    entered_by: string;
  } | null;
  entries: RankingEntry[];
  freshness: {
    freshness_status: 'MANUAL' | 'API_VERIFIED' | 'STALE' | 'OFFLINE';
    freshness_label_ar: string;
    age_minutes: number | null;
    is_stale: boolean;
  };
}

export interface OverlayState {
  overlay_key: string;
  visible: boolean;
  payload: Record<string, unknown>;
  updated_at_utc: string;
}

export interface TelemetryData {
  ram_total_gb: number;
  ram_used_gb: number;
  ram_pct: number;
  gpu: {
    name: string;
    util_pct: number | null;
    vram_used_mib: number | null;
    vram_total_mib: number | null;
  };
  resource_pressure: 'NORMAL' | 'ELEVATED' | 'CRITICAL';
}

export interface LiveEventItem {
  event_type: string;
  room_handle: string;
  sender_name: string;
  summary_ar: string;
  value: number;
  provider: string;
  is_simulated: boolean;
  received_at_utc: string;
}

export interface AnalystAlert {
  id: number;
  severity: 'INFO' | 'HIGHLIGHT' | 'WARNING' | 'CRITICAL';
  event_type: string;
  headline_ar: string;
  body_ar: string;
  commentary_ar: string;
  source_origin: string;
  evidence_ref: string;
  created_at_utc: string;
  acknowledged: number;
}

export interface ToktikLiveCheckResult {
  input: string;
  handle: string | null;
  status: 'live' | 'offline' | 'not_found' | 'unknown' | 'invalid';
  roomId: string | null;
  displayName: string | null;
  creatorUid: string | null;
  liveStartedAt: string | null;
}

export interface ToktikLiveCheckResponse {
  results: ToktikLiveCheckResult[];
  summary: {
    requested: number;
    live: number;
    offline: number;
    notFound: number;
    unknown: number;
  };
  checkedAt: string;
}

export interface ToktikPlaybackResponse {
  status: 'live' | 'no_playback' | 'offline' | 'resolving' | string;
  creator_uid: string;
  handle: string;
  room_id?: string | null;
  title?: string | null;
  nickname?: string | null;
  hls_url?: string | null;
  flv_url?: string | null;
  expires_at?: string | null;
  message?: string | null;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch {}
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}
