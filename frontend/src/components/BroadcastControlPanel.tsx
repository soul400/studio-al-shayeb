'use client';

import React, { useEffect, useState } from 'react';
import { ArrowLeftRight, Eye, Layers, Link2, Plug, Video } from 'lucide-react';
import { API_BASE, apiFetch, type ObsState, type OverlayState } from '@/lib/api';

interface Props {
  obs: ObsState;
  overlays: OverlayState[];
  onRefreshObs: () => void;
  onRefreshOverlays: () => void;
}

const OVERLAY_LABELS: Record<string, string> = {
  'lower-third': 'الشريط السفلي',
  leaderboard: 'جدول الترتيب',
  scoreboard: 'لوحة المواجهة',
  ticker: 'شريط الأخبار',
  countdown: 'العد التنازلي',
  'live-status': 'شارة البث',
  'match-intro': 'تقديم المواجهة',
  'competitor-intro': 'بطاقة المتسابق',
  'ranking-movement': 'حركة التصنيف',
};

export function BroadcastControlPanel({ obs, overlays, onRefreshObs, onRefreshOverlays }: Props) {
  const [wsUrl, setWsUrl] = useState('ws://127.0.0.1:4455');
  const [wsPass, setWsPass] = useState('');
  const [busy, setBusy] = useState(false);
  const [errMsg, setErrMsg] = useState('');
  const [syncMsg, setSyncMsg] = useState('');
  const [targetScene, setTargetScene] = useState('');
  const [selectedKey, setSelectedKey] = useState('lower-third');

  // Dynamic overlay editor fields
  const [ltTitle, setLtTitle] = useState('ستديو الشايب');
  const [ltSub, setLtSub] = useState('تغطية السيرفر العربي ودوري A1');
  const [tickerText, setTickerText] = useState('أهلاً بكم في ستديو الشايب — البث التحليلي المباشر');
  const [cdSeconds, setCdSeconds] = useState(300);
  const [cdLabel, setCdLabel] = useState('يبدأ البث قريباً');

  useEffect(() => {
    if (obs.scenes.length === 0) {
      setTargetScene('');
      return;
    }
    if (!targetScene || !obs.scenes.includes(targetScene)) {
      setTargetScene(obs.preview_scene || obs.program_scene || obs.scenes[0]);
    }
  }, [obs.scenes, obs.preview_scene, obs.program_scene, targetScene]);

  async function syncOverlaysToObs(overlayKeys?: string[]) {
    setBusy(true);
    setErrMsg('');
    setSyncMsg('');
    try {
      const res = await apiFetch<{ scene_name: string; results: Array<{ action: string }> }>('/api/obs/overlays/sync', {
        method: 'POST',
        body: JSON.stringify({
          scene_name: targetScene || undefined,
          overlay_keys: overlayKeys,
          base_url: API_BASE,
        }),
      });
      const created = res.results.filter((r) => r.action === 'created').length;
      const linked = res.results.filter((r) => r.action === 'linked').length;
      const updated = res.results.filter((r) => r.action === 'updated').length;
      setSyncMsg(`تمت مزامنة ${res.results.length} رابط في مشهد «${res.scene_name}» (جديد: ${created}، ربط: ${linked}، تحديث: ${updated})`);
      onRefreshObs();
    } catch (e) {
      setErrMsg(e instanceof Error ? e.message : 'تعذر إضافة الروابط إلى OBS');
    } finally {
      setBusy(false);
    }
  }

  async function runObs(fn: () => Promise<unknown>) {
    setBusy(true);
    setErrMsg('');
    try {
      await fn();
      onRefreshObs();
    } catch (e) {
      setErrMsg(e instanceof Error ? e.message : 'خطأ في OBS');
    } finally {
      setBusy(false);
    }
  }

  async function toggleOverlay(ov: OverlayState, forceVisible?: boolean, customPayload?: Record<string, unknown>) {
    const nextVisible = forceVisible !== undefined ? forceVisible : !ov.visible;
    let payload = customPayload || ov.payload;
    if (!customPayload) {
      if (ov.overlay_key === 'lower-third') {
        payload = { ...ov.payload, title_ar: ltTitle, subtitle_ar: ltSub };
      } else if (ov.overlay_key === 'ticker') {
        payload = { items: tickerText.split('|').map((s) => s.trim()).filter(Boolean) };
      } else if (ov.overlay_key === 'countdown') {
        payload = { label_ar: cdLabel, seconds: cdSeconds, running: nextVisible };
      }
    }
    await apiFetch(`/api/overlays/${ov.overlay_key}`, {
      method: 'PUT',
      body: JSON.stringify({ visible: nextVisible, payload }),
    });
    onRefreshOverlays();
  }

  const activeOv = overlays.find((o) => o.overlay_key === selectedKey);

  return (
    <section style={{ display: 'flex', flexDirection: 'column', borderBottom: '1px solid var(--border-hairline)', overflow: 'hidden' }}>
      <div className="panel-header">
        <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-primary)' }}>
          <Layers size={14} color="var(--gold-primary)" />
          مركز التحكم بالبث (OBS Studio Mode)
        </span>
        <div style={{ display: 'flex', gap: '6px' }}>
          <button
            type="button"
            className="btn-mcr"
            disabled={busy || !obs.connected}
            onClick={() => runObs(() => apiFetch('/api/obs/studio-mode', { method: 'POST', body: JSON.stringify({ enabled: !obs.studio_mode }) }))}
          >
            Studio Mode: {obs.studio_mode ? 'ON' : 'OFF'}
          </button>
          <button
            type="button"
            className={`btn-mcr ${obs.virtual_cam_active ? 'btn-gold' : ''}`}
            disabled={busy || !obs.connected}
            onClick={() => runObs(() => apiFetch('/api/obs/virtual-cam/toggle', { method: 'POST' }))}
          >
            <Video size={13} />
            {obs.virtual_cam_active ? 'Virtual Cam ON' : 'Virtual Cam'}
          </button>
        </div>
      </div>

      <div className="scroll-thin" style={{ padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
        {/* Preview / Program Tally Monitors */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr auto 1fr', gap: '8px', alignItems: 'stretch' }}>
          <div style={{ border: '2px solid var(--tally-preview)', background: 'var(--bg-canvas)', padding: '10px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', marginBottom: '6px' }}>
              <span style={{ color: '#47D18C', fontWeight: 700 }}>معاينة — PREVIEW</span>
              <Eye size={13} color="#47D18C" />
            </div>
            <div style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-primary)' }}>
              {obs.preview_scene || (obs.connected ? 'غير محدد' : 'OBS غير متصل (وضع محلي)')}
            </div>
          </div>

          <button
            type="button"
            className="btn-mcr btn-gold"
            disabled={busy || !obs.connected || !obs.studio_mode}
            onClick={() => runObs(() => apiFetch('/api/obs/transition', { method: 'POST' }))}
            style={{ flexDirection: 'column', padding: '8px 12px' }}
          >
            <ArrowLeftRight size={16} />
            <span>بث</span>
          </button>

          <div style={{ border: '2px solid var(--tally-program)', background: 'var(--bg-canvas)', padding: '10px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', marginBottom: '6px' }}>
              <span style={{ color: '#F97066', fontWeight: 700 }}>على الهواء — PROGRAM</span>
              <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--tally-program)' }} />
            </div>
            <div style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-primary)' }}>
              {obs.program_scene || (obs.connected ? 'غير محدد' : 'OBS غير متصل (وضع محلي)')}
            </div>
          </div>
        </div>

        {/* OBS Connection Bar */}
        <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
          <input className="input-mcr mono-ltr" style={{ flex: 1 }} value={wsUrl} onChange={(e) => setWsUrl(e.target.value)} placeholder="ws://127.0.0.1:4455" />
          <input className="input-mcr mono-ltr" type="password" style={{ width: '130px' }} value={wsPass} onChange={(e) => setWsPass(e.target.value)} placeholder="OBS Password" />
          {!obs.connected ? (
            <button type="button" className="btn-mcr btn-preview" disabled={busy} onClick={() => runObs(() => apiFetch('/api/obs/connect', { method: 'POST', body: JSON.stringify({ url: wsUrl, password: wsPass }) }))}>
              <Plug size={13} />
              اتصال بـ OBS
            </button>
          ) : (
            <button type="button" className="btn-mcr" disabled={busy} onClick={() => runObs(() => apiFetch('/api/obs/disconnect', { method: 'POST' }))}>
              قطع الاتصال
            </button>
          )}
        </div>

        {(errMsg || obs.last_error) && (
          <div style={{ fontSize: '11px', color: '#FDB022', background: 'rgba(247, 144, 9, 0.1)', padding: '5px 8px', border: '1px solid var(--status-stale)' }}>
            {errMsg || obs.last_error}
          </div>
        )}

        {syncMsg && (
          <div style={{ fontSize: '11px', color: '#47D18C', background: 'rgba(71, 209, 140, 0.1)', padding: '5px 8px', border: '1px solid var(--tally-preview)' }}>
            {syncMsg}
          </div>
        )}

        {/* Scene Deck */}
        {obs.scenes.length > 0 && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
            {obs.scenes.map((sc) => {
              const isProg = sc === obs.program_scene;
              const isPrev = sc === obs.preview_scene;
              return (
                <button
                  key={sc}
                  type="button"
                  className={`btn-mcr ${isProg ? 'btn-program' : isPrev ? 'btn-preview' : ''}`}
                  onClick={() => runObs(() => apiFetch(obs.studio_mode ? '/api/obs/preview' : '/api/obs/program', { method: 'POST', body: JSON.stringify({ scene_name: sc }) }))}
                >
                  {sc}
                </button>
              );
            })}
          </div>
        )}

        {/* 9 Broadcast Graphics Deck */}
        <div style={{ borderTop: '1px solid var(--border-hairline)', paddingTop: '8px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--gold-primary)' }}>
              الرسوميات التلفزيونية (9 قوالب 1920×1080)
            </span>
            <select className="select-mcr" value={selectedKey} onChange={(e) => setSelectedKey(e.target.value)}>
              {overlays.map((o) => (
                <option key={o.overlay_key} value={o.overlay_key}>{OVERLAY_LABELS[o.overlay_key] || o.overlay_key}</option>
              ))}
            </select>
          </div>

          {selectedKey === 'lower-third' && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
              <input className="input-mcr" value={ltTitle} onChange={(e) => setLtTitle(e.target.value)} placeholder="عنوان الشريط السفلي" />
              <input className="input-mcr" value={ltSub} onChange={(e) => setLtSub(e.target.value)} placeholder="الوصف الفرعي" />
            </div>
          )}

          {selectedKey === 'ticker' && (
            <input className="input-mcr" value={tickerText} onChange={(e) => setTickerText(e.target.value)} placeholder="عناوين الشريط مفصولة بـ |" />
          )}

          {selectedKey === 'countdown' && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 90px auto', gap: '6px' }}>
              <input className="input-mcr" value={cdLabel} onChange={(e) => setCdLabel(e.target.value)} placeholder="عنوان العد التنازلي" />
              <input type="number" className="input-mcr mono-ltr" value={cdSeconds} onChange={(e) => setCdSeconds(Number(e.target.value))} />
              {activeOv && (
                <button type="button" className="btn-mcr btn-gold" onClick={() => toggleOverlay(activeOv, true, { label_ar: cdLabel, seconds: cdSeconds, running: true })}>
                  تحديث وتشغيل
                </button>
              )}
            </div>
          )}

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '5px' }}>
            {overlays.map((ov) => (
              <button
                key={ov.overlay_key}
                type="button"
                className={`btn-mcr ${ov.visible ? 'btn-program' : ''}`}
                style={{ fontSize: '11px', padding: '5px 6px' }}
                onClick={() => toggleOverlay(ov)}
              >
                {OVERLAY_LABELS[ov.overlay_key] || ov.overlay_key}: {ov.visible ? 'ON' : 'OFF'}
              </button>
            ))}
          </div>

          {/* Direct OBS Browser Source Sync */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center', marginTop: '4px', paddingTop: '6px', borderTop: '1px dashed var(--border-hairline)' }}>
            <select
              className="select-mcr"
              style={{ flex: '1 1 130px' }}
              disabled={!obs.connected || obs.scenes.length === 0}
              value={targetScene}
              onChange={(e) => setTargetScene(e.target.value)}
            >
              {obs.scenes.length === 0 ? (
                <option value="">اتصل بـ OBS لاختيار المشهد</option>
              ) : (
                obs.scenes.map((sc) => (
                  <option key={sc} value={sc}>{sc}</option>
                ))
              )}
            </select>
            <button
              type="button"
              className="btn-mcr"
              disabled={busy || !obs.connected || !targetScene}
              onClick={() => syncOverlaysToObs([selectedKey])}
            >
              <Link2 size={13} />
              إضافة المحدد لـ OBS
            </button>
            <button
              type="button"
              className="btn-mcr btn-gold"
              disabled={busy || !obs.connected || !targetScene}
              onClick={() => syncOverlaysToObs()}
            >
              <Link2 size={13} />
              إضافة كل القوالب لـ OBS
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
