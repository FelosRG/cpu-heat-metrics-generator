from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

import os
import pathlib
from redis import Redis
from dotenv import load_dotenv

FILE_DIR = pathlib.Path(__file__).resolve().parent
BASE_DIR = FILE_DIR.resolve().parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# Establish connection to Redis
r = Redis(
    host=os.getenv("REDIS_HOST","localhost"),
    port=int(os.getenv("REDIS_PORT")),
    db=0,
    decode_responses=True,
    password=os.getenv("REDIS_PASSWORD")
)

KEYS = [
    "telemetry:cycles_per_second",
    "telemetry:avg_ms_per_cycle",
    "telemetry:avg_ms_publish_to_mosquitto",
    "telemetry:avg_ms_update_cpu",
]

app = FastAPI()

@app.get("/", response_class=HTMLResponse)
def dashboard():
    # Simple page that polls /api/telemetry every 1 second
    return """
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Telemetry Dashboard</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 24px; }
    .grid { display: grid; grid-template-columns: 1fr; gap: 12px; max-width: 520px; }
    .card { border: 1px solid #ddd; border-radius: 10px; padding: 12px 14px; }
    .label { color: #555; font-size: 14px; }
    .value { font-size: 28px; font-weight: 700; margin-top: 4px; }
    .ts { margin-top: 16px; color: #666; font-size: 12px; }
  </style>
</head>
<body>
  <h1>Telemetry</h1>
  <div class="grid">
    <div class="card"><div class="label">Cycles / second</div><div class="value" id="cycles_per_second">—</div></div>
    <div class="card"><div class="label">Avg ms / cycle</div><div class="value" id="avg_ms_per_cycle">—</div></div>
    <div class="card"><div class="label">Avg ms publish → mosquitto</div><div class="value" id="avg_ms_publish_to_mosquitto">—</div></div>
    <div class="card"><div class="label">Avg ms update CPU</div><div class="value" id="avg_ms_update_cpu">—</div></div>
  </div>
  <div class="ts" id="updated">Updated: —</div>

<script>
  async function refresh() {
    try {
      const res = await fetch("/api/telemetry", { cache: "no-store" });
      const data = await res.json();

      document.getElementById("cycles_per_second").textContent = data.cycles_per_second ?? "—";
      document.getElementById("avg_ms_per_cycle").textContent = data.avg_ms_per_cycle ?? "—";
      document.getElementById("avg_ms_publish_to_mosquitto").textContent = data.avg_ms_publish_to_mosquitto ?? "—";
      document.getElementById("avg_ms_update_cpu").textContent = data.avg_ms_update_cpu ?? "—";

      document.getElementById("updated").textContent = "Updated: " + new Date().toLocaleTimeString();
    } catch (e) {
      document.getElementById("updated").textContent = "Updated: ERROR (check server/redis)";
    }
  }

  refresh();
  setInterval(refresh, 1000);
</script>
</body>
</html>
"""

@app.get("/api/telemetry")
def telemetry():
    # mget is fast (single round trip)
    values = r.mget(KEYS)
    data = dict(zip([k.split("telemetry:")[1] for k in KEYS], values))

    # Optional: cast numbers if present
    def to_number(x):
        if x is None:
            return None
        try:
            return int(x) if str(x).isdigit() else float(x)
        except Exception:
            return x

    data = {k: to_number(v) for k, v in data.items()}
    return JSONResponse(data)