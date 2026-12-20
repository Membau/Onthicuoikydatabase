from __future__ import annotations

import json
from pathlib import Path

VALID_TOPICS = {
    "Tổng quan & Kiến trúc CSDL",
    "Các mô hình dữ liệu",
    "Phụ thuộc hàm & Khóa",
    "Chuẩn hóa & Tách quan hệ",
    "Đại số quan hệ & Tối ưu truy vấn",
    "Ngôn ngữ SQL",
    "An toàn & Bảo mật CSDL",
}

DATA_DIR = Path(__file__).resolve().parent / "data"
QUESTIONS_PATH = DATA_DIR / "questions.json"
BLUEPRINT_PATH = DATA_DIR / "exam_blueprint.json"


def validate() -> None:
    blueprint = json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8"))
    sections = blueprint["sections"]
    assert blueprint["total_questions"] == 50, "Blueprint total_questions must be 50"
    assert sum(s["count"] for s in sections) == 50, "Sum of blueprint section counts must be 50"
    valid_lo = {s["lo_code"]: s["lo_title"] for s in sections}

    data = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    assert len(data) >= 356, f"Expected >= 356 questions, got {len(data)}"

    ids = [q["id"] for q in data]
    assert ids == list(range(1, len(data) + 1)), "Question IDs must be strictly contiguous 1..N"

    pdf_q_count = 0
    supp_q_count = 0
    hk261_q_count = 0
    lo_counts: dict[str, int] = {code: 0 for code in valid_lo}

    for q in data:
        qid = q["id"]
        assert isinstance(q["question"], str) and len(q["question"].strip()) >= 5, f"Q{qid} empty question"
        opts = q.get("options", {})
        assert set(opts.keys()) == {"a", "b", "c", "d"}, f"Q{qid} missing option keys"
        for k, v in opts.items():
            assert isinstance(v, str) and len(v.strip()) >= 1, f"Q{qid} option {k} empty"
        assert q["answer"] in ("a", "b", "c", "d"), f"Q{qid} invalid answer {q['answer']}"
        assert q["answer_source"] in ("pdf", "supplemented", "corrected", "generated_hk261"), f"Q{qid} invalid answer_source"
        assert q["question_source"] in ("pdf", "supplemental", "hk261_exams"), f"Q{qid} invalid question_source"
        if q["question_source"] == "pdf":
            pdf_q_count += 1
        elif q["question_source"] == "supplemental":
            supp_q_count += 1
        else:
            hk261_q_count += 1
        assert q["topic"] in VALID_TOPICS, f"Q{qid} invalid topic: {q['topic']}"
        assert q["lo_code"] in valid_lo, f"Q{qid} invalid lo_code: {q.get('lo_code')}"
        assert q["lo_title"] == valid_lo[q["lo_code"]], f"Q{qid} lo_title mismatch"
        lo_counts[q["lo_code"]] += 1
        exp = q["explanation"]
        assert isinstance(exp, str) and len(exp.strip()) >= 25, (
            f"Q{qid} explanation too short: {exp}"
        )
        assert "đánh dấu đỏ" not in exp.lower() and "tô đỏ" not in exp.lower(), (
            f"Q{qid} still contains raw red-mark note: {exp}"
        )

    assert pdf_q_count >= 250, f"Expected >= 250 cleaned PDF questions, got {pdf_q_count}"
    assert hk261_q_count == 549, f"Expected 549 integrated HK261 questions, got {hk261_q_count}"

    images_dir = Path(__file__).resolve().parent / "data" / "images"
    img_q_count = 0
    for q in data:
        img_name = q.get("image")
        if img_name:
            img_path = images_dir / str(img_name)
            assert img_path.is_file(), f"Q{q['id']} missing image file: {img_path}"
            img_q_count += 1
    assert img_q_count >= 80, f"Expected >= 80 questions with diagrams, got {img_q_count}"

    print(
        f"Validation PASSED: {len(data)} questions total "
        f"(pdf={pdf_q_count}, supplemental={supp_q_count}, hk261_exams={hk261_q_count}, with_images={img_q_count})"
    )
    print("Blueprint 14-section pool check:")
    for s in sections:
        code = s["lo_code"]
        req = s["count"]
        pool = lo_counts[code]
        assert pool >= req, f"Section {code} needs {req} questions, only has {pool}"
        print(f"  [{s['stt']:2d}] {s['lo_title']}: need {req:2d} | pool {pool:3d}")


if __name__ == "__main__":
    validate()
