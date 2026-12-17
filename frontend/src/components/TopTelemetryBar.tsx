'use client';

import React, { useEffect, useState } from 'react';
import { Cpu, Radio, Settings, ShieldAlert } from 'lucide-react';
import type { ObsState, TelemetryData } from '@/lib/api';

interface Props {
  obs: ObsState;
  telemetry: TelemetryData | null;
  freshnessLabel: string;
  freshnessStale: boolean;
  providerLabel: string;
  providerSimulated: boolean;
  onEmergency: () => void;
  onOpenSettings: () => void;
}

export function TopTelemetryBar({
  obs,
  telemetry,
  freshnessLabel,
  freshnessStale,
  providerLabel,
  providerSimulated,
  onEmergency,
  onOpenSettings,
}: Props) {
  const [clock, setClock] = useState('--:--:--');

  useEffect(() => {
    const tick = () => {
      const now = new Date();
      setClock(now.toTimeString().slice(0, 8));
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  const pressureColor =
    telemetry?.resource_pressure === 'CRITICAL'
      ? '#D92D20'
      : telemetry?.resource_pressure === 'ELEVATED'
        ? '#F79009'
        : '#12B76A';

  return (
    <header className="mcr-topbar">
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span
            style={{
              width: '8px',
              height: '20px',
              background: 'var(--gold-primary)',
              display: 'inline-block',
            }}
          />
          <span style={{ fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>
            ستديو الشايب
          </span>
          <span className="mono-ltr" style={{ fontSize: '11px', color: 'var(--gold-primary)', fontWeight: 700 }}>
            STUDIO AL-SHAYEB
          </span>
        </div>

        <div style={{ height: '18px', width: '1px', background: 'var(--border-hairline)' }} />

        <span
          className="badge-mcr"
          style={{
            borderColor: obs.connected ? 'var(--tally-preview)' : 'var(--status-offline)',
            color: obs.connected ? '#47D18C' : 'var(--text-secondary)',
          }}
        >
          <Radio size={12} />
          {obs.connected ? `OBS متصل (${obs.obs_version || 'v5'})` : 'OBS غير متصل'}
        </span>

        <span
          className="badge-mcr"
          style={{
            borderColor: freshnessStale ? 'var(--status-stale)' : 'var(--gold-muted)',
            color: freshnessStale ? '#FDB022' : 'var(--gold-highlight)',
          }}
        >
          التصنيف: {freshnessLabel}
        </span>

        <span
          className="badge-mcr"
          style={{
            borderColor: providerSimulated ? 'var(--status-stale)' : 'var(--border-hairline)',
            color: providerSimulated ? '#FDB022' : 'var(--text-secondary)',
          }}
        >
          الأحداث: {providerLabel}
        </span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        {telemetry && (
          <div
            className="badge-mcr mono-ltr"
            style={{ borderColor: pressureColor, color: 'var(--text-secondary)', gap: '8px' }}
          >
            <Cpu size={12} color={pressureColor} />
            <span>RAM {telemetry.ram_used_gb}/{telemetry.ram_total_gb}G ({telemetry.ram_pct}%)</span>
            {telemetry.gpu.vram_used_mib !== null && (
              <span>VRAM {telemetry.gpu.vram_used_mib}/{telemetry.gpu.vram_total_mib}M</span>
            )}
          </div>
        )}

        <div
          className="mono-ltr"
          style={{
            fontSize: '14px',
            fontWeight: 700,
            color: 'var(--gold-highlight)',
            padding: '2px 8px',
            border: '1px solid var(--border-hairline)',
            background: 'var(--bg-canvas)',
          }}
        >
          {clock}
        </div>

        <button
          type="button"
          className="btn-mcr"
          onClick={onOpenSettings}
          title="إعدادات مفاتيح API وOBS"
        >
          <Settings size={14} />
          الإعدادات
        </button>

        <button
          type="button"
          className="btn-mcr btn-program"
          onClick={onEmergency}
          title="قطع فوري لمشهد الطوارئ وكتم الصوت"
        >
          <ShieldAlert size={14} />
          {obs.emergency_active ? 'طوارئ نشطة' : 'مشهد الطوارئ'}
        </button>
      </div>
    </header>
  );
}
