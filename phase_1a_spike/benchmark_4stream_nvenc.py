"""
TEMPORARY PHASE 1A VALIDATION SCRIPT — NOT PRODUCTION CODE.
Runs a 10-second synthetic 4-stream decode + 1080p30 NVENC composite benchmark
using ffmpeg testsrc2 (no external/unauthorized streams) and samples CPU, RAM, GPU, VRAM.
"""
import subprocess
import time
import json
from datetime import datetime, timezone

def sample_gpu():
    out = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=utilization.gpu,utilization.memory,memory.used,memory.total", "--format=csv,noheader,nounits"],
        text=True
    ).strip()
    parts = [p.strip() for p in out.split(",")]
    return {
        "gpu_util_pct": int(parts[0]),
        "mem_util_pct": int(parts[1]),
        "vram_used_mib": int(parts[2]),
        "vram_total_mib": int(parts[3]),
    }

def sample_cpu_ram():
    ps = (
        "$os = Get-CimInstance Win32_OperatingSystem; "
        "$cpu = (Get-CimInstance Win32_Processor).LoadPercentage; "
        "$used = [math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory)/1MB, 2); "
        "Write-Output \"$cpu,$used\""
    )
    out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True).strip()
    cpu_pct, ram_used_gb = out.split(",")
    return {"cpu_load_pct": int(cpu_pct), "ram_used_gb": float(ram_used_gb)}

baseline = {"gpu": sample_gpu(), "sys": sample_cpu_ram()}

# 4x 720p30 synthetic H.264 streams -> 2x2 1920x1080@30fps NVENC composite (null output)
cmd = [
    "ffmpeg", "-hide_banner", "-y",
    "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=10",
    "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=10",
    "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=10",
    "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=10",
    "-filter_complex",
    "[0:v]scale=960:540[v0];[1:v]scale=960:540[v1];[2:v]scale=960:540[v2];[3:v]scale=960:540[v3];"
    "[v0][v1]hstack=inputs=2[top];[v2][v3]hstack=inputs=2[bot];[top][bot]vstack=inputs=2[out]",
    "-map", "[out]", "-c:v", "h264_nvenc", "-preset", "p4", "-r", "30", "-f", "null", "-"
]

t0 = time.time()
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
samples = []
while proc.poll() is None:
    try:
        samples.append({"t_sec": round(time.time() - t0, 1), "gpu": sample_gpu(), "sys": sample_cpu_ram()})
    except Exception:
        pass
    time.sleep(2.0)

_, stderr = proc.communicate()
elapsed = round(time.time() - t0, 2)

result = {
    "tested_at_utc": datetime.now(timezone.utc).isoformat(),
    "returncode": proc.returncode,
    "elapsed_sec": elapsed,
    "baseline": baseline,
    "samples": samples,
    "ffmpeg_tail": stderr.strip().splitlines()[-4:] if stderr else []
}
print(json.dumps(result, indent=2))
