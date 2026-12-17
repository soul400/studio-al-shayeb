"""Lightweight Windows host RAM/CPU/GPU telemetry for 16GB RAM / 4GB VRAM monitoring."""
import ctypes
import subprocess
from typing import Any

from ..db import utc_now_iso


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def get_host_telemetry() -> dict[str, Any]:
    ram_total_gb = 0.0
    ram_used_gb = 0.0
    ram_pct = 0
    try:
        mem = _MemoryStatusEx()
        mem.dwLength = ctypes.sizeof(_MemoryStatusEx)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
        ram_total_gb = round(mem.ullTotalPhys / (1024**3), 2)
        ram_used_gb = round((mem.ullTotalPhys - mem.ullAvailPhys) / (1024**3), 2)
        ram_pct = int(mem.dwMemoryLoad)
    except Exception:
        pass

    gpu = {"name": "Unavailable", "util_pct": None, "vram_used_mib": None, "vram_total_mib": None}
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=2.0,
        ).strip()
        if out:
            parts = [p.strip() for p in out.splitlines()[0].split(",")]
            gpu = {
                "name": parts[0],
                "util_pct": int(parts[1]),
                "vram_used_mib": int(parts[2]),
                "vram_total_mib": int(parts[3]),
            }
    except Exception:
        pass

    pressure = "NORMAL"
    if ram_pct >= 88 or (gpu["vram_used_mib"] and gpu["vram_total_mib"] and gpu["vram_used_mib"] / gpu["vram_total_mib"] >= 0.85):
        pressure = "CRITICAL"
    elif ram_pct >= 78:
        pressure = "ELEVATED"

    return {
        "ram_total_gb": ram_total_gb,
        "ram_used_gb": ram_used_gb,
        "ram_pct": ram_pct,
        "gpu": gpu,
        "resource_pressure": pressure,
        "captured_at_utc": utc_now_iso(),
    }
