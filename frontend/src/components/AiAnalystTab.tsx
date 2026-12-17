'use client';

import React, { useState } from 'react';
import { Check, Sparkles, Tv } from 'lucide-react';
import { apiFetch, type AnalystAlert } from '@/lib/api';

interface Props {
  alerts: AnalystAlert[];
  onRefresh: () => void;
}

export function AiAnalystTab({ alerts, onRefresh }: Props) {
  const [busy, setBusy] = useState(false);
  const [ollamaText, setOllamaText] = useState('');

  async function runAnalysis() {
    setBusy(true);
    try {
      const res = await apiFetch<{ generated: AnalystAlert[]; ollama: { summary_ar: string; message: string } }>('/api/analyst/analyze', {
        method: 'POST',
      });
      setOllamaText(res.ollama?.summary_ar || res.ollama?.message || '');
      onRefresh();
    } finally {
      setBusy(false);
    }
  }

  async function ackAlert(id: number) {
    await apiFetch(`/api/analyst/alerts/${id}/ack`, { method: 'POST' });
    onRefresh();
  }

  async function pushToTicker(text: string) {
    await apiFetch('/api/overlays/ticker', {
      method: 'PUT',
      body: JSON.stringify({ visible: true, payload: { items: [text] } }),
    });
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '7px 12px', background: 'var(--bg-surface)', borderBottom: '1px solid var(--border-hairline)' }}>
        <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--gold-primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Sparkles size={14} /> المحلل الذكي — تحليل البيانات المخزنة فقط
        </span>
        <button type="button" className="btn-mcr btn-gold" disabled={busy} onClick={runAnalysis}>
          {busy ? 'جاري التحليل...' : 'توليد قراءة تحليلية'}
        </button>
      </div>

      <div className="scroll-thin" style={{ padding: '8px 12px', display: 'flex', flexDirection: 'column', gap: '7px', flex: 1 }}>
        {ollamaText && (
          <div style={{ background: 'var(--bg-surface)', border: '1px solid var(--gold-muted)', padding: '7px 10px', fontSize: '12px' }}>
            <strong style={{ color: 'var(--gold-highlight)' }}>Ollama: </strong>{ollamaText}
          </div>
        )}

        {alerts.length === 0 ? (
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', textAlign: 'center', padding: '20px' }}>
            لا توجد تنبيهات. أدخل بيانات التصنيف ثم اضغط "توليد قراءة تحليلية".
          </div>
        ) : (
          alerts.map((a) => {
            const borderCol = a.severity === 'HIGHLIGHT' ? 'var(--gold-primary)' : a.severity === 'WARNING' ? 'var(--status-stale)' : 'var(--border-hairline)';
            return (
              <div key={a.id} style={{ background: 'var(--bg-surface)', border: '1px solid var(--border-hairline)', borderRight: `3px solid ${borderCol}`, padding: '7px 10px', opacity: a.acknowledged ? 0.6 : 1 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', fontWeight: 700 }}>
                  <span>{a.headline_ar}</span>
                  <span className="mono-ltr" style={{ fontSize: '10px', color: 'var(--text-muted)' }}>{a.evidence_ref || a.source_origin} | {a.created_at_utc.slice(11, 16)}Z</span>
                </div>
                <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginTop: '3px' }}>{a.body_ar}</div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '5px' }}>
                  <span style={{ fontSize: '11px', color: 'var(--gold-highlight)' }}>
                    {a.commentary_ar ? `تعليق: «${a.commentary_ar}»` : ''}
                  </span>
                  <div style={{ display: 'flex', gap: '4px' }}>
                    {a.commentary_ar && (
                      <button type="button" className="btn-mcr" style={{ padding: '2px 6px', fontSize: '10px' }} onClick={() => pushToTicker(a.commentary_ar)}>
                        <Tv size={10} /> شريط الأخبار
                      </button>
                    )}
                    {!a.acknowledged && (
                      <button type="button" className="btn-mcr" style={{ padding: '2px 6px', fontSize: '10px' }} onClick={() => ackAlert(a.id)}>
                        <Check size={10} /> اعتماد
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
