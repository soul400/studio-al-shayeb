'use client';

import React, { useEffect, useState } from 'react';
import { KeyRound, Save, X } from 'lucide-react';
import { apiFetch } from '@/lib/api';

interface SettingsStatus {
  obs_ws_url: string;
  obs_ws_password_set: boolean;
  eulerstream_api_key_set: boolean;
  tiktools_api_key_set: boolean;
  toktikhq_api_key_set: boolean;
}

interface Props {
  open: boolean;
  onClose: () => void;
}

export function SettingsModal({ open, onClose }: Props) {
  const [status, setStatus] = useState<SettingsStatus | null>(null);
  const [obsUrl, setObsUrl] = useState('ws://127.0.0.1:4455');
  const [obsPass, setObsPass] = useState('');
  const [eulerKey, setEulerKey] = useState('');
  const [tikKey, setTikKey] = useState('');
  const [toktikHqKey, setToktikHqKey] = useState('');
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');

  useEffect(() => {
    if (!open) return;
    setSavedMsg('');
    apiFetch<SettingsStatus>('/api/settings')
      .then((s) => {
        setStatus(s);
        if (s.obs_ws_url) setObsUrl(s.obs_ws_url);
      })
      .catch(() => {});
  }, [open]);

  if (!open) return null;

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setSavedMsg('');
    try {
      const next = await apiFetch<SettingsStatus>('/api/settings', {
        method: 'PUT',
        body: JSON.stringify({
          obs_ws_url: obsUrl,
          obs_ws_password: obsPass || undefined,
          eulerstream_api_key: eulerKey || undefined,
          tiktools_api_key: tikKey || undefined,
          toktikhq_api_key: toktikHqKey || undefined,
        }),
      });
      setStatus(next);
      setObsPass('');
      setEulerKey('');
      setTikKey('');
      setToktikHqKey('');
      setSavedMsg('تم الحفظ محلياً بنجاح');
    } catch (err) {
      setSavedMsg(err instanceof Error ? err.message : 'فشل الحفظ');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(0, 0, 0, 0.72)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 50,
      }}
    >
      <div
        style={{
          width: '480px',
          background: 'var(--bg-surface)',
          border: '1px solid var(--gold-muted)',
          borderTop: '3px solid var(--gold-primary)',
          padding: '16px 18px',
          display: 'flex',
          flexDirection: 'column',
          gap: '12px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-hairline)', paddingBottom: '8px' }}>
          <span style={{ fontSize: '14px', fontWeight: 700, color: 'var(--gold-highlight)', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <KeyRound size={15} /> إعدادات المفاتيح والاتصال المحلي
          </span>
          <button type="button" className="btn-mcr" onClick={onClose} style={{ padding: '4px 6px' }}>
            <X size={14} />
          </button>
        </div>

        <form onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '12px' }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
              <span>رابط OBS WebSocket</span>
            </div>
            <input className="input-mcr mono-ltr" style={{ width: '100%' }} value={obsUrl} onChange={(e) => setObsUrl(e.target.value)} placeholder="ws://127.0.0.1:4455" />
          </div>

          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
              <span>كلمة مرور OBS WebSocket</span>
              <span style={{ fontSize: '11px', color: status?.obs_ws_password_set ? '#47D18C' : 'var(--text-muted)' }}>
                {status?.obs_ws_password_set ? 'محفوظة' : 'غير مضبوطة'}
              </span>
            </div>
            <input type="password" className="input-mcr mono-ltr" style={{ width: '100%' }} value={obsPass} onChange={(e) => setObsPass(e.target.value)} placeholder="اتركه فارغاً للإبقاء على المحفوظ" />
          </div>

          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
              <span>مفتاح EulerStream API</span>
              <span style={{ fontSize: '11px', color: status?.eulerstream_api_key_set ? '#47D18C' : 'var(--text-muted)' }}>
                {status?.eulerstream_api_key_set ? 'محفوظ' : 'غير مضبوط'}
              </span>
            </div>
            <input type="password" className="input-mcr mono-ltr" style={{ width: '100%' }} value={eulerKey} onChange={(e) => setEulerKey(e.target.value)} placeholder="الصق مفتاح EulerStream هنا" />
          </div>

          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
              <span>مفتاح TikTools API</span>
              <span style={{ fontSize: '11px', color: status?.tiktools_api_key_set ? '#47D18C' : 'var(--text-muted)' }}>
                {status?.tiktools_api_key_set ? 'محفوظ' : 'غير مضبوط'}
              </span>
            </div>
            <input type="password" className="input-mcr mono-ltr" style={{ width: '100%' }} value={tikKey} onChange={(e) => setTikKey(e.target.value)} placeholder="الصق مفتاح TikTools هنا" />
          </div>

          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
              <span>مفتاح TokTik HQ API (Bearer)</span>
              <span style={{ fontSize: '11px', color: status?.toktikhq_api_key_set ? '#47D18C' : 'var(--text-muted)' }}>
                {status?.toktikhq_api_key_set ? 'محفوظ' : 'غير مضبوط'}
              </span>
            </div>
            <input type="password" className="input-mcr mono-ltr" style={{ width: '100%' }} value={toktikHqKey} onChange={(e) => setToktikHqKey(e.target.value)} placeholder="الصق مفتاح TokTik HQ هنا" />
          </div>

          {savedMsg && (
            <div style={{ fontSize: '11px', color: '#47D18C', background: 'rgba(18,183,106,0.1)', padding: '6px 8px', border: '1px solid var(--tally-preview)' }}>
              {savedMsg}
            </div>
          )}

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '4px' }}>
            <button type="button" className="btn-mcr" onClick={onClose}>إغلاق</button>
            <button type="submit" className="btn-mcr btn-gold" disabled={saving}>
              <Save size={13} />
              {saving ? 'جاري الحفظ...' : 'حفظ الإعدادات'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
