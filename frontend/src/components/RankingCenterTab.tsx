'use client';

import React, { useState } from 'react';
import { FileSpreadsheet, History, Plus, RefreshCw, ShieldCheck, Trophy, Tv } from 'lucide-react';
import { apiFetch, type Competitor, type RankingBoardResponse } from '@/lib/api';

interface Props {
  boardType: 'MENA_HOURLY' | 'A1_LEAGUE';
  onBoardChange: (b: 'MENA_HOURLY' | 'A1_LEAGUE') => void;
  boardData: RankingBoardResponse | null;
  competitors: Competitor[];
  onRefresh: () => void;
}

interface SnapshotSummary {
  id: number;
  board_type: string;
  slot_hour_utc: string;
  observed_at_utc: string;
  entered_at_utc: string;
  revision: number;
  is_current: number;
  entry_count: number;
}

interface AuditEntry {
  id: number;
  action: string;
  reason: string;
  board_type: string;
  slot_hour_utc: string;
  revision: number;
  created_at_utc: string;
}

export function RankingCenterTab({ boardType, onBoardChange, boardData, competitors, onRefresh }: Props) {
  const [subView, setSubView] = useState<'table' | 'entry' | 'history' | 'audit'>('table');
  const [newHandle, setNewHandle] = useState('');
  const [newName, setNewName] = useState('');
  const [newTier, setNewTier] = useState('A1');
  const [slotHour, setSlotHour] = useState(() => new Date().toISOString().slice(0, 13) + ':00:00Z');
  const [observedAt, setObservedAt] = useState(() => new Date().toISOString().slice(0, 19) + 'Z');
  const [correctionReason, setCorrectionReason] = useState('');
  const [rows, setRows] = useState<Array<{ competitor_id: number; rank: number; score: number }>>([]);
  const [bulkText, setBulkText] = useState('');
  const [historyList, setHistoryList] = useState<SnapshotSummary[]>([]);
  const [auditList, setAuditList] = useState<AuditEntry[]>([]);
  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  async function addCompetitor(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg('');
    try {
      const created = await apiFetch<Competitor>('/api/competitors', {
        method: 'POST',
        body: JSON.stringify({ handle: newHandle, display_name_ar: newName, league_tier: newTier, region: 'MENA', is_authorized_source: true }),
      });
      setNewHandle('');
      setNewName('');
      setRows((prev) => [...prev, { competitor_id: created.id, rank: prev.length + 1, score: 0 }]);
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'فشل إضافة المتسابق');
    }
  }

  async function handleBulkParse() {
    setErrorMsg('');
    try {
      const parsed = await apiFetch<Array<{ competitor_id: number; rank: number; score: number }>>('/api/rankings/bulk-parse', {
        method: 'POST',
        body: JSON.stringify({ raw_text: bulkText, default_tier: boardType === 'A1_LEAGUE' ? 'A1' : 'A2' }),
      });
      setRows(parsed);
      setBulkText('');
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'تعذر تحليل النص الجماعي');
    }
  }

  async function publishBoard() {
    setErrorMsg('');
    try {
      await apiFetch('/api/rankings/publish', {
        method: 'POST',
        body: JSON.stringify({
          board_type: boardType,
          slot_hour_utc: slotHour,
          observed_at_utc: observedAt,
          entries: rows,
          source_type: 'MANUAL',
          verification_status: 'MANUAL_VERIFIED',
          correction_reason: correctionReason,
        }),
      });
      setSubView('table');
      setCorrectionReason('');
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'فشل نشر الترتيب');
    }
  }

  function openEntryModal() {
    const base = (boardData?.entries || []).map((e) => ({
      competitor_id: e.competitor_id,
      rank: e.rank,
      score: e.score,
    }));
    setRows(base.length ? base : competitors.slice(0, 5).map((c, idx) => ({ competitor_id: c.id, rank: idx + 1, score: 0 })));
    setSlotHour(new Date().toISOString().slice(0, 13) + ':00:00Z');
    setObservedAt(new Date().toISOString().slice(0, 19) + 'Z');
    setSubView('entry');
  }

  async function openHistory() {
    const h = await apiFetch<SnapshotSummary[]>(`/api/rankings/history?board_type=${boardType}`);
    setHistoryList(h);
    setSubView('history');
  }

  async function openAudit() {
    const a = await apiFetch<AuditEntry[]>('/api/rankings/audit');
    setAuditList(a);
    setSubView('audit');
  }

  async function syncFromToktikHQ() {
    setSyncing(true);
    setErrorMsg('');
    setSyncMsg('');
    try {
      const res = await apiFetch<RankingBoardResponse & { toktikhq_meta?: { total_synced?: number; masked_count?: number } }>(
        '/api/rankings/sync/toktikhq',
        {
          method: 'POST',
          body: JSON.stringify({ board_type: boardType, region: 'MENA', limit: 50 }),
        },
      );
      const total = res.toktikhq_meta?.total_synced ?? res.entries?.length ?? 0;
      setSyncMsg(`تم جلب ${total} متسابق من TokTik HQ (MENA)`);
      setSubView('table');
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'فشل الجلب من TokTik HQ');
    } finally {
      setSyncing(false);
    }
  }

  async function pushToOverlay() {
    await apiFetch('/api/overlays/leaderboard', {
      method: 'PUT',
      body: JSON.stringify({
        visible: true,
        payload: {
          board_type: boardType,
          title_ar: boardType === 'A1_LEAGUE' ? 'تصنيف دوري A1' : 'تصنيف السيرفر العربي — الساعة الحالية',
        },
      }),
    });
    const movements = (boardData?.entries || [])
      .filter((e) => e.rank_delta !== null && e.rank_delta !== 0)
      .slice(0, 5)
      .map((e) => ({ name_ar: e.display_name_ar, rank: e.rank, delta: e.rank_delta }));
    if (movements.length) {
      await apiFetch('/api/overlays/ranking-movement', {
        method: 'PUT',
        body: JSON.stringify({
          visible: true,
          payload: { board_label: boardType === 'A1_LEAGUE' ? 'دوري A1' : 'السيرفر العربي', items: movements },
        }),
      });
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '6px 12px', borderBottom: '1px solid var(--border-hairline)', background: 'var(--bg-surface)' }}>
        <div style={{ display: 'flex', gap: '5px' }}>
          <button type="button" className={`btn-mcr ${boardType === 'MENA_HOURLY' ? 'btn-gold' : ''}`} onClick={() => { onBoardChange('MENA_HOURLY'); setSubView('table'); }}>
            <Trophy size={12} /> MENA
          </button>
          <button type="button" className={`btn-mcr ${boardType === 'A1_LEAGUE' ? 'btn-gold' : ''}`} onClick={() => { onBoardChange('A1_LEAGUE'); setSubView('table'); }}>
            دوري A1
          </button>
          <button type="button" className={`btn-mcr ${subView === 'history' ? 'btn-gold' : ''}`} onClick={openHistory}><History size={12} /> السجل</button>
          <button type="button" className={`btn-mcr ${subView === 'audit' ? 'btn-gold' : ''}`} onClick={openAudit}><ShieldCheck size={12} /> التدقيق</button>
        </div>
        <div style={{ display: 'flex', gap: '5px', alignItems: 'center' }}>
          <button type="button" className="btn-mcr btn-gold" onClick={syncFromToktikHQ} disabled={syncing} title="جلب الترتيب مباشرة من TokTik HQ API">
            <RefreshCw size={12} /> {syncing ? 'جاري الجلب...' : 'تحديث TokTik HQ'}
          </button>
          <button type="button" className="btn-mcr" onClick={pushToOverlay} title="إرسال للرسوميات"><Tv size={12} /> بث الجدول</button>
          <button type="button" className="btn-mcr btn-preview" onClick={openEntryModal}><Plus size={12} /> إدخال / تحديث</button>
        </div>
      </div>

      {subView === 'table' && (errorMsg || syncMsg) && (
        <div style={{ padding: '5px 12px', fontSize: '11px', borderBottom: '1px solid var(--border-hairline)', color: errorMsg ? '#F97066' : '#47D18C', background: errorMsg ? 'rgba(249,112,102,0.08)' : 'rgba(18,183,106,0.08)' }}>
          {errorMsg || syncMsg}
        </div>
      )}

      {subView === 'entry' && (
        <div className="scroll-thin" style={{ padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: '8px', flex: 1 }}>
          <form onSubmit={addCompetitor} style={{ display: 'flex', gap: '5px', alignItems: 'center', paddingBottom: '6px', borderBottom: '1px solid var(--border-hairline)' }}>
            <input className="input-mcr mono-ltr" value={newHandle} onChange={(e) => setNewHandle(e.target.value)} placeholder="@handle" required />
            <input className="input-mcr" value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="الاسم بالعربية" required />
            <select className="select-mcr" value={newTier} onChange={(e) => setNewTier(e.target.value)}>
              <option value="A1">A1</option><option value="A2">A2</option><option value="B1">B1</option>
            </select>
            <button type="submit" className="btn-mcr">إضافة</button>
          </form>

          <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
            <textarea
              className="input-mcr mono-ltr"
              rows={2}
              style={{ flex: 1, fontSize: '11px' }}
              value={bulkText}
              onChange={(e) => setBulkText(e.target.value)}
              placeholder="إدخال جماعي: 1, @handle, 150000, الاسم (سطر لكل متسابق)"
            />
            <button type="button" className="btn-mcr" onClick={handleBulkParse}><FileSpreadsheet size={13} /> استيراد</button>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '6px', fontSize: '11px' }}>
            <label>ساعة التصنيف: <input className="input-mcr mono-ltr" style={{ width: '100%' }} value={slotHour} onChange={(e) => setSlotHour(e.target.value)} /></label>
            <label>وقت الرصد الفعلي: <input className="input-mcr mono-ltr" style={{ width: '100%' }} value={observedAt} onChange={(e) => setObservedAt(e.target.value)} /></label>
            <label>سبب التصحيح: <input className="input-mcr" style={{ width: '100%' }} value={correctionReason} onChange={(e) => setCorrectionReason(e.target.value)} placeholder="فارغ للنشر الجديد" /></label>
          </div>

          {rows.map((r, i) => (
            <div key={i} style={{ display: 'grid', gridTemplateColumns: '64px 1fr 120px 56px', gap: '5px', alignItems: 'center' }}>
              <input type="number" className="input-mcr mono-ltr" value={r.rank} onChange={(e) => setRows((p) => p.map((x, idx) => (idx === i ? { ...x, rank: Number(e.target.value) } : x)))} />
              <select className="select-mcr" value={r.competitor_id} onChange={(e) => setRows((p) => p.map((x, idx) => (idx === i ? { ...x, competitor_id: Number(e.target.value) } : x)))}>
                {competitors.map((c) => <option key={c.id} value={c.id}>{c.display_name_ar} (@{c.handle})</option>)}
              </select>
              <input type="number" className="input-mcr mono-ltr" value={r.score} onChange={(e) => setRows((p) => p.map((x, idx) => (idx === i ? { ...x, score: Number(e.target.value) } : x)))} />
              <button type="button" className="btn-mcr" onClick={() => setRows((p) => p.filter((_, idx) => idx !== i))}>حذف</button>
            </div>
          ))}

          {errorMsg && <div style={{ fontSize: '11px', color: '#F97066' }}>{errorMsg}</div>}

          <div style={{ display: 'flex', gap: '8px', marginTop: 'auto' }}>
            <button type="button" className="btn-mcr" onClick={() => competitors[0] && setRows((p) => [...p, { competitor_id: competitors[0].id, rank: p.length + 1, score: 0 }])}>+ صف</button>
            <button type="button" className="btn-mcr btn-gold" onClick={publishBoard}>نشر اللقطة</button>
            <button type="button" className="btn-mcr" onClick={() => setSubView('table')}>عودة</button>
          </div>
        </div>
      )}

      {subView === 'history' && (
        <div className="scroll-thin" style={{ padding: '8px 12px', flex: 1 }}>
          {historyList.map((h) => (
            <div key={h.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '7px 8px', borderBottom: '1px solid var(--border-hairline)', fontSize: '11px' }}>
              <span className="mono-ltr">{h.slot_hour_utc} (Rev {h.revision})</span>
              <span>المتسابقون: {h.entry_count} | رصد: {h.observed_at_utc.slice(11, 16)}Z | إدخال: {h.entered_at_utc.slice(11, 16)}Z</span>
            </div>
          ))}
        </div>
      )}

      {subView === 'audit' && (
        <div className="scroll-thin" style={{ padding: '8px 12px', flex: 1 }}>
          {auditList.map((a) => (
            <div key={a.id} style={{ padding: '7px 8px', borderBottom: '1px solid var(--border-hairline)', fontSize: '11px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--gold-highlight)' }}>
                <span>{a.action} ({a.board_type} Rev {a.revision})</span>
                <span className="mono-ltr">{a.created_at_utc.slice(0, 19)}Z</span>
              </div>
              <div style={{ color: 'var(--text-secondary)', marginTop: '2px' }}>السبب: {a.reason}</div>
            </div>
          ))}
        </div>
      )}

      {subView === 'table' && (
        <div className="scroll-thin" style={{ flex: 1 }}>
          {boardData?.snapshot && (
            <div style={{ padding: '5px 10px', fontSize: '10px', color: 'var(--text-secondary)', borderBottom: '1px solid var(--border-hairline)', display: 'flex', justifyContent: 'space-between' }}>
              <span>المصدر: {boardData.freshness.freshness_label_ar} ({boardData.snapshot.verification_status})</span>
              <span className="mono-ltr">رصد: {boardData.snapshot.observed_at_utc.slice(11, 16)}Z | إدخال: {boardData.snapshot.entered_at_utc.slice(11, 16)}Z</span>
            </div>
          )}
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
            <thead>
              <tr style={{ background: 'var(--bg-surface)', borderBottom: '1px solid var(--border-hairline)', color: 'var(--text-secondary)', textAlign: 'right' }}>
                <th style={{ padding: '6px 10px' }}>#</th>
                <th style={{ padding: '6px 10px' }}>المتسابق</th>
                <th style={{ padding: '6px 10px' }}>الفئة</th>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>النقاط</th>
                <th style={{ padding: '6px 10px', textAlign: 'left' }}>التغير</th>
              </tr>
            </thead>
            <tbody>
              {(boardData?.entries || []).length === 0 ? (
                <tr><td colSpan={5} style={{ padding: '20px', textAlign: 'center', color: 'var(--text-muted)' }}>لا توجد بيانات مسجلة. اضغط "إدخال / تحديث".</td></tr>
              ) : (
                boardData?.entries.map((e) => (
                  <tr key={e.id} style={{ borderBottom: '1px solid var(--border-hairline)' }}>
                    <td className="mono-ltr" style={{ padding: '6px 10px', color: 'var(--gold-highlight)', fontWeight: 700 }}>#{String(e.rank).padStart(2, '0')}</td>
                    <td style={{ padding: '6px 10px', fontWeight: 600 }}>{e.display_name_ar} <span className="mono-ltr" style={{ color: 'var(--text-muted)', fontSize: '11px' }}>@{e.handle}</span></td>
                    <td className="mono-ltr" style={{ padding: '6px 10px', color: 'var(--gold-primary)' }}>{e.league_tier}</td>
                    <td className="mono-ltr" style={{ padding: '6px 10px', textAlign: 'left', fontWeight: 600 }}>{e.score.toLocaleString('en-US')}</td>
                    <td className="mono-ltr" style={{ padding: '6px 10px', textAlign: 'left', fontWeight: 700, color: e.rank_delta === null ? 'var(--text-muted)' : e.rank_delta > 0 ? '#47D18C' : e.rank_delta < 0 ? '#F97066' : 'var(--text-secondary)' }}>
                      {e.rank_delta === null ? 'NEW' : e.rank_delta > 0 ? `+${e.rank_delta}` : e.rank_delta}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
