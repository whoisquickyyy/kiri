from pathlib import Path
import numpy as np
import librosa


MAJOR_PROFILE = np.array(
    [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88],
    dtype=np.float64,
)
MINOR_PROFILE = np.array(
    [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17],
    dtype=np.float64,
)

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def _normalize(vec: np.ndarray) -> np.ndarray:
    """Нормирует вектор по длине для корректного расчёта косинусного сходства."""
    norm = float(np.linalg.norm(vec))
    if norm == 0.0 or np.isnan(norm):
        return vec
    return vec / norm


def estimate_bpm(y: np.ndarray, sr: int) -> dict:
    """Оценивает BPM бита и проверяет возможный половинный темп."""
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    raw_val = float(np.atleast_1d(tempo)[0]) if tempo is not None else 120.0
    if raw_val <= 0.0 or np.isnan(raw_val):
        raw_val = 120.0

    raw_bpm = int(round(raw_val))
    doubled = False
    adjusted_bpm = raw_bpm

    if adjusted_bpm < 85:
        adjusted_bpm *= 2
        doubled = True

    return {
        "bpm": adjusted_bpm,
        "raw_bpm": raw_bpm,
        "doubled_from_half": doubled,
    }


def estimate_key(y: np.ndarray, sr: int) -> dict:
    """Определяет тональность через chroma_cqt и профили Krumhansl-Schmuckler."""
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    chroma_mean = _normalize(np.mean(chroma, axis=1))

    best_score = -1e9
    best_key = "C maj"
    second_score = -1e9
    second_key = "A min"

    for semitone_shift in range(12):
        maj_shifted = _normalize(np.roll(MAJOR_PROFILE, semitone_shift))
        min_shifted = _normalize(np.roll(MINOR_PROFILE, semitone_shift))

        maj_score = float(np.dot(chroma_mean, maj_shifted))
        min_score = float(np.dot(chroma_mean, min_shifted))

        for score, label in (
            (maj_score, f"{NOTE_NAMES[semitone_shift]} maj"),
            (min_score, f"{NOTE_NAMES[semitone_shift]} min"),
        ):
            if score > best_score:
                second_score = best_score
                second_key = best_key
                best_score = score
                best_key = label
            elif score > second_score:
                second_score = score
                second_key = label

    return {
        "key": best_key,
        "runner_up_key": second_key,
        "score": round(best_score, 4),
    }


def estimate_detune(y: np.ndarray, sr: int, threshold_cents: int = 8) -> dict:
    """Оценивает отклонение строя от A4 = 440 Hz в центах и Герцах."""
    tuning_semitones = float(librosa.estimate_tuning(y=y, sr=sr))
    if np.isnan(tuning_semitones):
        tuning_semitones = 0.0

    raw_cents = int(round(tuning_semitones * 100.0))
    has_detune = abs(raw_cents) > threshold_cents
    effective_cents = raw_cents if has_detune else 0
    a4_hz = round(440.0 * (2.0 ** (effective_cents / 1200.0)), 1)

    if has_detune:
        sign = "+" if effective_cents > 0 else ""
        label = f"{sign}{effective_cents}c ({a4_hz} Hz)"
    else:
        label = "440 Hz"

    return {
        "cents": effective_cents,
        "raw_cents": raw_cents,
        "hz": a4_hz,
        "has_detune": has_detune,
        "label": label,
    }


def analyze_audio_file(audio_path: Path) -> dict:
    """Загружает аудиофайл (WAV / MP3) и возвращает BPM, тональность и детюн."""
    if not audio_path.exists():
        raise FileNotFoundError(f"Файл не найден: {audio_path}")

    y, sr = librosa.load(str(audio_path), sr=None, mono=True)
    duration_sec = round(float(librosa.get_duration(y=y, sr=sr)), 2)

    bpm_info = estimate_bpm(y, sr)
    key_info = estimate_key(y, sr)
    detune_info = estimate_detune(y, sr)

    return {
        "file": audio_path.name,
        "duration_sec": duration_sec,
        "sample_rate": int(sr),
        "bpm": bpm_info["bpm"],
        "raw_bpm": bpm_info["raw_bpm"],
        "doubled_from_half": bpm_info["doubled_from_half"],
        "key": key_info["key"],
        "runner_up_key": key_info["runner_up_key"],
        "cents": detune_info["cents"],
        "raw_cents": detune_info["raw_cents"],
        "hz": detune_info["hz"],
        "has_detune": detune_info["has_detune"],
        "detune_label": detune_info["label"],
    }


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    output_dir = base_dir / "output"
    files = sorted([*output_dir.glob("*.wav"), *output_dir.glob("*.mp3")])
    if not files:
        print("В output/ нет аудиофайлов.")
    else:
        for i, f in enumerate(files, start=1):
            print(f"  {i}. {f.name}")
        pick = input("\nНомер файла (Enter = 1): ").strip()
        idx = int(pick) - 1 if pick.isdigit() and 1 <= int(pick) <= len(files) else 0
        res = analyze_audio_file(files[idx])
        print(f"BPM: {res['bpm']} | Key: {res['key']} | Detune: {res['detune_label']}")