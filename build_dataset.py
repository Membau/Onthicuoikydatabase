import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_PATH = DATA_DIR / "questions_raw.json"
META_PART1_PATH = DATA_DIR / "meta_part1.json"
META_PART2_PATH = DATA_DIR / "meta_part2.json"
OUT_PATH = DATA_DIR / "questions.json"


def build() -> None:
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

        merged.append(
            {
                "id": qid,
                "page": q.get("page"),
                "question": q["question"],
                "options": {k: q["options"][k] for k in ("a", "b", "c", "d")},
                "answer": answer,
                "answer_source": answer_source,
                "topic": m["topic"],
                "explanation": m["explanation"].strip(),
            }
        )

    OUT_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Successfully built {len(merged)} questions -> {OUT_PATH}")


if __name__ == "__main__":
    build()
