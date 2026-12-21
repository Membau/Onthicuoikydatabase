from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

PROGRESS_PATH = Path(__file__).resolve().parent / "data" / "progress.json"
ACTIVE_SESSION_PATH = Path(__file__).resolve().parent / "data" / "active_session.json"
_FILE_LOCK = threading.RLock()


def _empty_progress() -> dict[str, Any]:
    return {"questions": {}, "exam_history": []}


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def load_progress(path: Path = PROGRESS_PATH) -> dict[str, Any]:
    """Load persistent learning progress from JSON, returning defaults if missing/corrupt."""
    if not path.exists():
        return _empty_progress()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return _empty_progress()
        questions = data.get("questions", {})
        history = data.get("exam_history", [])
        if not isinstance(questions, dict):
            questions = {}
        if not isinstance(history, list):
            history = []
        return {"questions": questions, "exam_history": history}
    except (OSError, json.JSONDecodeError):
        return _empty_progress()


def save_progress(progress: dict[str, Any], path: Path = PROGRESS_PATH) -> None:
    """Persist learning progress atomically and thread-safely as UTF-8 JSON."""
    with _FILE_LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                prefix=f".{path.stem}_",
                suffix=".tmp",
                delete=False,
            ) as tmp_file:
                tmp_name = tmp_file.name
                json.dump(progress, tmp_file, ensure_ascii=False, indent=2)
                tmp_file.flush()
            os.replace(tmp_name, path)
            tmp_name = None
        finally:
            if tmp_name is not None:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass


def _ensure_question_entry(progress: dict[str, Any], qid: int) -> dict[str, Any]:
    key = str(qid)
    qmap = progress.setdefault("questions", {})
    if key not in qmap or not isinstance(qmap[key], dict):
        qmap[key] = {
            "attempts": 0,
            "correct": 0,
            "wrong": 0,
            "last_answer": None,
            "last_correct": None,
            "bookmarked": False,
            "last_seen": None,
        }
    return qmap[key]


def record_answer(
    qid: int,
    chosen: str,
    is_correct: bool,
    path: Path = PROGRESS_PATH,
) -> dict[str, Any]:
    """Record a question attempt and persist immediately."""
    with _FILE_LOCK:
        progress = load_progress(path)
        entry = _ensure_question_entry(progress, qid)
        entry["attempts"] += 1
        if is_correct:
            entry["correct"] += 1
        else:
            entry["wrong"] += 1
        entry["last_answer"] = chosen
        entry["last_correct"] = bool(is_correct)
        entry["last_seen"] = _now_iso()
        save_progress(progress, path)
        return progress


def toggle_bookmark(qid: int, path: Path = PROGRESS_PATH) -> dict[str, Any]:
    """Toggle bookmark state for a question and persist."""
    with _FILE_LOCK:
        progress = load_progress(path)
        entry = _ensure_question_entry(progress, qid)
        entry["bookmarked"] = not bool(entry.get("bookmarked", False))
        save_progress(progress, path)
        return progress


def record_exam(
    score: int,
    total: int,
    duration_sec: int,
    mode: str,
    path: Path = PROGRESS_PATH,
) -> dict[str, Any]:
    """Append a completed Random 50 exam session to history and persist."""
    with _FILE_LOCK:
        progress = load_progress(path)
        percent = round((score / total) * 100, 1) if total > 0 else 0.0
        progress.setdefault("exam_history", []).append(
            {
                "timestamp": _now_iso(),
                "score": int(score),
                "total": int(total),
                "percent": percent,
                "duration_sec": max(0, int(duration_sec)),
                "mode": mode,
            }
        )
        save_progress(progress, path)
        return progress


def reset_progress(path: Path = PROGRESS_PATH) -> dict[str, Any]:
    """Clear all recorded progress and exam history."""
    with _FILE_LOCK:
        empty = _empty_progress()
        save_progress(empty, path)
        return empty


def _write_json_atomic(data: dict[str, Any], path: Path) -> None:
    """Write a JSON object atomically using a unique temporary file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.stem}_",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_name = tmp_file.name
            json.dump(data, tmp_file, ensure_ascii=False, indent=2)
            tmp_file.flush()
        os.replace(tmp_name, path)
        tmp_name = None
    finally:
        if tmp_name is not None:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


def load_active_session(path: Path = ACTIVE_SESSION_PATH) -> dict[str, Any]:
    """Load the in-progress exam/study session from JSON, or {} if missing/corrupt."""
    with _FILE_LOCK:
        if not path.exists():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}


def save_active_session(
    session_data: dict[str, Any],
    path: Path = ACTIVE_SESSION_PATH,
) -> None:
    """Persist the in-progress exam/study session atomically and thread-safely."""
    with _FILE_LOCK:
        _write_json_atomic(session_data, path)


def clear_active_session(path: Path = ACTIVE_SESSION_PATH) -> None:
    """Remove the persisted active session file if it exists."""
    with _FILE_LOCK:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass


def _accumulate_bucket(
    buckets: dict[str, dict[str, int]],
    key: str,
    entry: dict[str, Any] | None,
) -> None:
    b = buckets.setdefault(
        key,
        {"total": 0, "studied": 0, "correct_latest": 0, "wrong_latest": 0, "bookmarked": 0},
    )
    b["total"] += 1
    if not entry:
        return
    if entry.get("bookmarked"):
        b["bookmarked"] += 1
    if int(entry.get("attempts", 0)) > 0:
        b["studied"] += 1
        if entry.get("last_correct") is True:
            b["correct_latest"] += 1
        elif entry.get("last_correct") is False:
            b["wrong_latest"] += 1


def get_summary_stats(questions: list[dict[str, Any]], progress: dict[str, Any]) -> dict[str, Any]:
    """Compute overall, per-topic, and per-L.O. statistics from questions and progress."""
    qmap: dict[str, Any] = progress.get("questions", {})
    total_questions = len(questions)
    studied_count = 0
    correct_latest = 0
    wrong_latest = 0
    bookmarked_count = 0
    total_attempts = 0
    total_correct_attempts = 0

    topic_stats: dict[str, dict[str, int]] = {}
    lo_stats: dict[str, dict[str, int]] = {}

    for q in questions:
        entry = qmap.get(str(q["id"]))
        _accumulate_bucket(topic_stats, q["topic"], entry)
        if q.get("lo_code"):
            _accumulate_bucket(lo_stats, q["lo_code"], entry)

        if not entry:
            continue

        if entry.get("bookmarked"):
            bookmarked_count += 1

        attempts = int(entry.get("attempts", 0))
        if attempts > 0:
            studied_count += 1
            total_attempts += attempts
            total_correct_attempts += int(entry.get("correct", 0))
            if entry.get("last_correct") is True:
                correct_latest += 1
            elif entry.get("last_correct") is False:
                wrong_latest += 1

    accuracy_percent = (
        round((total_correct_attempts / total_attempts) * 100, 1) if total_attempts > 0 else 0.0
    )

    return {
        "total_questions": total_questions,
        "studied_count": studied_count,
        "unstudied_count": total_questions - studied_count,
        "correct_latest_count": correct_latest,
        "wrong_latest_count": wrong_latest,
        "bookmarked_count": bookmarked_count,
        "total_attempts": total_attempts,
        "total_correct_attempts": total_correct_attempts,
        "accuracy_percent": accuracy_percent,
        "topic_stats": topic_stats,
        "lo_stats": lo_stats,
    }
