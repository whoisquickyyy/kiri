import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
import yt_dlp


ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m")


def strip_ansi(text: str) -> str:
    """Удаляет ANSI-коды подсветки терминала из текста ошибок."""
    return ANSI_ESCAPE_RE.sub("", text).strip()


def safe_filename(title: str) -> str:
    """Делает название безопасным для файловой системы Windows."""
    cleaned = re.sub(r'[\\/:*?"<>|]+', "", title).strip()
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned[:85] or "beat"


def run_ffmpeg(args: list[str]) -> None:
    """Запускает ffmpeg и выбрасывает понятную ошибку при сбое."""
    process = subprocess.run(
        ["ffmpeg", "-y", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if process.returncode != 0:
        err_text = strip_ansi(process.stderr[-600:])
        raise RuntimeError(f"FFmpeg завершился с ошибкой:\n{err_text}")


def _try_download(
    url: str,
    job_dir: Path,
    player_clients: list[str] | None = None,
    fmt: str = "bestaudio/best",
    cookies_file: Path | None = None,
    cookies_browser: str | None = None,
) -> tuple[str, Path]:
    """Одна попытка скачать аудио через yt-dlp с заданным клиентом, форматом и cookies."""
    for old_file in job_dir.glob("raw.*"):
        old_file.unlink(missing_ok=True)

    extractor_args: dict = {}
    if player_clients:
        extractor_args["youtube"] = {
            "player_client": player_clients,
        }

    ydl_opts: dict = {
        "format": fmt,
        "outtmpl": str(job_dir / "raw.%(ext)s"),
        "noplaylist": True,
        "source_address": "0.0.0.0",
        "retries": 5,
        "fragment_retries": 5,
        "concurrent_fragment_downloads": 1,
        "sleep_interval_requests": 1.0,
        "quiet": True,
        "no_warnings": True,
    }

    if extractor_args:
        ydl_opts["extractor_args"] = extractor_args

    if cookies_file and cookies_file.exists():
        ydl_opts["cookiefile"] = str(cookies_file)
    elif cookies_browser:
        ydl_opts["cookiesfrombrowser"] = (cookies_browser,)

    title = "YouTube_Beat"
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        if isinstance(info, dict) and info.get("title"):
            title = str(info["title"])

    raw_file = next((p for p in job_dir.iterdir() if p.name.startswith("raw.")), None)
    if not raw_file or not raw_file.exists():
        raise RuntimeError("Не удалось найти скачанный аудиофайл во временной папке.")

    return title, raw_file


def download_audio(
    url: str,
    job_dir: Path,
    cookies_file: Path | None = None,
    cookies_browser: str | None = None,
) -> tuple[str, Path]:
    """
    Скачивает лучшую аудиодорожку с YouTube, перебирая клиентов, форматы
    и при необходимости используя cookies_file или cookies_browser.
    """
    job_dir.mkdir(parents=True, exist_ok=True)

    attempts: list[tuple[list[str] | None, str]] = [
        (["web", "mweb"], "bestaudio/best"),
        (["android", "web"], "bestaudio/best"),
        (["web_safari", "mweb"], "bestaudio/best"),
        (None, "bestaudio/best"),
        (["web", "mweb"], "bestaudio*/best/bestvideo*+bestaudio/best"),
        (["android", "web"], "best"),
    ]

    last_error: Exception | None = None
    for idx, (clients, fmt) in enumerate(attempts):
        if idx > 0:
            time.sleep(1.5)
        try:
            return _try_download(
                url=url,
                job_dir=job_dir,
                player_clients=clients,
                fmt=fmt,
                cookies_file=cookies_file,
                cookies_browser=cookies_browser,
            )
        except Exception as exc:
            last_error = exc
            msg = strip_ansi(str(exc))
            retryable_markers = (
                "HTTP Error 503",
                "Service Unavailable",
                "Requested format is not available",
                "The page needs to be reloaded",
                "10054",
                "UNPLAYABLE",
                "new_player_ytcfg",
                "Sign in to confirm",
            )
            if not any(marker in msg for marker in retryable_markers):
                raise RuntimeError(msg) from exc

    raise RuntimeError(strip_ansi(str(last_error)) if last_error else "Ошибка скачивания.")


def render_beat_audio(
    src_file: Path,
    dst_file: Path,
    audio_format: str = "wav",
    trim_silence: bool = True,
    silence_db: float = -55.0,
    headroom_db: float = 0.0,
) -> None:
    """
    Обрабатывает скачанный файл через FFmpeg:
    - режет тишину в начале и конце при включённом trim_silence;
    - применяет запас громкости (headroom_db, например -6.0 или -3.0);
    - сохраняет в WAV (24-bit PCM, 44.1 kHz, stereo) или MP3 (320 kbps).
    """
    dst_file.parent.mkdir(parents=True, exist_ok=True)
    filters: list[str] = []

    if trim_silence:
        safe_db = max(-80.0, min(-15.0, float(silence_db)))
        db_str = f"{safe_db:g}dB"
        filters.extend([
            f"silenceremove=start_periods=1:start_silence=0.15:start_threshold={db_str}",
            "areverse",
            f"silenceremove=start_periods=1:start_silence=0.25:start_threshold={db_str}",
            "areverse",
        ])

    safe_headroom = max(-18.0, min(0.0, float(headroom_db)))
    if safe_headroom < 0.0:
        filters.append(f"volume={safe_headroom:g}dB")

    cmd: list[str] = ["-i", str(src_file)]
    if filters:
        cmd.extend(["-af", ",".join(filters)])

    cmd.extend(["-ar", "44100", "-ac", "2"])

    if audio_format == "mp3":
        cmd.extend(["-c:a", "libmp3lame", "-b:a", "320k", str(dst_file)])
    else:
        cmd.extend(["-c:a", "pcm_s24le", str(dst_file)])

    run_ffmpeg(cmd)


def process_beat_url(
    url: str,
    output_dir: Path,
    work_dir: Path,
    audio_format: str = "wav",
    trim_silence: bool = True,
    silence_db: float = -55.0,
    headroom_db: float = 0.0,
    cookies_file: Path | None = None,
    cookies_browser: str | None = None,
) -> Path:
    """Полный цикл: скачать -> почистить/подготовить бит -> сохранить в output -> убрать _tmp."""
    fmt = "mp3" if audio_format == "mp3" else "wav"
    job_dir = work_dir / uuid.uuid4().hex[:8]
    try:
        print("[1/3] Скачиваю аудио через yt-dlp...")
        title, raw_file = download_audio(
            url=url,
            job_dir=job_dir,
            cookies_file=cookies_file,
            cookies_browser=cookies_browser,
        )
        print(f"      Название: {title}")
        print(f"      Исходник: {raw_file.name}")

        suffix_tag = "_clean"
        if headroom_db < 0:
            suffix_tag += f"_{abs(int(round(headroom_db)))}db"

        out_name = f"{safe_filename(title)}{suffix_tag}.{fmt}"
        out_path = output_dir / out_name

        print(f"[2/3] Обрабатываю через ffmpeg ({fmt.upper()})...")
        render_beat_audio(
            src_file=raw_file,
            dst_file=out_path,
            audio_format=fmt,
            trim_silence=trim_silence,
            silence_db=silence_db,
            headroom_db=headroom_db,
        )

        print(f"[3/3] Готово! Файл сохранён: {out_path}")
        return out_path
    finally:
        shutil.rmtree(job_dir, ignore_errors=True)


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    default_cookies = base_dir / "cookies.txt"
    test_url = input("Вставь ссылку на YouTube: ").strip()
    if test_url:
        result = process_beat_url(
            url=test_url,
            output_dir=base_dir / "output",
            work_dir=base_dir / "_tmp",
            audio_format="wav",
            trim_silence=True,
            silence_db=-55.0,
            headroom_db=-3.0,
            cookies_file=default_cookies if default_cookies.exists() else None,
        )
        print("Размер (МБ):", round(result.stat().st_size / (1024 * 1024), 2))