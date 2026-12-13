import json
import re
from pathlib import Path
import fitz  # PyMuPDF

PDF_PATH = Path(r"d:\Hoc_Tap\261\database\CK\Đề thi\356-cau-trc-nghim-csdl-2-140112013514-phpapp01.pdf")
OUTPUT_PATH = Path(__file__).resolve().parent / "data" / "questions_raw.json"

Q_START_RE = re.compile(r"^(\d+)\s*-\s*(.+)$")
OPT_START_RE = re.compile(r"^\[([a-dA-D])\](?:--|—|-)\s*(.*)$")


def is_red_color(color_int: int) -> bool:
    r = (color_int >> 16) & 255
    g = (color_int >> 8) & 255
    b = color_int & 255
    return r > 180 and g < 80 and b < 80


def extract_lines_from_pdf(pdf_path: Path) -> list[dict]:
    doc = fitz.open(str(pdf_path))
    all_lines: list[dict] = []
    # Pages 1..52 contain the 356 questions (page 53 is blank)
    for page_idx in range(min(52, len(doc))):
        page = doc[page_idx]
        page_dict = page.get_text("dict")
        # Sort blocks top-to-bottom, left-to-right
        blocks = sorted(
            [b for b in page_dict.get("blocks", []) if b.get("type") == 0],
            key=lambda b: (round(b["bbox"][1], 1), round(b["bbox"][0], 1)),
        )
        for block in blocks:
            for line in block.get("lines", []):
                spans = line.get("spans", [])
                if not spans:
                    continue
                text_parts = []
                red_chars = 0
                total_non_ws = 0
                for span in spans:
                    stext = span.get("text", "")
                    text_parts.append(stext)
                    non_ws = len(stext.strip())
                    if non_ws > 0:
                        total_non_ws += non_ws
                        if is_red_color(span.get("color", 0)):
                            red_chars += non_ws
                raw_text = "".join(text_parts).strip()
                if not raw_text:
                    continue
                is_red = total_non_ws > 0 and (red_chars / total_non_ws) >= 0.5
                all_lines.append(
                    {
                        "page": page_idx + 1,
                        "text": raw_text,
                        "is_red": is_red,
                    }
                )
    doc.close()
    return all_lines


def clean_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_questions(lines: list[dict]) -> list[dict]:
    questions: list[dict] = []
    current_q: dict | None = None
    current_opt: str | None = None
    expected_id = 1

    for entry in lines:
        text = entry["text"]
        is_red = entry["is_red"]
        page = entry["page"]

        q_match = Q_START_RE.match(text)
        if q_match and int(q_match.group(1)) == expected_id:
            if current_q is not None:
                questions.append(current_q)
            current_q = {
                "id": expected_id,
                "page": page,
                "question": q_match.group(2).strip(),
                "options": {},
                "red_options": [],
            }
            current_opt = None
            expected_id += 1
            continue

        if current_q is None:
            continue

        opt_match = OPT_START_RE.match(text)
        if opt_match:
            opt_key = opt_match.group(1).lower()
            opt_val = opt_match.group(2).strip()
            current_q["options"][opt_key] = opt_val
            current_opt = opt_key
            if is_red and opt_key not in current_q["red_options"]:
                current_q["red_options"].append(opt_key)
            continue

        # Continuation line
        if current_opt is not None:
            prev = current_q["options"][current_opt]
            current_q["options"][current_opt] = f"{prev} {text}".strip()
            if is_red and current_opt not in current_q["red_options"]:
                current_q["red_options"].append(current_opt)
        else:
            current_q["question"] = f"{current_q['question']} {text}".strip()

    if current_q is not None:
        questions.append(current_q)

    # Post-process cleanup
    for q in questions:
        q["question"] = clean_spaces(q["question"])
        for k in list(q["options"].keys()):
            val = clean_spaces(q["options"][k])
            # Fix Q79 and Q80 where COUNT(*) had an icon overlapping (*) in PDF
            if q["id"] in (79, 80):
                val = val.replace("SELECT COUNT FROM R", "SELECT COUNT(*) FROM R")
            q["options"][k] = val
        q["answer"] = q["red_options"][0] if len(q["red_options"]) == 1 else None

    return questions


def main() -> None:
    lines = extract_lines_from_pdf(PDF_PATH)
    questions = parse_questions(lines)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)

    missing_answer = [q["id"] for q in questions if q["answer"] is None]
    multi_red = [(q["id"], q["red_options"]) for q in questions if len(q["red_options"]) > 1]
    missing_opts = [
        (q["id"], [k for k in ("a", "b", "c", "d") if k not in q["options"] or not q["options"][k]])
        for q in questions
        if any(k not in q["options"] or not q["options"][k] for k in ("a", "b", "c", "d"))
    ]

    print(f"Total extracted questions: {len(questions)}")
    print(f"Missing/ambiguous answer count: {len(missing_answer)} -> {missing_answer}")
    print(f"Multiple red options: {multi_red}")
    print(f"Missing options: {missing_opts}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
