from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_PATH = DATA_DIR / "questions_raw.json"
META_PART1_PATH = DATA_DIR / "meta_part1.json"
META_PART2_PATH = DATA_DIR / "meta_part2.json"
BLUEPRINT_PATH = DATA_DIR / "exam_blueprint.json"
SUPPLEMENTAL_PATH = DATA_DIR / "supplemental_questions.json"
OUT_PATH = DATA_DIR / "questions.json"

# Explicit mapping from the 356 PDF question IDs to the 14 blueprint L.O. codes
PDF_LO_OVERRIDES: dict[str, set[int]] = {
    "lo_1_3_db_arch": {
        2, 8, 13, 14, 15, 22, 23, 24, 72, 91, 93, 94, 95, 96, 97, 98,
        116, 218, 219, 220, 221, 224, 289, 290, 307, 347,
    },
    "lo_1_2_er_concepts": {
        34, 132, 133, 134, 229,
    },
    "lo_2_1_erd": {
        213, 286,
    },
    "lo_2_2_rel_mapping": {
        3, 7, 19, 230,
    },
    "lo_1_2_storage_indexing": {
        18,
    },
    "lo_3_1_adv_sql": {
        332,
    },
}

TOPIC_TO_DEFAULT_LO: dict[str, str] = {
    "Tổng quan & Kiến trúc CSDL": "lo_1_1_db_concepts",
    "Các mô hình dữ liệu": "lo_1_2_rel_overview",
    "Phụ thuộc hàm & Khóa": "lo_2_3_fd_keys",
    "Chuẩn hóa & Tách quan hệ": "lo_2_3_normalization",
    "Đại số quan hệ & Tối ưu truy vấn": "lo_1_2_rel_algebra",
    "Ngôn ngữ SQL": "lo_3_1_sql",
    "An toàn & Bảo mật CSDL": "lo_3_3_security",
}


def resolve_pdf_lo_code(qid: int, topic: str) -> str:
    for lo_code, qids in PDF_LO_OVERRIDES.items():
        if qid in qids:
            return lo_code
    return TOPIC_TO_DEFAULT_LO[topic]


def build() -> None:
    blueprint = json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8"))
    lo_titles = {sec["lo_code"]: sec["lo_title"] for sec in blueprint["sections"]}

    raw_questions = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    meta: dict[str, dict] = {}
    meta.update(json.loads(META_PART1_PATH.read_text(encoding="utf-8")))
    meta.update(json.loads(META_PART2_PATH.read_text(encoding="utf-8")))

    merged: list[dict] = []
    for q in raw_questions:
        qid = q["id"]
        m = meta.get(str(qid))
        if m is None:
            raise ValueError(f"Missing curated metadata for question {qid}")

        pdf_ans = q.get("answer")
        if pdf_ans is not None:
            answer = pdf_ans
            answer_source = "pdf"
        else:
            answer = m.get("answer")
            if answer not in ("a", "b", "c", "d"):
                raise ValueError(f"Question {qid} has no PDF answer and no valid supplemented answer")
            answer_source = "supplemented"

        topic = m["topic"]
        lo_code = resolve_pdf_lo_code(qid, topic)
        if lo_code not in lo_titles:
            raise ValueError(f"Unknown lo_code {lo_code} for Q{qid}")

        merged.append(
            {
                "id": qid,
                "page": q.get("page"),
                "question": q["question"],
                "options": {k: q["options"][k] for k in ("a", "b", "c", "d")},
                "answer": answer,
                "answer_source": answer_source,
                "question_source": "pdf",
                "topic": topic,
                "lo_code": lo_code,
                "lo_title": lo_titles[lo_code],
                "explanation": m["explanation"].strip(),
            }
        )

    supplemental = json.loads(SUPPLEMENTAL_PATH.read_text(encoding="utf-8"))
    for sq in supplemental:
        lo_code = sq["lo_code"]
        if lo_code not in lo_titles:
            raise ValueError(f"Unknown lo_code {lo_code} for supplemental Q{sq['id']}")
        merged.append(
            {
                "id": sq["id"],
                "page": None,
                "question": sq["question"].strip(),
                "options": {k: sq["options"][k].strip() for k in ("a", "b", "c", "d")},
                "answer": sq["answer"],
                "answer_source": "supplemented",
                "question_source": "supplemental",
                "topic": sq["topic"],
                "lo_code": lo_code,
                "lo_title": lo_titles[lo_code],
                "explanation": sq["explanation"].strip(),
            }
        )

    OUT_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Successfully built {len(merged)} questions ({len(raw_questions)} PDF + {len(supplemental)} supplemental) -> {OUT_PATH}")


if __name__ == "__main__":
    build()
