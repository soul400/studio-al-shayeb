'use client';

import React, { useEffect, useState } from 'react';
import { Swords, Tv } from 'lucide-react';
import { apiFetch, type Competitor, type LiveEventItem } from '@/lib/api';

interface MatchItem {
  id: number;
  title_ar: string;
  mode: '1V1' | '4WAY';
  status: string;
  competitor_ids: number[];
  scores: Record<string, number>;
  timer_seconds: number;
}

interface MatchDetail extends MatchItem {
  competitors: Array<
    Competitor & {
      mena_latest?: { rank: number; score: number; rank_delta: number | null };
      a1_latest?: { rank: number; score: number; rank_delta: number | null };
    }
  >;
  notes: Array<{ id: number; author: string; note_text: string; created_at_utc: string }>;
}

interface Props {
  competitors: Competitor[];
  liveEvents: LiveEventItem[];
  providerName: string;
  providerConnected: boolean;
  onSwitchProvider: (provider: string, room: string) => void;
  onStopProvider: () => void;
}

export function MatchAnalysisTab({
  competitors,
  liveEvents,
  providerName,
  providerConnected,
  onSwitchProvider,
  onStopProvider,
}: Props) {
  const [matches, setMatches] = useState<MatchItem[]>([]);
  const [selected, setSelected] = useState<MatchDetail | null>(null);
  const [noteText, setNoteText] = useState('');
  const [newTitle, setNewTitle] = useState('');
  const [c1, setC1] = useState<number>(0);
  const [c2, setC2] = useState<number>(0);
  const [roomHandle, setRoomHandle] = useState('demo_arena');
  const [selProvider, setSelProvider] = useState(providerName || 'simulation');

  async function loadMatches() {
    const list = await apiFetch<MatchItem[]>('/api/matches');
    setMatches(list);
    if (list[0] && !selected) {
      setSelected(await apiFetch<MatchDetail>(`/api/matches/${list[0].id}`));
    }
  }

  useEffect(() => {
    loadMatches().catch(() => {});
  }, []);

  async function handleCreateMatch(e: React.FormEvent) {
    e.preventDefault();
    if (!newTitle.trim() || !c1 || !c2) return;
    const det = await apiFetch<MatchDetail>('/api/matches', {
      method: 'POST',
      body: JSON.stringify({ title_ar: newTitle, mode: '1V1', competitor_ids: [c1, c2], status: 'LIVE' }),
    });
    setNewTitle('');
    setSelected(det);
    loadMatches();
  }

  async function adjustScore(cid: number, delta: number) {
    if (!selected) return;
    const key = String(cid);
    const nextScores = { ...selected.scores, [key]: Math.max(0, (selected.scores[key] || 0) + delta) };
    const det = await apiFetch<MatchDetail>(`/api/matches/${selected.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ scores: nextScores }),
    });
    setSelected(det);
    await pushScoreboardOverlay(det);
  }

  async function setMatchStatus(status: string) {
    if (!selected) return;
    const det = await apiFetch<MatchDetail>(`/api/matches/${selected.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
    setSelected(det);
    loadMatches();
  }

  async function pushScoreboardOverlay(det: MatchDetail) {
    const comps = det.competitors.slice(0, 2).map((c) => ({
      name_ar: c.display_name_ar,
      score: det.scores[String(c.id)] || 0,
    }));
    await apiFetch('/api/overlays/scoreboard', {
      method: 'PUT',
      body: JSON.stringify({ visible: true, payload: { title_ar: det.title_ar, timer: 'LIVE', competitors: comps } }),
    });
  }

  async function pushMatchIntroOverlay(det: MatchDetail) {
    const l = det.competitors[0];
    const r = det.competitors[1];
    await apiFetch('/api/overlays/match-intro', {
      method: 'PUT',
      body: JSON.stringify({
        visible: true,
        payload: {
          title_ar: det.title_ar,
          subtitle_ar: 'ستديو الشايب — تحليل المواجهة',
          left_name: l?.display_name_ar || 'المنافس ١',
          left_meta: l ? `${l.league_tier} | ${l.mena_latest ? '#' + l.mena_latest.rank : '—'}` : '',
          right_name: r?.display_name_ar || 'المنافس ٢',
          right_meta: r ? `${r.league_tier} | ${r.mena_latest ? '#' + r.mena_latest.rank : '—'}` : '',
        },
      }),
    });
  }

  async function handleAddNote(e: React.FormEvent) {
    e.preventDefault();
    if (!selected || !noteText.trim()) return;
    await apiFetch(`/api/matches/${selected.id}/notes`, {
      method: 'POST',
      body: JSON.stringify({ note_text: noteText, author: 'operator' }),
    });
    setNoteText('');
    setSelected(await apiFetch<MatchDetail>(`/api/matches/${selected.id}`));
  }

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', height: '100%', overflow: 'hidden' }}>
      <div className="scroll-thin" style={{ padding: '8px 12px', borderInlineEnd: '1px solid var(--border-hairline)', display: 'flex', flexDirection: 'column', gap: '7px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--gold-primary)', display: 'flex', alignItems: 'center', gap: '5px' }}>
            <Swords size={13} /> المواجهات ولوحة النتائج
          </span>
          {matches.length > 0 && (
            <select className="select-mcr" value={selected?.id || ''} onChange={async (e) => setSelected(await apiFetch<MatchDetail>(`/api/matches/${e.target.value}`))}>
              {matches.map((m) => <option key={m.id} value={m.id}>{m.title_ar} ({m.status})</option>)}
            </select>
          )}
        </div>

        <form onSubmit={handleCreateMatch} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr auto', gap: '4px' }}>
          <input className="input-mcr" value={newTitle} onChange={(e) => setNewTitle(e.target.value)} placeholder="عنوان مواجهة" />
          <select className="select-mcr" value={c1} onChange={(e) => setC1(Number(e.target.value))}>
            <option value={0}>المنافس ١</option>
            {competitors.map((c) => <option key={c.id} value={c.id}>{c.display_name_ar}</option>)}
          </select>
          <select className="select-mcr" value={c2} onChange={(e) => setC2(Number(e.target.value))}>
            <option value={0}>المنافس ٢</option>
            {competitors.map((c) => <option key={c.id} value={c.id}>{c.display_name_ar}</option>)}
          </select>
          <button type="submit" className="btn-mcr btn-gold">إنشاء</button>
        </form>

        {selected && (
          <>
            <div style={{ display: 'flex', gap: '5px', alignItems: 'center' }}>
              <button type="button" className={`btn-mcr ${selected.status === 'LIVE' ? 'btn-program' : ''}`} onClick={() => setMatchStatus('LIVE')}>LIVE</button>
              <button type="button" className="btn-mcr" onClick={() => setMatchStatus('FINISHED')}>إنهاء</button>
              <button type="button" className="btn-mcr" onClick={() => pushScoreboardOverlay(selected)}><Tv size={11} /> لوحة النتائج</button>
              <button type="button" className="btn-mcr" onClick={() => pushMatchIntroOverlay(selected)}><Tv size={11} /> تقديم المواجهة</button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
              {selected.competitors.map((c) => (
                <div key={c.id} style={{ background: 'var(--bg-surface)', border: '1px solid var(--border-hairline)', padding: '7px' }}>
                  <div style={{ fontWeight: 700, fontSize: '12px' }}>{c.display_name_ar}</div>
                  <div className="mono-ltr" style={{ fontSize: '16px', fontWeight: 700, color: 'var(--gold-highlight)', margin: '3px 0' }}>
                    {(selected.scores[String(c.id)] || 0).toLocaleString('en-US')}
                  </div>
                  <div style={{ display: 'flex', gap: '4px', marginBottom: '4px' }}>
                    <button type="button" className="btn-mcr" style={{ padding: '2px 6px', fontSize: '10px' }} onClick={() => adjustScore(c.id, 100)}>+100</button>
                    <button type="button" className="btn-mcr" style={{ padding: '2px 6px', fontSize: '10px' }} onClick={() => adjustScore(c.id, 1000)}>+1K</button>
                    <button type="button" className="btn-mcr" style={{ padding: '2px 6px', fontSize: '10px' }} onClick={() => adjustScore(c.id, -100)}>-100</button>
                  </div>
                  <div style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
                    MENA: {c.mena_latest ? `#${c.mena_latest.rank}` : '—'} | A1: {c.a1_latest ? `#${c.a1_latest.rank}` : '—'}
                  </div>
                </div>
              ))}
            </div>

            <form onSubmit={handleAddNote} style={{ display: 'flex', gap: '5px' }}>
              <input className="input-mcr" style={{ flex: 1 }} value={noteText} onChange={(e) => setNoteText(e.target.value)} placeholder="ملاحظة تحليلية..." />
              <button type="submit" className="btn-mcr btn-preview">حفظ</button>
            </form>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
              {selected.notes.map((n) => (
                <div key={n.id} style={{ fontSize: '11px', background: 'var(--bg-surface)', padding: '5px 8px', borderRight: '2px solid var(--gold-primary)' }}>
                  {n.note_text}
                </div>
              ))}
            </div>
          </>
        )}
      </div>

      <div className="scroll-thin" style={{ padding: '8px 12px', display: 'flex', flexDirection: 'column', gap: '7px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: '12px', fontWeight: 700 }}>الخط الزمني لأحداث البث</span>
          <span className="badge-mcr" style={{ color: providerConnected ? '#47D18C' : '#9CA3AF' }}>{providerConnected ? 'نشط' : 'متوقف'}</span>
        </div>

        <div style={{ display: 'flex', gap: '4px' }}>
          <select className="select-mcr" value={selProvider} onChange={(e) => setSelProvider(e.target.value)}>
            <option value="simulation">Simulation Mode</option>
            <option value="eulerstream_community">EulerStream Community</option>
            <option value="tiktools_sandbox">TikTools Sandbox</option>
          </select>
          <input className="input-mcr mono-ltr" style={{ flex: 1 }} value={roomHandle} onChange={(e) => setRoomHandle(e.target.value)} placeholder="@handle" />
          <button type="button" className="btn-mcr btn-gold" onClick={() => onSwitchProvider(selProvider, roomHandle)}>تشغيل</button>
          <button type="button" className="btn-mcr" onClick={onStopProvider}>إيقاف</button>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
          {liveEvents.slice(0, 20).map((ev, i) => (
            <div key={i} style={{ fontSize: '11px', padding: '5px 8px', background: 'var(--bg-surface)', border: '1px solid var(--border-hairline)', display: 'flex', justifyContent: 'space-between', gap: '6px' }}>
              <div>{ev.is_simulated && <span style={{ color: '#FDB022', fontWeight: 700, marginInlineEnd: '4px' }}>[محاكاة]</span>}<strong>{ev.sender_name}:</strong> {ev.summary_ar}</div>
              <span className="mono-ltr" style={{ color: 'var(--text-muted)' }}>{ev.received_at_utc.slice(11, 19)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
