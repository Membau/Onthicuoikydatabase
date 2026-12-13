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

QUESTIONS_PATH = Path(__file__).resolve().parent / "data" / "questions.json"


def validate() -> None:
    data = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    assert len(data) == 356, f"Expected 356 questions, got {len(data)}"

    ids = [q["id"] for q in data]
    assert ids == list(range(1, 357)), "Question IDs must be strictly 1..356 without gaps or duplicates"

    pdf_count = 0
    supp_count = 0
    topic_counts: dict[str, int] = {}

    for q in data:
        qid = q["id"]
        assert isinstance(q["question"], str) and len(q["question"].strip()) >= 5, f"Q{qid} empty question"
        opts = q.get("options", {})
        assert set(opts.keys()) == {"a", "b", "c", "d"}, f"Q{qid} missing option keys"
        for k, v in opts.items():
            assert isinstance(v, str) and len(v.strip()) >= 1, f"Q{qid} option {k} empty"
        assert q["answer"] in ("a", "b", "c", "d"), f"Q{qid} invalid answer {q['answer']}"
        assert q["answer_source"] in ("pdf", "supplemented"), f"Q{qid} invalid answer_source"
        if q["answer_source"] == "pdf":
            pdf_count += 1
        else:
            supp_count += 1
        assert q["topic"] in VALID_TOPICS, f"Q{qid} invalid topic: {q['topic']}"
        topic_counts[q["topic"]] = topic_counts.get(q["topic"], 0) + 1
        assert isinstance(q["explanation"], str) and len(q["explanation"].strip()) >= 25, (
            f"Q{qid} explanation too short: {q['explanation']}"
        )

    print(f"Validation PASSED: 356/356 questions valid (pdf={pdf_count}, supplemented={supp_count})")
    for t, c in sorted(topic_counts.items(), key=lambda x: -x[1]):
        print(f"  - {t}: {c}")


if __name__ == "__main__":
    validate()
