from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

BLUEPRINT_PATH = Path(__file__).resolve().parent / "data" / "exam_blueprint.json"

MODE_BLUEPRINT = "Theo cấu trúc đề thi HK261 (14 mục L.O.)"
MODE_BLUEPRINT_PRIORITY = "Theo cấu trúc HK261 (ưu tiên câu chưa học / làm sai)"
MODE_FREE_RANDOM = "Ngẫu nhiên tự do trong toàn bộ ngân hàng"

EXAM_SOURCE_MODES = [
    MODE_BLUEPRINT,
    MODE_BLUEPRINT_PRIORITY,
    MODE_FREE_RANDOM,
]


def load_blueprint(path: Path = BLUEPRINT_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _pick_from_pool(
    pool: list[int],
    count: int,
    progress: dict[str, Any],
    prioritize_weak: bool,
    rng: random.Random,
) -> list[int]:
    if not prioritize_weak:
        return rng.sample(pool, k=count)

    qmap = progress.get("questions", {})
    priority_ids: list[int] = []
    other_ids: list[int] = []
    for qid in pool:
        entry = qmap.get(str(qid))
        if not entry or int(entry.get("attempts", 0)) == 0 or entry.get("last_correct") is False:
            priority_ids.append(qid)
        else:
            other_ids.append(qid)

    rng.shuffle(priority_ids)
    rng.shuffle(other_ids)
    chosen = (priority_ids + other_ids)[:count]
    rng.shuffle(chosen)
    return chosen


def build_exam_50(
    questions: list[dict[str, Any]],
    progress: dict[str, Any],
    blueprint: dict[str, Any],
    source_mode: str = MODE_BLUEPRINT,
    shuffle_order: bool = False,
    rng: random.Random | None = None,
) -> list[int]:
    """Generate a 50-question exam according to CauTrucDeThi HK261 or free random."""
    r = rng or random.Random()
    total_size = int(blueprint.get("total_questions", 50))

    if source_mode == MODE_FREE_RANDOM:
        all_ids = [q["id"] for q in questions]
        return r.sample(all_ids, k=min(total_size, len(all_ids)))

    prioritize_weak = source_mode == MODE_BLUEPRINT_PRIORITY
    pools: dict[str, list[int]] = {}
    for q in questions:
        pools.setdefault(q["lo_code"], []).append(q["id"])

    selected: list[int] = []
    for sec in blueprint["sections"]:
        lo_code = sec["lo_code"]
        req_count = int(sec["count"])
        pool = pools.get(lo_code, [])
        if len(pool) < req_count:
            raise ValueError(f"Mục {lo_code} chỉ có {len(pool)} câu, cần {req_count} câu.")
        selected.extend(_pick_from_pool(pool, req_count, progress, prioritize_weak, r))

    if shuffle_order:
        r.shuffle(selected)
    return selected
