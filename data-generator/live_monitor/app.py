import os
import pathlib

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from redis import Redis

FILE_DIR = pathlib.Path(__file__).parent.resolve()
print(FILE_DIR)
BASE_DIR = FILE_DIR.parent

load_dotenv(BASE_DIR / ".env")

r = Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    db=0,
    decode_responses=True,
    password=os.getenv("REDIS_PASSWORD"),
)

KEYS = [
    "telemetry:cycles_per_second",
    "telemetry:avg_ms_per_cycle",
    "telemetry:avg_ms_publish_to_mosquitto",
    "telemetry:avg_ms_update_cpu",
    "telemetry:avg_publish_rate",
    "telemetry:timestamp",
    "telemetry:cpu_usage",
    "telemetry:mem_usage_mb"
]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000", "http://0.0.0.0:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=FILE_DIR / "static"))
templates = Jinja2Templates(directory=str(FILE_DIR / "templates"))

@app.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.post("/api/update_parameters")
def update_parameters(payload:dict):
    payload = dict(payload)
    with r.pipeline() as pipe:
        for k, v in payload.items():
            r.set(f'simulation:config:{k}', v)
        pipe.execute()
    return {"update": len(payload)}

@app.get("/api/telemetry")
def telemetry():
    values = r.mget(KEYS)
    data = dict(zip([k.split("telemetry:")[1] for k in KEYS], values))

    def to_number(x):
        if x is None:
            return None
        try:
            return int(x) if str(x).isdigit() else float(x)
        except Exception:
            return x

    data = {k: to_number(v) for k, v in data.items()}
    return JSONResponse(data)
