import os
import re
import subprocess
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

from audio_pipeline import process_beat_url
from analyzer import analyze_audio_file

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
WORK_DIR = BASE_DIR / "_tmp"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

for directory in (OUTPUT_DIR, WORK_DIR, TEMPLATES_DIR, STATIC_DIR):
    directory.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Kiri // Beat Studio")
app.mount("/output", StaticFiles(directory=str(OUTPUT_DIR), check_dir=False), name="output")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR), check_dir=False), name="static")


class BeatRequest(BaseModel):
    url: str
    audio_format: str = "wav"     # "wav" или "mp3"
    trim_silence: bool = True
    silence_db: float = -55.0
    headroom_db: float = 0.0      # 0.0, -3.0 или -6.0


def _clean_title_from_file(audio_path: Path) -> str:
    stem = re.sub(r"(_clean(_\d+db)?)$", "", audio_path.stem)
    return stem.replace("_", " ").strip() or "Beat"


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html_file = TEMPLATES_DIR / "index.html"
    if not html_file.exists():
        raise HTTPException(status_code=404, detail="Файл templates/index.html не найден.")
    return HTMLResponse(content=html_file.read_text(encoding="utf-8"))


@app.post("/api/beat")
def process_beat(payload: BeatRequest) -> dict:
    clean_url = payload.url.strip()
    if not clean_url:
        raise HTTPException(status_code=400, detail="Вставь ссылку на YouTube.")

    audio_format = "mp3" if payload.audio_format == "mp3" else "wav"

    try:
        out_path = process_beat_url(
            url=clean_url,
            output_dir=OUTPUT_DIR,
            work_dir=WORK_DIR,
            audio_format=audio_format,
            trim_silence=payload.trim_silence,
            silence_db=payload.silence_db,
            headroom_db=payload.headroom_db,
        )
        analysis = analyze_audio_file(out_path)
        size_mb = round(out_path.stat().st_size / (1024 * 1024), 2)

        return {
            "title": _clean_title_from_file(out_path),
            "filename": out_path.name,
            "audio_url": f"/output/{out_path.name}",
            "format": audio_format.upper(),
            "headroom_db": payload.headroom_db,
            "size_mb": size_mb,
            "duration_sec": analysis["duration_sec"],
            "sample_rate": analysis["sample_rate"],
            "bpm": analysis["bpm"],
            "raw_bpm": analysis["raw_bpm"],
            "doubled_from_half": analysis["doubled_from_half"],
            "key": analysis["key"],
            "runner_up_key": analysis["runner_up_key"],
            "detune_label": analysis["detune_label"],
            "raw_cents": analysis["raw_cents"],
            "has_detune": analysis["has_detune"],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/open-output")
def open_output_folder() -> dict:
    try:
        if os.name == "nt":
            subprocess.Popen(["explorer", str(OUTPUT_DIR)])
        return {"ok": True, "path": str(OUTPUT_DIR)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)