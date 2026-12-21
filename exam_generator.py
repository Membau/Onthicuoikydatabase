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

PRESET_EXAMS: list[dict[str, Any]] = [
    {
        "code": "101",
        "label": "Mã đề 101 — Bệnh viện (HOSPITAL)",
        "domain": "HOSPITAL",
        "count": 50,
        "time_limit_minutes": 90,
        "html_filename": "de_101.html",
    },
    {
        "code": "102",
        "label": "Mã đề 102 — Thương mại điện tử (ECOMMERCE)",
        "domain": "ECOMMERCE",
        "count": 50,
        "time_limit_minutes": 90,
        "html_filename": "de_102.html",
    },
    {
        "code": "103",
        "label": "Mã đề 103 — Hàng không (AIRLINE)",
        "domain": "AIRLINE",
        "count": 50,
        "time_limit_minutes": 90,
        "html_filename": "de_103.html",
    },
    {
        "code": "104",
        "label": "Mã đề 104 — Thư viện (LIBRARY)",
        "domain": "LIBRARY",
        "count": 50,
        "time_limit_minutes": 90,
        "html_filename": "de_104.html",
    },
    {
        "code": "105",
        "label": "Mã đề 105 — Ngân hàng (BANKING)",
        "domain": "BANKING",
        "count": 50,
        "time_limit_minutes": 90,
        "html_filename": "de_105.html",
    },
    {
        "code": "106",
        "label": "Mã đề 106 — Rạp chiếu phim (CINEMA)",
        "domain": "CINEMA",
        "count": 50,
        "time_limit_minutes": 90,
        "html_filename": "de_106.html",
    },
    {
        "code": "107",
        "label": "Mã đề 107 — Đào tạo đại học (ACADEMIC)",
        "domain": "ACADEMIC",
        "count": 50,
        "time_limit_minutes": 90,
        "html_filename": "de_107.html",
    },
    {
        "code": "on_tap",
        "label": "Đề ôn tập tổng hợp — Không giới hạn",
        "domain": "COMPREHENSIVE",
        "count": 79,
        "time_limit_minutes": 0,
        "html_filename": "de_on_tap.html",
    },
    {
        "code": "sql_hard",
        "label": "Mã đề SQL_HARD — Chuyên đề SQL & T-SQL Hóc Búa",
        "domain": "LOGISTICS_ERP",
        "count": 40,
        "time_limit_minutes": 60,
        "html_filename": "de_sql_hard.html",
    },
    {
        "code": "er_visual",
        "label": "Mã đề ER_VISUAL — Đọc hiểu sơ đồ ERD & EERD (Hình ảnh)",
        "domain": "MULTI_DOMAIN_VISUAL",
        "count": 80,
        "time_limit_minutes": 90,
        "html_filename": "de_er_visual.html",
    },
    {
        "code": "hk142",
        "label": "Đề thật HK142 — HCMUT (04/06/2015, Đề 0001)",
        "domain": "HCMUT_HK142",
        "count": 40,
        "time_limit_minutes": 70,
        "html_filename": "de_hk142.html",
    },
    {
        "code": "hk202",
        "label": "Đề thật HK202 — HCMUT (26/08/2021, CO2013)",
        "domain": "HCMUT_HK202",
        "count": 40,
        "time_limit_minutes": 60,
        "html_filename": "de_hk202.html",
    },
    {
        "code": "dev_142",
        "label": "Phát triển DEV_142 — Mở rộng HK142 & Tự luận Luận văn",
        "domain": "THESIS_HK142_ADV",
        "count": 40,
        "time_limit_minutes": 75,
        "html_filename": "de_dev_142.html",
    },
    {
        "code": "dev_202",
        "label": "Phát triển DEV_202 — Mở rộng nâng cao HK202 (CO2013)",
        "domain": "HK202_ADV",
        "count": 40,
        "time_limit_minutes": 75,
        "html_filename": "de_dev_202.html",
    },
    {
        "code": "hk211",
        "label": "Đề thật HK211 — HCMUT (22/12/2021, CO2013, 60 câu)",
        "domain": "HCMUT_HK211",
        "count": 60,
        "time_limit_minutes": 90,
        "html_filename": "de_hk211.html",
    },
    {
        "code": "concepts",
        "label": "Mã đề CONCEPTS — Ôn Khái niệm CSDL (Bẫy từ ngữ sát nhau)",
        "domain": "CONCEPT_MASTERY",
        "count": 50,
        "time_limit_minutes": 60,
        "html_filename": "de_concepts.html",
    },
]

PRESET_EXAM_BY_CODE: dict[str, dict[str, Any]] = {e["code"]: e for e in PRESET_EXAMS}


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


def build_preset_exam(
    questions: list[dict[str, Any]],
    exam_code: str,
    shuffle_order: bool = False,
    rng: random.Random | None = None,
) -> list[int]:
    """Return ordered question IDs for one of the pre-generated HK261 exams."""
    if exam_code not in PRESET_EXAM_BY_CODE:
        raise ValueError(f"Unknown preset exam code: {exam_code}")
    ids = sorted(
        q["id"]
        for q in questions
        if q.get("question_source") == "hk261_exams" and q.get("exam_code") == exam_code
    )
    if not ids:
        raise ValueError(f"Không tìm thấy câu hỏi nào cho mã đề {exam_code}.")
    if shuffle_order:
        r = rng or random.Random()
        r.shuffle(ids)
    return ids
