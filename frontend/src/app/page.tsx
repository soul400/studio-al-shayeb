'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
  apiFetch,
  WS_STUDIO_URL,
  type AnalystAlert,
  type ArenaSlot,
  type Competitor,
  type LiveEventItem,
  type ObsState,
  type OverlayState,
  type RankingBoardResponse,
  type TelemetryData,
} from '@/lib/api';
import { TopTelemetryBar } from '@/components/TopTelemetryBar';
import { BroadcastControlPanel } from '@/components/BroadcastControlPanel';
import { MultiLiveArenaPanel } from '@/components/MultiLiveArenaPanel';
import { RankingCenterTab } from '@/components/RankingCenterTab';
import { MatchAnalysisTab } from '@/components/MatchAnalysisTab';
import { AiAnalystTab } from '@/components/AiAnalystTab';
import { SettingsModal } from '@/components/SettingsModal';

const DEFAULT_OBS: ObsState = {
  connected: false,
  obs_version: '',
  ws_version: '',
  studio_mode: false,
  program_scene: '',
  preview_scene: '',
  virtual_cam_active: false,
  emergency_active: false,
  scenes: [],
  inputs: [],
  last_error: '',
  updated_at_utc: '',
};

export default function StudioMcrPage() {
  const [obs, setObs] = useState<ObsState>(DEFAULT_OBS);
  const [slots, setSlots] = useState<ArenaSlot[]>([]);
  const [overlays, setOverlays] = useState<OverlayState[]>([]);
  const [telemetry, setTelemetry] = useState<TelemetryData | null>(null);
  const [boardType, setBoardType] = useState<'MENA_HOURLY' | 'A1_LEAGUE'>('MENA_HOURLY');
  const [boardData, setBoardData] = useState<RankingBoardResponse | null>(null);
  const [competitors, setCompetitors] = useState<Competitor[]>([]);
  const [alerts, setAlerts] = useState<AnalystAlert[]>([]);
  const [liveEvents, setLiveEvents] = useState<LiveEventItem[]>([]);
  const [providerStatus, setProviderStatus] = useState<{ active_provider: string; details: { connected: boolean; is_simulated: boolean } }>({
    active_provider: 'simulation',
    details: { connected: false, is_simulated: true },
  });
  const [activeTab, setActiveTab] = useState<'ranking' | 'match' | 'analyst'>('ranking');
  const [settingsOpen, setSettingsOpen] = useState(false);

  const refreshAll = useCallback(async () => {
    try {
      const [obsRes, slotRes, ovRes, telRes, compRes, alertRes, evRes, provRes] = await Promise.all([
        apiFetch<ObsState>('/api/obs/state'),
        apiFetch<ArenaSlot[]>('/api/arena/slots'),
        apiFetch<OverlayState[]>('/api/overlays'),
        apiFetch<TelemetryData>('/api/system/telemetry'),
        apiFetch<Competitor[]>('/api/competitors'),
        apiFetch<AnalystAlert[]>('/api/analyst/alerts'),
        apiFetch<LiveEventItem[]>('/api/live-events/recent'),
        apiFetch<{ active_provider: string; details: { connected: boolean; is_simulated: boolean } }>('/api/live-events/status'),
      ]);
      setObs(obsRes);
      setSlots(slotRes);
      setOverlays(ovRes);
      setTelemetry(telRes);
      setCompetitors(compRes);
      setAlerts(alertRes);
      setLiveEvents(evRes);
      setProviderStatus(provRes);
    } catch {}
  }, []);

  const refreshBoard = useCallback(async () => {
    try {
      const data = await apiFetch<RankingBoardResponse>(`/api/rankings/latest?board_type=${boardType}`);
      setBoardData(data);
    } catch {}
  }, [boardType]);

  useEffect(() => {
    refreshAll();
    const tId = setInterval(() => {
      apiFetch<TelemetryData>('/api/system/telemetry').then(setTelemetry).catch(() => {});
    }, 5000);
    return () => clearInterval(tId);
  }, [refreshAll]);

  useEffect(() => {
    refreshBoard();
  }, [refreshBoard]);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let alive = true;
    function connectWs() {
      ws = new WebSocket(WS_STUDIO_URL);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === 'obs_state') setObs(msg.payload);
          else if (msg.type === 'arena_updated') setSlots(msg.payload);
          else if (msg.type === 'overlays_updated') setOverlays(msg.payload);
          else if (msg.type === 'ranking_updated') refreshBoard();
          else if (msg.type === 'live_event') setLiveEvents((prev) => [msg.payload, ...prev].slice(0, 50));
          else if (msg.type === 'live_provider_status') setProviderStatus(msg.payload);
          else if (msg.type === 'analyst_updated') setAlerts(msg.payload.alerts || []);
        } catch {}
      };
      ws.onclose = () => {
        if (alive) setTimeout(connectWs, 2000);
      };
    }
    connectWs();
    return () => {
      alive = false;
      ws?.close();
    };
  }, [refreshBoard]);

  async function triggerEmergency() {
    const res = await apiFetch<ObsState>('/api/obs/emergency', { method: 'POST' });
    setObs(res);
    refreshAll();
  }

  return (
    <div className="mcr-shell">
      <TopTelemetryBar
        obs={obs}
        telemetry={telemetry}
        freshnessLabel={boardData?.freshness.freshness_label_ar || 'لا توجد بيانات'}
        freshnessStale={Boolean(boardData?.freshness.is_stale)}
        providerLabel={
          providerStatus.details.connected
            ? providerStatus.details.is_simulated
              ? 'محاكاة [SIMULATED]'
              : providerStatus.active_provider
            : 'متوقف'
        }
        providerSimulated={providerStatus.details.is_simulated}
        onEmergency={triggerEmergency}
        onOpenSettings={() => setSettingsOpen(true)}
      />
      <SettingsModal open={settingsOpen} onClose={() => setSettingsOpen(false)} />

      <main className="mcr-workspace">
        {/* Right Column (RTL Primary): Broadcast Control & Graphics */}
        <div className="mcr-col-right">
          <BroadcastControlPanel
            obs={obs}
            overlays={overlays}
            onRefreshObs={() => apiFetch<ObsState>('/api/obs/state').then(setObs).catch(() => {})}
            onRefreshOverlays={() => apiFetch<OverlayState[]>('/api/overlays').then(setOverlays).catch(() => {})}
          />
          <div style={{ padding: '10px 12px', background: 'var(--bg-canvas)', display: 'flex', flexDirection: 'column', justifyContent: 'space-between', fontSize: '11px', color: 'var(--text-secondary)' }}>
            <div>
              <div style={{ fontWeight: 700, color: 'var(--gold-primary)', marginBottom: '4px' }}>
                توجيه الصوت إلى TikTok LIVE Studio (مسار مجاني)
              </div>
              <div>
                OBS Virtual Camera ينقل الفيديو فقط. لإرسال الصوت دون صدى: ثبّت VB-Audio Virtual Cable، واضبط OBS Monitoring على CABLE Input، واكتم صوت سطح المكتب داخل TikTok LIVE Studio.
              </div>
            </div>
            <div className="mono-ltr" style={{ color: 'var(--text-muted)' }}>
              LOCAL MCR ENGINE: 127.0.0.1:8765 | SQLITE WAL ACTIVE
            </div>
          </div>
        </div>

        {/* Left Column: Multi-LIVE Arena + Intelligence Dock */}
        <div className="mcr-col-left">
          <MultiLiveArenaPanel
            slots={slots}
            competitors={competitors}
            onRefresh={() => apiFetch<ArenaSlot[]>('/api/arena/slots').then(setSlots).catch(() => {})}
          />

          <section style={{ display: 'flex', flexDirection: 'column', borderTop: '1px solid var(--border-hairline)', overflow: 'hidden' }}>
            <div className="panel-header" style={{ padding: '4px 12px' }}>
              <div style={{ display: 'flex', gap: '6px' }}>
                <button type="button" className={`btn-mcr ${activeTab === 'ranking' ? 'btn-gold' : ''}`} onClick={() => setActiveTab('ranking')}>
                  مركز التصنيف (MENA / A1)
                </button>
                <button type="button" className={`btn-mcr ${activeTab === 'match' ? 'btn-gold' : ''}`} onClick={() => setActiveTab('match')}>
                  تحليل المواجهات والأحداث
                </button>
                <button type="button" className={`btn-mcr ${activeTab === 'analyst' ? 'btn-gold' : ''}`} onClick={() => setActiveTab('analyst')}>
                  المحلل الذكي ({alerts.length})
                </button>
              </div>
            </div>

            <div style={{ flex: 1, overflow: 'hidden' }}>
              {activeTab === 'ranking' && (
                <RankingCenterTab
                  boardType={boardType}
                  onBoardChange={setBoardType}
                  boardData={boardData}
                  competitors={competitors}
                  onRefresh={() => {
                    refreshBoard();
                    apiFetch<Competitor[]>('/api/competitors').then(setCompetitors).catch(() => {});
                  }}
                />
              )}
              {activeTab === 'match' && (
                <MatchAnalysisTab
                  competitors={competitors}
                  liveEvents={liveEvents}
                  providerName={providerStatus.active_provider}
                  providerConnected={providerStatus.details.connected}
                  onSwitchProvider={async (p, room) => {
                    const st = await apiFetch<typeof providerStatus>('/api/live-events/provider', {
                      method: 'POST',
                      body: JSON.stringify({ provider: p, room_handle: room }),
                    });
                    setProviderStatus(st);
                  }}
                  onStopProvider={async () => {
                    const st = await apiFetch<typeof providerStatus>('/api/live-events/stop', { method: 'POST' });
                    setProviderStatus(st);
                  }}
                />
              )}
              {activeTab === 'analyst' && (
                <AiAnalystTab
                  alerts={alerts}
                  onRefresh={() => apiFetch<AnalystAlert[]>('/api/analyst/alerts').then(setAlerts).catch(() => {})}
                />
              )}
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
