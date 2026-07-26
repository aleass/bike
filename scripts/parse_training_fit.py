from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from fitparse import FitFile


ROOT = Path(__file__).resolve().parents[1]
FIT_DIR = ROOT / "bike_inside"
OUTPUT = ROOT / "training_data" / "fit_analysis.json"


def message_dict(message):
    return {field.name: field.value for field in message}


def load_records(path: Path) -> tuple[dict, pd.DataFrame]:
    fit = FitFile(str(path))
    session_messages = list(fit.get_messages("session"))
    session = message_dict(session_messages[0]) if session_messages else {}

    rows = []
    for message in fit.get_messages("record"):
        data = message_dict(message)
        if data.get("power") is None:
            continue
        rows.append(
            {
                "timestamp": data.get("timestamp"),
                "power_w": data.get("power"),
                "heart_rate_bpm": data.get("heart_rate"),
                "cadence_rpm": data.get("cadence"),
                "speed_mps": data.get("speed"),
            }
        )

    frame = pd.DataFrame(rows)
    for column in ("power_w", "heart_rate_bpm", "cadence_rpm", "speed_mps"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame[column] = frame[column].interpolate().ffill().bfill()
    frame["record_second"] = np.arange(len(frame))
    return session, frame


def normalized_power(power: pd.Series) -> float | None:
    rolling = power.rolling(30, min_periods=30).mean().dropna()
    if rolling.empty:
        return None
    return float(np.mean(rolling**4) ** 0.25)


def metrics(frame: pd.DataFrame) -> dict:
    if frame.empty:
        return {}
    np_w = normalized_power(frame["power_w"])
    return {
        "duration_s": int(len(frame)),
        "avg_power_w": round(float(frame["power_w"].mean()), 1),
        "np_w": round(np_w, 1) if np_w is not None else None,
        "avg_hr_bpm": round(float(frame["heart_rate_bpm"].mean()), 1),
        "max_hr_bpm": int(frame["heart_rate_bpm"].max()),
        "avg_cadence_rpm": round(float(frame["cadence_rpm"].mean()), 1),
        "max_cadence_rpm": int(frame["cadence_rpm"].max()),
    }


def find_work_intervals(frame: pd.DataFrame) -> list[tuple[int, int]]:
    smoothed = frame["power_w"].rolling(30, center=True, min_periods=1).mean()
    condition = (smoothed > 120).to_numpy()

    index = 0
    while index < len(condition):
        if condition[index]:
            index += 1
            continue
        end = index
        while end < len(condition) and not condition[end]:
            end += 1
        if index > 0 and end < len(condition) and end - index <= 15:
            condition[index:end] = True
        index = end

    segments = []
    index = 0
    while index < len(condition):
        if not condition[index]:
            index += 1
            continue
        end = index
        while end < len(condition) and condition[end]:
            end += 1
        if end - index >= 600:
            segments.append((index, end))
        index = end
    return segments


def interval_analysis(frame: pd.DataFrame) -> dict:
    intervals = []
    for number, (start, end) in enumerate(find_work_intervals(frame), start=1):
        segment = frame.iloc[start:end]
        item = metrics(segment)
        item.update(
            {
                "interval_no": number,
                "start_min": round(start / 60, 2),
                "end_min": round(end / 60, 2),
                "last_5m_power_w": round(float(segment.iloc[-300:]["power_w"].mean()), 1),
                "last_5m_hr_bpm": round(float(segment.iloc[-300:]["heart_rate_bpm"].mean()), 1),
                "last_5m_cadence_rpm": round(
                    float(segment.iloc[-300:]["cadence_rpm"].mean()), 1
                ),
            }
        )
        intervals.append(item)
    return {"work_intervals": intervals}


def lsd_analysis(frame: pd.DataFrame, valid_from_min: int = 20) -> dict:
    valid_start = min(valid_from_min * 60, len(frame))
    valid = frame.iloc[valid_start:].copy()
    half_size = len(valid) // 2
    first = valid.iloc[:half_size]
    second = valid.iloc[-half_size:]

    first_metrics = metrics(first)
    second_metrics = metrics(second)
    ae_first = first_metrics["avg_power_w"] / first_metrics["avg_hr_bpm"]
    ae_second = second_metrics["avg_power_w"] / second_metrics["avg_hr_bpm"]
    decoupling = (ae_first / ae_second - 1) * 100

    blocks = []
    for start in range(0, len(frame), 1800):
        block = frame.iloc[start : min(start + 1800, len(frame))]
        item = metrics(block)
        item.update(
            {
                "block_no": start // 1800 + 1,
                "start_min": round(start / 60, 1),
                "end_min": round((start + len(block)) / 60, 1),
                "seconds_hr_ge_150": int((block["heart_rate_bpm"] >= 150).sum()),
            }
        )
        blocks.append(item)

    # Flag abrupt HR changes that are not supported by simultaneous power/cadence changes.
    hr_delta = frame["heart_rate_bpm"] - frame["heart_rate_bpm"].shift(30)
    power_delta = (frame["power_w"] - frame["power_w"].shift(30)).abs()
    cadence_delta = (frame["cadence_rpm"] - frame["cadence_rpm"].shift(30)).abs()
    artifact_mask = (
        (hr_delta.abs() >= 25)
        & (power_delta <= 20)
        & (cadence_delta <= 10)
        & frame["power_w"].between(90, 120)
        & frame["cadence_rpm"].between(70, 95)
    )
    artifact_seconds = int(artifact_mask.sum())
    artifact_last_min = (
        round(float(frame.loc[artifact_mask, "record_second"].max()) / 60, 2)
        if artifact_seconds
        else None
    )

    return {
        "hr_valid_from_min": valid_from_min,
        "valid_segment": metrics(valid),
        "first_half": first_metrics,
        "second_half": second_metrics,
        "power_hr_decoupling_pct": round(decoupling, 2),
        "artifact_suspect_seconds": artifact_seconds,
        "artifact_last_seen_min": artifact_last_min,
        "blocks_30m": blocks,
    }


def ftp_test_analysis(frame: pd.DataFrame) -> dict:
    window = 1200
    rolling = frame["power_w"].rolling(window).mean()
    end = int(rolling.idxmax())
    start = end - window + 1
    test = frame.iloc[start : end + 1].reset_index(drop=True)

    blocks = []
    for block_no in range(4):
        block = test.iloc[block_no * 300 : (block_no + 1) * 300]
        item = metrics(block)
        item.update(
            {
                "block_no": block_no + 1,
                "start_min": block_no * 5,
                "end_min": (block_no + 1) * 5,
            }
        )
        blocks.append(item)

    first_10 = metrics(test.iloc[:600])
    second_10 = metrics(test.iloc[600:])
    result_ftp = float(test["power_w"].mean()) * 0.95
    return {
        "best_20m": metrics(test),
        "best_20m_start_record": start,
        "best_20m_end_record": end,
        "estimated_ftp_w": round(result_ftp, 1),
        "blocks_5m": blocks,
        "first_10m": first_10,
        "second_10m": second_10,
        "second_half_power_change_pct": round(
            (second_10["avg_power_w"] / first_10["avg_power_w"] - 1) * 100, 2
        ),
    }


DATE_OVERRIDES = {
    # Device/FIT timezone encoding is inconsistent in these archived files.
    # These dates follow the rider's manually confirmed training log.
    "27周_07_01_90%.fit": "2026-07-01",
    "27周_07_04_100%.fit": "2026-07-04",
    "27周_07_05_65%.fit": "2026-07-05",
    "28周_07_08_94%.fit": "2026-07-08",
    "28周_07_11_100%.fit": "2026-07-11",
    "29周_07_14_94%.fit": "2026-07-14",
    "29周_07_15_65%.fit": "2026-07-15",
    "29周_07_20_100%.fit": "2026-07-19",
    "30周_07-25_ftp测试.fit": "2026-07-25",
    "30周_07-26_60%.fit": "2026-07-26",
}


def date_from_source(path: Path, session: dict) -> str | None:
    if path.name in DATE_OVERRIDES:
        return DATE_OVERRIDES[path.name]
    start_time = session.get("start_time")
    return start_time.date().isoformat() if start_time is not None else None


def activity_type(filename: str) -> str:
    if "ftp" in filename.lower():
        return "ftp_test"
    if "65%" in filename or "60%" in filename:
        return "lsd"
    if "90%" in filename or "94%" in filename:
        return "sweet_spot"
    if "100%" in filename:
        return "threshold"
    return "indoor_cycling"


def ftp_reference(date_text: str | None, kind: str) -> int | None:
    if date_text is None:
        return None
    if date_text >= "2026-07-26":
        return 175
    if kind == "ftp_test":
        return 162
    return 162


def main():
    activities = []
    for path in sorted(FIT_DIR.glob("*.fit")):
        session, frame = load_records(path)
        kind = activity_type(path.name)
        date_text = date_from_source(path, session)
        ftp_w = ftp_reference(date_text, kind)

        session_timer_s = int(session.get("total_timer_time") or len(frame))
        session_np_w = session.get("normalized_power")
        if session_np_w is None:
            session_np_w = normalized_power(frame["power_w"])
        estimated_tss = None
        if ftp_w and session_np_w and kind != "ftp_test":
            estimated_tss = session_timer_s / 3600 * (float(session_np_w) / ftp_w) ** 2 * 100

        activity = {
            "file": str(path.relative_to(ROOT)).replace("\\", "/"),
            "filename": path.name,
            "date": date_text,
            "week": int(path.name[:2]),
            "activity_type": kind,
            "ftp_reference_w": ftp_w,
            "session": {
                "timer_s": session_timer_s,
                "elapsed_s": int(session.get("total_elapsed_time") or session_timer_s),
                "distance_km": round(float(session.get("total_distance") or 0) / 1000, 2),
                "avg_power_w": session.get("avg_power"),
                "np_w": round(float(session_np_w), 1) if session_np_w else None,
                "max_power_w": session.get("max_power"),
                "avg_hr_bpm_raw": session.get("avg_heart_rate"),
                "max_hr_bpm_raw": session.get("max_heart_rate"),
                "avg_cadence_rpm": session.get("avg_cadence"),
                "max_cadence_rpm": session.get("max_cadence"),
                "estimated_tss": round(estimated_tss, 1) if estimated_tss else None,
            },
        }

        if kind in ("sweet_spot", "threshold"):
            activity["analysis"] = interval_analysis(frame)
        elif kind == "lsd":
            activity["analysis"] = lsd_analysis(frame, valid_from_min=20)
        elif kind == "ftp_test":
            activity["analysis"] = ftp_test_analysis(frame)

        activities.append(activity)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(
            {
                "generated_from": "bike_inside/*.fit",
                "timezone": "Asia/Shanghai",
                "activities": activities,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
