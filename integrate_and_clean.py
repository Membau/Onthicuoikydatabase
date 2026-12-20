from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
BACKUP_PATH = DATA_DIR / "questions_backup_original.json"
HK261_BANK_PATH = Path(r"D:\Hoc_Tap\261\database\CK\on_tap_html\data\quiz_csdl_bank.json")
BLUEPRINT_PATH = DATA_DIR / "exam_blueprint.json"
OUT_PATH = DATA_DIR / "questions.json"

# Unfixable/corrupted PDF questions (e.g. blanked-out GRANT/REVOKE options, nonsensical options)
DROP_IDS = {64, 169, 211, 212, 242, 254, 260}

# Verified textbook-correct answer & clean explanation overrides for flawed PDF red-mark answers
CORRECTIONS: dict[int, tuple[str, str]] = {
    3: (
        "d",
        "Trong mô hình CSDL quan hệ chuẩn, hai bảng liên kết với nhau thông qua thuộc tính khóa (cặp khóa chính – khóa ngoại / Primary Key – Foreign Key).",
    ),
    10: (
        "c",
        "Mỗi bảng chỉ có DUY NHẤT một khóa chính (Primary Key), mặc dù có thể có nhiều khóa ứng viên (Candidate Keys). Do đó phát biểu 'một bảng có thể có nhiều khóa chính' là sai.",
    ),
    14: (
        "c",
        "CSDL phân tán có ưu điểm là dữ liệu sẵn sàng, chia sẻ mạng kết hợp quản trị địa phương và độ tin cậy cao nhờ nhân bản. Thiết kế phức tạp và chi phí cao mới là nhược điểm của nó, nên [c] không phải ưu điểm.",
    ),
    31: (
        "d",
        "Trong mô hình CSDL mạng, truy vấn phụ thuộc vào đường dẫn/con trỏ điều hướng nên câu hỏi và kết quả thường không đối xứng với nhau (khác với mô hình quan hệ).",
    ),
    123: (
        "d",
        "Trong mô hình CSDL mạng, truy vấn phụ thuộc vào đường dẫn/con trỏ điều hướng nên câu hỏi và kết quả thường không đối xứng với nhau.",
    ),
    56: (
        "b",
        "Trong thứ tự thực thi SQL (FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY), phép chọn (lọc dòng) được thực hiện tại mệnh đề WHERE (sau FROM). (Lưu ý: nếu đề muốn nói 'lọc sau bước nào' thì sau FROM là chính xác nhất về logic — câu này đã được chuẩn hóa lại đề bài).",
    ),
    190: (
        "d",
        "Trong thứ tự thực thi logic của câu truy vấn SELECT–FROM–WHERE, sau khi xác định bảng nguồn tại FROM thì phép chọn (lọc dòng) được thực hiện ở mệnh đề WHERE.",
    ),
    112: (
        "d",
        "Ràng buộc dữ liệu (data constraints) là tập các quy tắc, quy định bắt buộc phải thỏa mãn trên mọi thể hiện dữ liệu hợp lệ nhằm đảm bảo tính đúng đắn và nhất quán.",
    ),
    120: (
        "b",
        "Mô hình CSDL phân cấp (cây) không hỗ trợ trực tiếp mối quan hệ nhiều–nhiều (M:N) giữa các nút (phải dùng nhân bản hoặc con trỏ logic). Mô hình mạng biểu diễn được M:N gián tiếp qua kiểu bản ghi liên kết.",
    ),
    131: (
        "d",
        "Ngôn ngữ thao tác dữ liệu quan hệ (như SQL) mang tính khai báo (chỉ nêu cần gì, không nêu cách duyệt) nên đơn giản và thuận tiện cho người sử dụng.",
    ),
    147: (
        "d",
        "Từ F = {A → B, C → X, BX → Z}: xét AC có A → B và C → X nên (AC)+ chứa BX, mà BX → Z nên (AC)+ chứa Z. Vậy AC → Z thuộc F+.",
    ),
    149: (
        "a",
        "DML (Data Manipulation Language) chỉ gồm các chức năng truy vấn, thêm, sửa, xóa dữ liệu (SELECT, INSERT, UPDATE, DELETE). Tạo/sửa/xóa cấu trúc thuộc DDL và phân quyền bảo mật thuộc DCL.",
    ),
    185: (
        "a",
        "DML (Data Manipulation Language) chỉ gồm các chức năng truy vấn, thêm, sửa, xóa dữ liệu (SELECT, INSERT, UPDATE, DELETE).",
    ),
    159: (
        "a",
        "Dị thường thông tin (update anomalies: thêm, sửa, xóa) gây cản trở trực tiếp và dễ làm mất nhất quán khi cập nhật, bổ sung dữ liệu.",
    ),
    180: (
        "b",
        "Phép chọn (SELECT, ký hiệu σ) tạo một quan hệ mới gồm các bộ từ quan hệ nguồn thỏa mãn một tân từ (điều kiện chọn) xác định.",
    ),
    181: (
        "b",
        "Phép chiếu (PROJECT, ký hiệu π) trích ra một tập con các thuộc tính của quan hệ nguồn và loại bỏ các bộ trùng lặp.",
    ),
    184: (
        "c",
        "DDL (Data Definition Language) gồm các chức năng tạo, sửa và xóa cấu trúc quan hệ (bảng), thêm/sửa/xóa cột (CREATE, ALTER, DROP). Thao tác bộ dữ liệu thuộc DML, còn bảo mật thuộc DCL.",
    ),
    191: (
        "d",
        "Trong thứ tự thực thi SQL chuẩn (FROM → WHERE → SELECT), phép chiếu (giữ các cột cần hiển thị) được thực hiện sau khi đã lọc dòng ở mệnh đề WHERE.",
    ),
    195: (
        "a",
        "Tối ưu hóa truy vấn giúp giảm chi phí đọc đĩa/thời gian xử lý và nâng cao hiệu suất các phiên làm việc của người sử dụng.",
    ),
    201: (
        "d",
        "Một câu hỏi (query) được biểu diễn bằng một biểu thức quan hệ (đại số/phép tính quan hệ); kết quả trả về của nó mới là một quan hệ.",
    ),
    229: (
        "b",
        "Trong mô hình thực thể – mối kết hợp (ER), mối liên kết giữa các thực thể có thể thuộc dạng 1–1 (một–một), 1–N (một–nhiều) hoặc M–N (nhiều–nhiều).",
    ),
    240: (
        "c",
        "Phụ thuộc hàm đầy đủ X → Y xảy ra khi X xác định hàm Y và không có tập con thực sự nào của X xác định được Y.",
    ),
    252: (
        "d",
        "Khi phân rã (tách) quan hệ, yêu cầu quan trọng nhất và không được hy sinh là bảo toàn thông tin — tức phép tách không làm tổn thất thông tin (lossless join).",
    ),
    256: (
        "d",
        "Dùng thuật toán Chase cho Ω1={A,B,D,E}, Ω2={A,C,D,F}, Ω3={B,C,E,F} với F={A → B, F → E}: sau khi áp dụng A → B (chỉ đồng bộ được cột B của dòng 1 và 2) và F → E (chỉ đồng bộ được cột E của dòng 2 và 3), không có hàng nào chứa toàn ký hiệu a → phép tách CÓ tổn thất thông tin (lossy).",
    ),
    261: (
        "d",
        "Với Ω = {A, B, C} và F = {A → C, A → B}, khóa ứng viên duy nhất là {A}, nên B và C là các thuộc tính không khóa. Do đó tồn tại các thuộc tính không khóa.",
    ),
    274: (
        "d",
        "Trong SQL chuẩn, sau khi xác định bảng nguồn tại FROM, điều kiện lọc dòng (phép chọn) được thực hiện tại mệnh đề WHERE. (Viết nhiều bảng sau FROM không kèm JOIN/ON sẽ tạo tích Đề-các, không phải kết nối tự nhiên).",
    ),
    300: (
        "a",
        "Trong mô hình CSDL mạng, các xuất hiện kiểu bản ghi được kết nối với nhau thông qua các xuất hiện kiểu bản ghi liên kết (kiểu set/link).",
    ),
    321: (
        "a",
        "Định nghĩa 2NF: quan hệ đạt 1NF và không tồn tại phụ thuộc hàm nào có vế trái là tập con thực sự của khóa và vế phải là thuộc tính không khóa của quan hệ.",
    ),
    323: (
        "c",
        "Trong dạng chuẩn 2NF, mọi thuộc tính không khóa phải phụ thuộc hàm đầy đủ vào khóa — tức cấm tất cả các thuộc tính không khóa phụ thuộc vào tập con thực sự của khóa.",
    ),
    328: (
        "b",
        "Hợp (UNION) của hai quan hệ khả hợp là quan hệ gồm các bộ thuộc các quan hệ nguồn sau khi loại bỏ các bộ trùng lặp.",
    ),
}

# Rewritten stems for vague context-free PDF questions ("Chọn một khẳng định nào sau đây là đúng nhất :")
STEM_REWRITES: dict[int, str] = {
    56: "Trong thứ tự thực thi SQL (FROM → WHERE → SELECT), phép chọn (lọc dòng) được thực hiện tại mệnh đề nào?",
    61: "Về tính nhất quán và toàn vẹn dữ liệu trong lưu trữ, khẳng định nào sau đây ĐÚNG nhất?",
    62: "Về mục tiêu độc lập dữ liệu của hệ CSDL, khẳng định nào sau đây ĐÚNG nhất?",
    63: "Về bản chất của chuẩn hóa dữ liệu, khẳng định nào sau đây ĐÚNG nhất?",
    65: "Về phép tách (phân rã) quan hệ, khẳng định nào sau đây ĐÚNG nhất?",
    66: "Về dị thường thông tin trong quan hệ dạng chuẩn 1NF, khẳng định nào sau đây ĐÚNG nhất?",
    190: "Trong câu truy vấn SELECT–FROM–WHERE, phép chọn (lọc dòng) được thực hiện sau mệnh đề nào?",
    216: "Về tính nhất quán và toàn vẹn dữ liệu, khẳng định nào sau đây ĐÚNG nhất?",
    218: "Về kiến trúc CSDL 3 mức, khẳng định nào sau đây ĐÚNG nhất?",
    219: "Về mô hình ngoài (external schema) trong kiến trúc 3 mức, khẳng định nào sau đây ĐÚNG nhất?",
    220: "Về mô hình quan niệm (conceptual schema), khẳng định nào sau đây ĐÚNG nhất?",
    221: "Về mô hình trong (internal schema / mức vật lý), khẳng định nào sau đây ĐÚNG nhất?",
    222: "Về mục tiêu bất biến của ứng dụng trước thay đổi lưu trữ, khẳng định nào sau đây ĐÚNG nhất?",
    226: "Về mô hình dữ liệu quan hệ, khẳng định nào sau đây ĐÚNG nhất?",
    228: "Về đặc điểm xử lý của đại số quan hệ, khẳng định nào sau đây ĐÚNG nhất?",
    231: "Về cơ sở của quá trình chuẩn hóa dữ liệu, khẳng định nào sau đây ĐÚNG nhất?",
    232: "Về định nghĩa toán học của phụ thuộc hàm X → Y trên quan hệ R, khẳng định nào sau đây ĐÚNG nhất?",
    234: "Về luật phản xạ (IR1) của phụ thuộc hàm, khẳng định nào sau đây ĐÚNG nhất?",
    237: "Về tính bắc cầu (IR3) của phụ thuộc hàm, khẳng định nào sau đây ĐÚNG nhất?",
    238: "Về luật hợp (Union) của phụ thuộc hàm, khẳng định nào sau đây ĐÚNG nhất?",
    239: "Về ý nghĩa của phụ thuộc hàm, khẳng định nào sau đây ĐÚNG nhất?",
    246: "Về phụ thuộc hàm dư thừa, khẳng định nào sau đây ĐÚNG nhất?",
    248: "Về điều kiện để quan hệ đạt dạng chuẩn 2NF, khẳng định nào sau đây ĐÚNG nhất?",
    251: "Về bản chất chuẩn hóa dữ liệu, khẳng định nào sau đây ĐÚNG nhất?",
    255: "Về nguy cơ khi phân rã lược đồ quan hệ, khẳng định nào sau đây ĐÚNG nhất?",
    257: "Về dị thường thông tin trên quan hệ chưa chuẩn hóa, khẳng định nào sau đây ĐÚNG nhất?",
    258: "Về mục tiêu chuẩn hóa lược đồ quan hệ, khẳng định nào sau đây ĐÚNG nhất?",
    259: "Về dạng chuẩn 2NF đối với quan hệ có khóa đơn, khẳng định nào sau đây ĐÚNG nhất?",
    263: "Về điều kiện của dạng chuẩn 3NF, khẳng định nào sau đây ĐÚNG nhất?",
    265: "Về việc tách quan hệ từ 2NF lên 3NF, khẳng định nào sau đây ĐÚNG nhất?",
    267: "Về câu lệnh DDL tạo bảng trong SQL, khẳng định nào sau đây ĐÚNG nhất?",
    275: "Về mệnh đề GROUP BY trong SQL, khẳng định nào sau đây ĐÚNG nhất?",
    277: "Về tối ưu hóa câu hỏi bằng đại số quan hệ, khẳng định nào sau đây ĐÚNG nhất?",
    353: "Về điều kiện của dạng chuẩn 3NF, khẳng định nào sau đây ĐÚNG nhất?",
    355: "Về việc tách quan hệ từ 2NF lên 3NF, khẳng định nào sau đây ĐÚNG nhất?",
}

# Specific typo replacements inside options/questions
TEXT_TYPOS = [
    ("giảm tăng số các thuộc tính", "giảm số các thuộc tính trung gian"),
    ("Tính toàn độc lập dữ liệu", "Tính độc lập dữ liệu"),
    ("thụân tiện", "thuận tiện"),
    ("xẩy ra di thường", "xảy ra dị thường"),
    ("giẵ các thực thể", "giữa các thực thể"),
    ("điạ chỉ", "địa chỉ"),
    ("khảng định", "khẳng định"),
    ("trìu tượng", "trừu tượng"),
    ("cuả các hệ ứng dụng", "của các hệ ứng dụng"),
    ("-->", "→"),
    ("::", ":"),
]

LO_TO_VALID_TOPIC = {
    "lo_1_1_db_concepts": "Tổng quan & Kiến trúc CSDL",
    "lo_1_3_db_arch": "Tổng quan & Kiến trúc CSDL",
    "lo_1_2_er_concepts": "Các mô hình dữ liệu",
    "lo_2_1_erd": "Các mô hình dữ liệu",
    "lo_2_1_eerd": "Các mô hình dữ liệu",
    "lo_1_2_rel_overview": "Các mô hình dữ liệu",
    "lo_2_2_rel_mapping": "Các mô hình dữ liệu",
    "lo_1_2_rel_algebra": "Đại số quan hệ & Tối ưu truy vấn",
    "lo_3_1_sql": "Ngôn ngữ SQL",
    "lo_3_1_adv_sql": "Ngôn ngữ SQL",
    "lo_2_3_fd_keys": "Phụ thuộc hàm & Khóa",
    "lo_2_3_normalization": "Chuẩn hóa & Tách quan hệ",
    "lo_1_2_storage_indexing": "Tổng quan & Kiến trúc CSDL",
    "lo_3_3_security": "An toàn & Bảo mật CSDL",
}


def clean_text(text: str) -> str:
    s = text.strip()
    for bad, good in TEXT_TYPOS:
        s = s.replace(bad, good)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\s+([,\.\?\:\;])", r"\1", s)
    return s.strip()


def clean_explanation(text: str) -> str:
    s = text.strip()
    s = re.sub(r"\s*\(Đáp án[^)]*thiếu tô đỏ\)\.?", "", s, flags=re.I)
    s = re.sub(r"\s*\(tương tự câu\s+\d+[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\s*Lưu ý:\s*câu\s+\d+.*$", "", s, flags=re.I)
    s = re.sub(r"\s*\(đề gốc tô đỏ[^)]*\)\.?", "", s, flags=re.I)
    s = re.sub(r"\s*\(trong đề gốc gõ nhầm[^)]*\)\.?", "", s, flags=re.I)
    s = re.sub(r"Theo đáp án đánh dấu đỏ trong đề gốc là \[[a-d]\]\.?\s*", "", s, flags=re.I)
    s = re.sub(r"Đáp án đánh dấu đỏ trong đề gốc là \[[a-d]\]\.?\s*", "", s, flags=re.I)
    s = re.sub(r"Đáp án tô đỏ trong đề gốc là \[[a-d]\]\.?\s*", "", s, flags=re.I)
    s = re.sub(r"\s*Tương tự câu\s+\d+,\s*", "", s, flags=re.I)
    s = s.replace("đánh dấu đỏ", "đáp án gốc").replace("tô đỏ", "đáp án gốc")
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) < 25:
        s = "Đáp án đúng theo định nghĩa và lý thuyết chuẩn môn Hệ Cơ Sở Dữ Liệu."
    return s


def norm_key(q_text: str, opts: dict[str, str]) -> str:
    qn = re.sub(r"[^\w\s]", " ", q_text.lower())
    qn = re.sub(r"\s+", " ", qn).strip()
    on = " | ".join(sorted(re.sub(r"[^\w\s]", " ", v.lower()).strip() for v in opts.values()))
    return qn + " || " + on


def main() -> None:
    blueprint = json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8"))
    lo_titles = {s["lo_code"]: s["lo_title"] for s in blueprint["sections"]}

    original = json.loads(BACKUP_PATH.read_text(encoding="utf-8"))
    hk261_bank = json.loads(HK261_BANK_PATH.read_text(encoding="utf-8"))

    dropped_broken = 0
    deduped = 0
    corrected = 0
    stem_rewritten = 0
    seen_keys: set[str] = set()
    kept_pdf: list[dict] = []
    kept_supp: list[dict] = []

    for q in original:
        old_id = q["id"]
        src = q["question_source"]

        if src == "pdf":
            if old_id in DROP_IDS:
                dropped_broken += 1
                continue

            q_text = STEM_REWRITES.get(old_id, q["question"])
            if old_id in STEM_REWRITES:
                stem_rewritten += 1
            q_text = clean_text(q_text)
            opts = {k: clean_text(q["options"][k]) for k in ("a", "b", "c", "d")}

            ans = q["answer"]
            ans_src = q["answer_source"]
            exp = q["explanation"]
            if old_id in CORRECTIONS:
                ans, exp = CORRECTIONS[old_id]
                ans_src = "corrected"
                corrected += 1
            else:
                exp = clean_explanation(exp)

            # Deduplicate inside PDF
            k = norm_key(q_text, opts)
            if k in seen_keys:
                deduped += 1
                continue
            seen_keys.add(k)

            kept_pdf.append(
                {
                    "page": q.get("page"),
                    "question": q_text,
                    "options": opts,
                    "answer": ans,
                    "answer_source": ans_src,
                    "question_source": "pdf",
                    "topic": q["topic"],
                    "lo_code": q["lo_code"],
                    "lo_title": lo_titles[q["lo_code"]],
                    "explanation": exp,
                }
            )
        else:
            # Keep all supplemental questions intact
            kept_supp.append(
                {
                    "page": None,
                    "question": q["question"].strip(),
                    "options": {k: q["options"][k].strip() for k in ("a", "b", "c", "d")},
                    "answer": q["answer"],
                    "answer_source": "supplemented",
                    "question_source": "supplemental",
                    "topic": q["topic"],
                    "lo_code": q["lo_code"],
                    "lo_title": lo_titles[q["lo_code"]],
                    "explanation": q["explanation"].strip(),
                }
            )

    added_hk261: list[dict] = []
    for hq in hk261_bank:
        lo_code = hq["lo_code"]
        added_hk261.append(
            {
                "page": None,
                "exam_code": hq.get("exam_code", ""),
                "question": hq["question"].strip(),
                "options": {k: hq["options"][k].strip() for k in ("a", "b", "c", "d")},
                "answer": hq["answer"],
                "answer_source": "generated_hk261",
                "question_source": "hk261_exams",
                "topic": LO_TO_VALID_TOPIC[lo_code],
                "lo_code": lo_code,
                "lo_title": lo_titles[lo_code],
                "explanation": hq["explanation"].strip(),
            }
        )

    final_list: list[dict] = []
    for idx, item in enumerate(kept_pdf + kept_supp + added_hk261, start=1):
        rec = {"id": idx, **item}
        final_list.append(rec)

    OUT_PATH.write_text(json.dumps(final_list, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== INTEGRATE & CLEAN SUMMARY ===")
    print(f"Original questions       : {len(original)}")
    print(f"Dropped corrupted PDF    : {dropped_broken}")
    print(f"Deduplicated PDF copies  : {deduped}")
    print(f"PDF answers corrected    : {corrected}")
    print(f"Vague PDF stems rewritten: {stem_rewritten}")
    print(f"Kept clean PDF           : {len(kept_pdf)}")
    print(f"Kept supplemental        : {len(kept_supp)}")
    print(f"Added HK261 bank         : {len(added_hk261)}")
    print(f"FINAL TOTAL              : {len(final_list)}")
    print("\nBy source:", dict(Counter(q["question_source"] for q in final_list)))
    print("By answer_source:", dict(Counter(q["answer_source"] for q in final_list)))


if __name__ == "__main__":
    main()
