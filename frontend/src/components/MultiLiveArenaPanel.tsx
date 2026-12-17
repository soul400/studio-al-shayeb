'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { ArrowUpDown, LayoutGrid, MonitorPlay, Power, Radio, RefreshCw, Trash2, Volume2, VolumeX } from 'lucide-react';
import { apiFetch, type ArenaSlot, type Competitor, type ToktikLiveCheckResponse, type ToktikLiveCheckResult, type ToktikPlaybackResponse } from '@/lib/api';
import { PRESET_STREAMERS, type PresetStreamer } from '@/lib/streamers';

interface Props {
  slots: ArenaSlot[];
  competitors?: Competitor[];
  onRefresh: () => void;
}

const STATUS_AR: Record<ArenaSlot['status'], { label: string; color: string }> = {
  CONNECTED: { label: 'متصل', color: '#47D18C' },
  BUFFERING: { label: 'تقطيع', color: '#FDB022' },
  FALLBACK: { label: 'شريحة بديلة', color: '#FDB022' },
  BLOCKED: { label: 'محجوب/تحقق', color: '#F97066' },
  SIMULATED: { label: 'محاكاة [SIM]', color: '#FDB022' },
  OFFLINE: { label: 'خامل (محرر)', color: '#9CA3AF' },
};

export function MultiLiveArenaPanel({ slots, competitors = [], onRefresh }: Props) {
  const [editingSlot, setEditingSlot] = useState<number | null>(null);
  const [selectedPreset, setSelectedPreset] = useState<string>('__custom__');
  const [draftHandle, setDraftHandle] = useState('');
  const [draftName, setDraftName] = useState('');
  const [draftMode, setDraftMode] = useState<ArenaSlot['source_mode']>('browser_source');
  const [draftAuth, setDraftAuth] = useState(true);
  const [checkingLive, setCheckingLive] = useState(false);
  const [liveMap, setLiveMap] = useState<Record<string, ToktikLiveCheckResult>>({});
  const [apiNotice, setApiNotice] = useState('');
  const [customStreamers, setCustomStreamers] = useState<PresetStreamer[]>([]);

  useEffect(() => {
    try {
      const raw = localStorage.getItem('studio_custom_streamers');
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) setCustomStreamers(parsed);
      }
    } catch {}
  }, []);

  const streamerOptions = useMemo(() => {
    const byHandle = new Map<string, PresetStreamer>();
    for (const item of PRESET_STREAMERS) {
      byHandle.set(item.handle.toLowerCase(), item);
    }
    for (const item of customStreamers) {
      if (item.handle && !byHandle.has(item.handle.toLowerCase())) {
        byHandle.set(item.handle.toLowerCase(), item);
      }
    }
    for (const c of competitors) {
      const h = c.handle.trim().replace(/^@/, '');
      if (h && !byHandle.has(h.toLowerCase())) {
        byHandle.set(h.toLowerCase(), { handle: h, displayName: c.display_name_ar || h });
      }
    }
    return Array.from(byHandle.values());
  }, [competitors, customStreamers]);

  function startEdit(s: ArenaSlot) {
    setEditingSlot(s.slot_index);
    const clean = s.handle.trim().replace(/^@/, '');
    const matched = streamerOptions.find((x) => x.handle.toLowerCase() === clean.toLowerCase());
    setSelectedPreset(matched ? matched.handle : '__custom__');
    setDraftHandle(s.handle);
    setDraftName(s.display_name_ar);
    setDraftMode(s.source_mode);
    setDraftAuth(Boolean(s.is_authorized));
  }

  function handlePresetChange(value: string) {
    setSelectedPreset(value);
    if (value === '__custom__') {
      setDraftHandle('');
      setDraftName('');
      return;
    }
    const found = streamerOptions.find((x) => x.handle === value);
    if (found) {
      setDraftHandle(found.handle);
      setDraftName(found.displayName);
    }
  }

  async function saveSlot(s: ArenaSlot) {
    const clean = draftHandle.trim().replace(/^@/, '');
    const nameToSave = draftName.trim() || clean || `المصدر ${s.slot_index}`;
    if (clean && !streamerOptions.some((x) => x.handle.toLowerCase() === clean.toLowerCase())) {
      const nextCustom = [...customStreamers, { handle: clean, displayName: nameToSave }];
      setCustomStreamers(nextCustom);
      try {
        localStorage.setItem('studio_custom_streamers', JSON.stringify(nextCustom));
      } catch {}
    }
    await apiFetch(`/api/arena/slots/${s.slot_index}`, {
      method: 'PUT',
      body: JSON.stringify({
        handle: clean,
        display_name_ar: nameToSave,
        source_mode: draftMode,
        obs_input_name: s.obs_input_name || `LIVE_SRC_${s.slot_index}`,
        stream_url: clean ? `https://www.tiktok.com/@${clean}/live` : '',
        is_authorized: draftAuth,
      }),
    });
    setEditingSlot(null);
    onRefresh();
  }

  async function toggleActive(s: ArenaSlot) {
    const action = s.is_active ? 'deactivate' : 'activate';
    await apiFetch(`/api/arena/slots/${s.slot_index}/${action}`, { method: 'POST' });
    onRefresh();
  }

  async function clearSlot(slotIndex: number) {
    await apiFetch(`/api/arena/slots/${slotIndex}`, { method: 'DELETE' });
    onRefresh();
  }

  async function swapNext(slotIndex: number) {
    const target = slotIndex === 4 ? 1 : slotIndex + 1;
    await apiFetch('/api/arena/slots/reorder', {
      method: 'POST',
      body: JSON.stringify({ source_index: slotIndex, target_index: target }),
    });
    onRefresh();
  }

  async function toggleMute(s: ArenaSlot) {
    await apiFetch(`/api/arena/slots/${s.slot_index}/audio`, {
      method: 'POST',
      body: JSON.stringify({ muted: !Boolean(s.muted) }),
    });
    onRefresh();
  }

  async function changeVol(s: ArenaSlot, db: number) {
    await apiFetch(`/api/arena/slots/${s.slot_index}/audio`, {
      method: 'POST',
      body: JSON.stringify({ volume_db: db }),
    });
    onRefresh();
  }

  async function refreshSource(slotIndex: number) {
    try {
      await apiFetch(`/api/arena/slots/${slotIndex}/refresh`, { method: 'POST' });
    } catch {}
  }

  async function checkAllLiveStatus() {
    setCheckingLive(true);
    setApiNotice('');
    try {
      const handles = slots.map((s) => s.handle).filter(Boolean);
      const res = await apiFetch<ToktikLiveCheckResponse>('/api/toktikhq/live-check', {
        method: 'POST',
        body: JSON.stringify({ handles }),
      });
      const next: Record<string, ToktikLiveCheckResult> = {};
      for (const item of res.results || []) {
        const key = (item.handle || item.input || '').replace(/^@/, '').toLowerCase();
        if (key) next[key] = item;
      }
      setLiveMap(next);
      setApiNotice(`فحص البث: ${res.summary.live} مباشر / ${res.summary.offline} غير متصل`);
    } catch (err) {
      setApiNotice(err instanceof Error ? err.message : 'تعذر فحص حالة البث');
    } finally {
      setCheckingLive(false);
    }
  }

  async function arrangeObsGrid() {
    setApiNotice('');
    try {
      const res = await apiFetch<{ scene_name: string }>('/api/obs/arena/arrange', {
        method: 'POST',
        body: JSON.stringify({ scene_name: '' }),
      });
      setApiNotice(`تم ترتيب 4 شاشات (2×2) في مشهد ${res.scene_name}`);
    } catch (err) {
      setApiNotice(err instanceof Error ? err.message : 'تعذر ترتيب الشاشات في OBS');
    }
  }

  async function fetchSlotPlayback(s: ArenaSlot) {
    if (!s.handle) return;
    setApiNotice('');
    try {
      const target = liveMap[s.handle.toLowerCase()]?.creatorUid || s.handle;
      const pb = await apiFetch<ToktikPlaybackResponse>(`/api/toktikhq/playback/${encodeURIComponent(target)}`);
      const url = pb.hls_url || pb.flv_url;
      if (pb.status === 'live' && url) {
        await apiFetch(`/api/arena/slots/${s.slot_index}`, {
          method: 'PUT',
          body: JSON.stringify({
            handle: s.handle,
            display_name_ar: s.display_name_ar,
            source_mode: s.source_mode,
            obs_input_name: s.obs_input_name,
            stream_url: url,
            is_authorized: Boolean(s.is_authorized),
          }),
        });
        setApiNotice(`تم تحديث رابط البث المباشر لـ @${s.handle}`);
        onRefresh();
      } else {
        setApiNotice(pb.message || `الحالة لـ @${s.handle}: ${pb.status}`);
      }
    } catch (err) {
      setApiNotice(err instanceof Error ? err.message : 'تعذر جلب رابط التشغيل');
    }
  }

  const activeCount = slots.filter((s) => s.is_active).length;

  return (
    <section style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      <div className="panel-header">
        <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-primary)' }}>
          <MonitorPlay size={14} color="var(--gold-primary)" />
          ساحة البثوث المتعددة (المصادر النشطة: {activeCount}/4)
        </span>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          {apiNotice && <span style={{ fontSize: '10px', color: 'var(--gold-highlight)' }}>{apiNotice}</span>}
          <button type="button" className="btn-mcr" onClick={arrangeObsGrid} title="ترتيب الـ 4 بثوث في OBS بشبكة 2×2 دون تداخل مع الترتيب">
            <LayoutGrid size={11} /> ترتيب 2×2 في OBS
          </button>
          <button type="button" className="btn-mcr btn-gold" onClick={checkAllLiveStatus} disabled={checkingLive} title="فحص البث المباشر عبر TokTik HQ">
            <Radio size={11} /> {checkingLive ? 'جاري الفحص...' : 'فحص البثوث'}
          </button>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gridTemplateRows: '1fr 1fr', gap: '1px', background: 'var(--border-hairline)', flex: 1, overflow: 'hidden' }}>
        {slots.map((s) => {
          const st = STATUS_AR[s.status] || STATUS_AR.OFFLINE;
          const isEditing = editingSlot === s.slot_index;
          return (
            <div key={s.slot_index} style={{ background: 'var(--bg-canvas)', padding: '9px 10px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '6px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <span className="mono-ltr" style={{ fontSize: '11px', fontWeight: 700, color: 'var(--gold-primary)' }}>SRC-{s.slot_index}</span>
                  <span style={{ fontSize: '13px', fontWeight: 700 }}>{s.display_name_ar || `المصدر ${s.slot_index}`}</span>
                </div>
                <span className="badge-mcr" style={{ color: st.color, borderColor: st.color }}>{st.label}</span>
              </div>

              {isEditing ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
                  <select
                    className="select-mcr"
                    style={{ width: '100%', fontSize: '11px' }}
                    value={selectedPreset}
                    onChange={(e) => handlePresetChange(e.target.value)}
                  >
                    <option value="__custom__">— إدخال اسم ستريمر جديد —</option>
                    {streamerOptions.map((stOpt) => (
                      <option key={stOpt.handle} value={stOpt.handle}>
                        {stOpt.displayName} (@{stOpt.handle})
                      </option>
                    ))}
                  </select>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '5px' }}>
                    <input
                      className="input-mcr mono-ltr"
                      value={draftHandle}
                      onChange={(e) => {
                        setDraftHandle(e.target.value);
                        setSelectedPreset('__custom__');
                      }}
                      placeholder="@handle"
                    />
                    <input
                      className="input-mcr"
                      value={draftName}
                      onChange={(e) => setDraftName(e.target.value)}
                      placeholder="الاسم بالعربية"
                    />
                  </div>
                  <div style={{ display: 'flex', gap: '5px', alignItems: 'center', fontSize: '11px' }}>
                    <select className="select-mcr" value={draftMode} onChange={(e) => setDraftMode(e.target.value as ArenaSlot['source_mode'])}>
                      <option value="browser_source">OBS Browser Source</option>
                      <option value="window_capture">Window + WASAPI</option>
                      <option value="fallback_slate">شريحة بديلة</option>
                      <option value="simulated">محاكاة [SIM]</option>
                    </select>
                    <label style={{ display: 'flex', alignItems: 'center', gap: '3px' }}>
                      <input type="checkbox" checked={draftAuth} onChange={(e) => setDraftAuth(e.target.checked)} />
                      مصرح
                    </label>
                    <button type="button" className="btn-mcr btn-gold" onClick={() => saveSlot(s)}>حفظ</button>
                    <button type="button" className="btn-mcr" onClick={() => setEditingSlot(null)}>إلغاء</button>
                  </div>
                </div>
              ) : (
                <div style={{ background: 'var(--bg-surface)', border: '1px solid var(--border-hairline)', padding: '6px 8px', fontSize: '11px', color: 'var(--text-secondary)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span className="mono-ltr">
                      {s.handle ? `@${s.handle}` : 'غير معين'}
                      {s.handle && liveMap[s.handle.toLowerCase()] && (
                        <span style={{ marginRight: '6px', fontSize: '10px', color: liveMap[s.handle.toLowerCase()].status === 'live' ? '#47D18C' : '#9CA3AF' }}>
                          [{liveMap[s.handle.toLowerCase()].status === 'live' ? 'مباشر الآن' : liveMap[s.handle.toLowerCase()].status}]
                        </span>
                      )}
                    </span>
                    <span className="mono-ltr">{s.obs_input_name}</span>
                  </div>
                  {s.last_error && (
                    <div style={{ marginTop: '3px', color: '#FDB022', fontSize: '10px' }}>{s.last_error}</div>
                  )}
                </div>
              )}

              {/* Audio & Controls */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '4px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '5px', flex: 1 }}>
                  <button type="button" className={`btn-mcr ${s.muted ? 'btn-program' : 'btn-preview'}`} onClick={() => toggleMute(s)} title="كتم/تشغيل الصوت">
                    {s.muted ? <VolumeX size={12} /> : <Volume2 size={12} />}
                  </button>
                  <input type="range" min={-40} max={0} step={1} value={s.volume_db} onChange={(e) => changeVol(s, Number(e.target.value))} style={{ flex: 1, accentColor: '#C9A24D' }} />
                  <span className="mono-ltr" style={{ fontSize: '10px', width: '40px', textAlign: 'right' }}>{s.volume_db}dB</span>
                </div>
                <div style={{ display: 'flex', gap: '3px' }}>
                  <button type="button" className={`btn-mcr ${s.is_active ? 'btn-preview' : ''}`} onClick={() => toggleActive(s)} title={s.is_active ? 'إيقاف وتحرير الذاكرة' : 'تشغيل المصدر'}>
                    <Power size={12} />
                  </button>
                  <button type="button" className="btn-mcr" onClick={() => refreshSource(s.slot_index)} title="إعادة تحميل"><RefreshCw size={12} /></button>
                  {s.handle && (
                    <button type="button" className="btn-mcr" onClick={() => fetchSlotPlayback(s)} title="جلب رابط التشغيل من TokTik HQ"><Radio size={12} /></button>
                  )}
                  <button type="button" className="btn-mcr" onClick={() => swapNext(s.slot_index)} title="تبديل الترتيب"><ArrowUpDown size={12} /></button>
                  <button type="button" className="btn-mcr" onClick={() => startEdit(s)}>تعديل</button>
                  <button type="button" className="btn-mcr" onClick={() => clearSlot(s.slot_index)} title="تفريغ الخانة"><Trash2 size={12} /></button>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
