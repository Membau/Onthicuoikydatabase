from __future__ import annotations

import importlib
import json
import time
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

import exam_generator
import progress_store
import study_docs

if "concepts" not in getattr(exam_generator, "PRESET_EXAM_BY_CODE", {}):
    importlib.reload(exam_generator)
if not hasattr(study_docs, "_inline_images_base64"):
    importlib.reload(study_docs)
if not hasattr(progress_store, "load_active_session"):
    importlib.reload(progress_store)

_VALID_NAV_MODES = (
    "Random 50 câu",
    "Bộ đề mẫu HK261",
    "Ôn tập & Tìm kiếm",
    "Tài liệu ôn tập",
    "Tiến trình & Lịch sử",
)

_DISABLE_PULL_TO_REFRESH_CSS = """
<style>
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  overscroll-behavior-y: none !important;
  overscroll-behavior: none !important;
}
</style>
"""

BASE_DIR = Path(__file__).resolve().parent
QUESTIONS_PATH = BASE_DIR / "data" / "questions.json"
IMAGES_DIR = BASE_DIR / "data" / "images"
PAGE_SIZE = 10

st.set_page_config(
    page_title="Ôn tập Trắc nghiệm CSDL (HK261)",
    page_icon=":material/quiz:",
    layout="wide",
)


def _file_sig(path: Path) -> tuple[int, int]:
    try:
        st_info = path.stat()
        return (st_info.st_mtime_ns, st_info.st_size)
    except OSError:
        return (0, 0)


def _study_bundle_sig(filename: str) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int]]:
    return (
        _file_sig(study_docs.STUDY_DOCS_DIR / filename),
        _file_sig(study_docs.ASSETS_DIR / "style.css"),
        _file_sig(study_docs.ASSETS_DIR / "app.js"),
    )


@st.cache_data
def _load_questions_cached(file_sig: tuple[int, int]) -> list[dict[str, Any]]:
    _ = file_sig
    return json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))


def load_questions() -> list[dict[str, Any]]:
    return _load_questions_cached(_file_sig(QUESTIONS_PATH))


@st.cache_data
def _load_blueprint_cached(file_sig: tuple[int, int]) -> dict[str, Any]:
    _ = file_sig
    return exam_generator.load_blueprint()


def load_blueprint() -> dict[str, Any]:
    return _load_blueprint_cached(_file_sig(exam_generator.BLUEPRINT_PATH))


@st.cache_data
def _load_embedded_study_html_cached(
    doc_id: str,
    bundle_sig: tuple[tuple[int, int], tuple[int, int], tuple[int, int]],
) -> str:
    _ = bundle_sig
    return study_docs.load_study_html(doc_id, embedded=True)


def load_embedded_study_html(doc_id: str) -> str:
    filename = study_docs.get_doc_meta(doc_id)["filename"]
    return _load_embedded_study_html_cached(doc_id, _study_bundle_sig(filename))


@st.cache_data
def _load_standalone_study_html_cached(
    doc_id: str,
    bundle_sig: tuple[tuple[int, int], tuple[int, int], tuple[int, int]],
) -> str:
    _ = bundle_sig
    return study_docs.load_study_html(doc_id, embedded=False)


def load_standalone_study_html(doc_id: str) -> str:
    filename = study_docs.get_doc_meta(doc_id)["filename"]
    return _load_standalone_study_html_cached(doc_id, _study_bundle_sig(filename))


@st.cache_data
def _load_standalone_exam_html_cached(
    filename: str,
    bundle_sig: tuple[tuple[int, int], tuple[int, int], tuple[int, int]],
) -> str:
    _ = bundle_sig
    return study_docs.load_standalone_html_file(filename)


def load_standalone_exam_html(filename: str) -> str:
    return _load_standalone_exam_html_cached(filename, _study_bundle_sig(filename))


@st.cache_data
def run_study_search(keyword: str) -> list[dict[str, str]]:
    return study_docs.search_study_docs(keyword)


def _restore_int_answer_map(raw: Any, q_by_id: dict[int, dict[str, Any]]) -> dict[int, str]:
    if not isinstance(raw, dict):
        return {}
    out: dict[int, str] = {}
    for k, v in raw.items():
        if str(k).isdigit() and v in ("a", "b", "c", "d"):
            qid = int(k)
            if qid in q_by_id:
                out[qid] = str(v)
    return out


def _build_active_session_payload() -> dict[str, Any]:
    return {
        "nav_mode": st.session_state.get("nav_mode", _VALID_NAV_MODES[0]),
        "study_doc_id": st.session_state.get("study_doc_id", study_docs.STUDY_DOCS[0]["id"]),
        "exam": {
            "ids": [int(q) for q in st.session_state.get("exam_ids", [])],
            "answers": {str(k): v for k, v in st.session_state.get("exam_answers", {}).items()},
            "recorded": {str(k): v for k, v in st.session_state.get("exam_recorded", {}).items()},
            "idx": int(st.session_state.get("exam_idx", 0)),
            "submitted": bool(st.session_state.get("exam_submitted", False)),
            "start_ts": float(st.session_state.get("exam_start_ts", time.time())),
            "duration_sec": int(st.session_state.get("exam_duration_sec", 0)),
            "source_mode": str(st.session_state.get("exam_source_mode", exam_generator.MODE_BLUEPRINT)),
            "order_mode": str(st.session_state.get("exam_order_mode", "Theo thứ tự Chương 1 → 7")),
            "feedback_mode": str(
                st.session_state.get("exam_feedback_mode", "Hiện giải thích ngay sau khi chọn")
            ),
        },
        "preset": {
            "active_code": str(
                st.session_state.get("preset_active_code", exam_generator.PRESET_EXAMS[0]["code"])
            ),
            "loaded_code": st.session_state.get("preset_loaded_code"),
            "ids": [int(q) for q in st.session_state.get("preset_exam_ids", [])],
            "answers": {
                str(k): v for k, v in st.session_state.get("preset_exam_answers", {}).items()
            },
            "recorded": {
                str(k): v for k, v in st.session_state.get("preset_exam_recorded", {}).items()
            },
            "idx": int(st.session_state.get("preset_exam_idx", 0)),
            "submitted": bool(st.session_state.get("preset_exam_submitted", False)),
            "start_ts": float(st.session_state.get("preset_exam_start_ts", time.time())),
            "duration_sec": int(st.session_state.get("preset_exam_duration_sec", 0)),
            "order_mode": str(
                st.session_state.get("preset_exam_order_mode", "Giữ nguyên thứ tự đề gốc")
            ),
            "feedback_mode": str(
                st.session_state.get("preset_exam_feedback_mode", "Hiện giải thích ngay sau khi chọn")
            ),
        },
    }


def _persist_active_session() -> None:
    payload = _build_active_session_payload()
    if payload != st.session_state.get("_last_saved_session"):
        progress_store.save_active_session(payload)
        st.session_state["_last_saved_session"] = payload


def _init_session_state(q_by_id: dict[int, dict[str, Any]] | None = None) -> None:
    q_lookup = q_by_id or {}
    if "_session_initialized" not in st.session_state:
        saved = progress_store.load_active_session()
        restored_in_progress = False
        if saved:
            nav_mode = saved.get("nav_mode")
            if nav_mode in _VALID_NAV_MODES:
                st.session_state.nav_mode = nav_mode

            doc_id = saved.get("study_doc_id")
            if doc_id in study_docs.STUDY_DOC_BY_ID:
                st.session_state.study_doc_id = doc_id

            exam_saved = saved.get("exam")
            if isinstance(exam_saved, dict):
                e_ids = [
                    int(q)
                    for q in exam_saved.get("ids", [])
                    if isinstance(q, int) and q in q_lookup
                ]
                if e_ids:
                    e_idx = min(max(0, int(exam_saved.get("idx", 0))), len(e_ids) - 1)
                    e_ans = _restore_int_answer_map(exam_saved.get("answers"), q_lookup)
                    e_rec = _restore_int_answer_map(exam_saved.get("recorded"), q_lookup)
                    st.session_state.exam_ids = e_ids
                    st.session_state.exam_answers = e_ans
                    st.session_state.exam_recorded = e_rec
                    st.session_state.exam_idx = e_idx
                    st.session_state.exam_jump_select = e_idx
                    st.session_state.exam_submitted = bool(exam_saved.get("submitted", False))
                    st.session_state.exam_start_ts = float(exam_saved.get("start_ts", time.time()))
                    st.session_state.exam_duration_sec = int(exam_saved.get("duration_sec", 0))
                    if exam_saved.get("source_mode") in exam_generator.EXAM_SOURCE_MODES:
                        st.session_state.exam_source_mode = exam_saved["source_mode"]
                    if isinstance(exam_saved.get("order_mode"), str):
                        st.session_state.exam_order_mode = exam_saved["order_mode"]
                    if exam_saved.get("feedback_mode") in (
                        "Hiện giải thích ngay sau khi chọn",
                        "Nộp bài mới chấm & hiện giải thích",
                    ):
                        st.session_state.exam_feedback_mode = exam_saved["feedback_mode"]
                    if e_ans and not st.session_state.exam_submitted:
                        restored_in_progress = True

            preset_saved = saved.get("preset")
            if isinstance(preset_saved, dict):
                active_code = preset_saved.get("active_code")
                loaded_code = preset_saved.get("loaded_code")
                valid_codes = set(exam_generator.PRESET_EXAM_BY_CODE.keys())
                if active_code in valid_codes:
                    st.session_state.preset_active_code = active_code
                    st.session_state.preset_exam_code = active_code
                p_ids = [
                    int(q)
                    for q in preset_saved.get("ids", [])
                    if isinstance(q, int) and q in q_lookup
                ]
                if p_ids and loaded_code in valid_codes:
                    p_idx = min(max(0, int(preset_saved.get("idx", 0))), len(p_ids) - 1)
                    p_ans = _restore_int_answer_map(preset_saved.get("answers"), q_lookup)
                    p_rec = _restore_int_answer_map(preset_saved.get("recorded"), q_lookup)
                    st.session_state.preset_loaded_code = loaded_code
                    st.session_state.preset_exam_ids = p_ids
                    st.session_state.preset_exam_answers = p_ans
                    st.session_state.preset_exam_recorded = p_rec
                    st.session_state.preset_exam_idx = p_idx
                    st.session_state.preset_exam_jump_select = p_idx
                    st.session_state.preset_exam_submitted = bool(
                        preset_saved.get("submitted", False)
                    )
                    st.session_state.preset_exam_start_ts = float(
                        preset_saved.get("start_ts", time.time())
                    )
                    st.session_state.preset_exam_duration_sec = int(
                        preset_saved.get("duration_sec", 0)
                    )
                    if isinstance(preset_saved.get("order_mode"), str):
                        st.session_state.preset_exam_order_mode = preset_saved["order_mode"]
                    if preset_saved.get("feedback_mode") in (
                        "Hiện giải thích ngay sau khi chọn",
                        "Nộp bài mới chấm & hiện giải thích",
                    ):
                        st.session_state.preset_exam_feedback_mode = preset_saved["feedback_mode"]
                    if p_ans and not st.session_state.preset_exam_submitted:
                        restored_in_progress = True

        st.session_state._session_initialized = True
        if restored_in_progress:
            st.toast(
                "Đã tự động khôi phục tiến trình làm bài gần nhất!",
                icon=":material/restore:",
            )

    if "exam_ids" not in st.session_state:
        st.session_state.exam_ids = []
    if "exam_answers" not in st.session_state:
        st.session_state.exam_answers = {}
    if "exam_recorded" not in st.session_state:
        st.session_state.exam_recorded = {}
    if "exam_idx" not in st.session_state:
        st.session_state.exam_idx = 0
    if "exam_jump_select" not in st.session_state:
        st.session_state.exam_jump_select = st.session_state.exam_idx
    if "exam_submitted" not in st.session_state:
        st.session_state.exam_submitted = False
    if "exam_start_ts" not in st.session_state:
        st.session_state.exam_start_ts = time.time()
    if "exam_duration_sec" not in st.session_state:
        st.session_state.exam_duration_sec = 0
    if "exam_source_mode" not in st.session_state:
        st.session_state.exam_source_mode = exam_generator.MODE_BLUEPRINT
    if "exam_order_mode" not in st.session_state:
        st.session_state.exam_order_mode = "Theo thứ tự Chương 1 → 7"
    if "exam_feedback_mode" not in st.session_state:
        st.session_state.exam_feedback_mode = "Hiện giải thích ngay sau khi chọn"
    if "review_checked" not in st.session_state:
        st.session_state.review_checked = {}
    if "review_revealed" not in st.session_state:
        st.session_state.review_revealed = set()
    if "review_page" not in st.session_state:
        st.session_state.review_page = 1
    if "rev_page_input" not in st.session_state:
        st.session_state.rev_page_input = 1
    if "study_doc_id" not in st.session_state:
        st.session_state.study_doc_id = study_docs.STUDY_DOCS[0]["id"]
    if "preset_active_code" not in st.session_state:
        st.session_state.preset_active_code = exam_generator.PRESET_EXAMS[0]["code"]
    if "preset_exam_code" not in st.session_state:
        st.session_state.preset_exam_code = st.session_state.preset_active_code
    if "preset_loaded_code" not in st.session_state:
        st.session_state.preset_loaded_code = None
    if "preset_exam_ids" not in st.session_state:
        st.session_state.preset_exam_ids = []
    if "preset_exam_answers" not in st.session_state:
        st.session_state.preset_exam_answers = {}
    if "preset_exam_recorded" not in st.session_state:
        st.session_state.preset_exam_recorded = {}
    if "preset_exam_idx" not in st.session_state:
        st.session_state.preset_exam_idx = 0
    if "preset_exam_jump_select" not in st.session_state:
        st.session_state.preset_exam_jump_select = 0
    if "preset_exam_submitted" not in st.session_state:
        st.session_state.preset_exam_submitted = False
    if "preset_exam_start_ts" not in st.session_state:
        st.session_state.preset_exam_start_ts = time.time()
    if "preset_exam_duration_sec" not in st.session_state:
        st.session_state.preset_exam_duration_sec = 0
    if "preset_exam_order_mode" not in st.session_state:
        st.session_state.preset_exam_order_mode = "Giữ nguyên thứ tự đề gốc"
    if "preset_exam_feedback_mode" not in st.session_state:
        st.session_state.preset_exam_feedback_mode = "Hiện giải thích ngay sau khi chọn"


def _start_new_exam(
    questions: list[dict[str, Any]],
    progress: dict[str, Any],
    blueprint: dict[str, Any],
    source_mode: str,
    order_mode: str,
) -> None:
    shuffle_order = order_mode == "Trộn ngẫu nhiên 50 câu"
    exam_ids = exam_generator.build_exam_50(
        questions=questions,
        progress=progress,
        blueprint=blueprint,
        source_mode=source_mode,
        shuffle_order=shuffle_order,
    )
    st.session_state.exam_ids = exam_ids
    st.session_state.exam_answers = {}
    st.session_state.exam_recorded = {}
    st.session_state.exam_idx = 0
    st.session_state.exam_jump_select = 0
    st.session_state.exam_submitted = False
    st.session_state.exam_start_ts = time.time()
    st.session_state.exam_duration_sec = 0
    st.session_state.exam_source_mode = source_mode
    st.session_state.exam_order_mode = order_mode
    for qid in exam_ids:
        key = f"exam_radio_{qid}"
        if key in st.session_state:
            del st.session_state[key]


def _start_preset_exam(
    questions: list[dict[str, Any]],
    exam_code: str,
    order_mode: str,
) -> None:
    shuffle_order = order_mode == "Trộn ngẫu nhiên câu hỏi"
    old_ids = st.session_state.get("preset_exam_ids", [])
    exam_ids = exam_generator.build_preset_exam(
        questions=questions,
        exam_code=exam_code,
        shuffle_order=shuffle_order,
    )
    st.session_state.preset_loaded_code = exam_code
    st.session_state.preset_exam_ids = exam_ids
    st.session_state.preset_exam_answers = {}
    st.session_state.preset_exam_recorded = {}
    st.session_state.preset_exam_idx = 0
    st.session_state.preset_exam_jump_select = 0
    st.session_state.preset_exam_submitted = False
    st.session_state.preset_exam_start_ts = time.time()
    st.session_state.preset_exam_duration_sec = 0
    st.session_state.preset_exam_order_mode = order_mode
    for qid in set(old_ids) | set(exam_ids):
        key = f"preset_radio_{qid}"
        if key in st.session_state:
            del st.session_state[key]


def _format_duration(seconds: int) -> str:
    mins, secs = divmod(max(0, int(seconds)), 60)
    return f"{mins:02d}:{secs:02d}"


def _render_question_image(q: dict[str, Any]) -> None:
    img_name = q.get("image")
    if not img_name:
        return
    img_path = (IMAGES_DIR / str(img_name)).resolve()
    if img_path.parent != IMAGES_DIR.resolve() or not img_path.is_file():
        return
    st.image(
        str(img_path),
        width="stretch",
        alt=f"Sơ đồ ERD/EERD minh họa câu hỏi #{q['id']}",
    )


def _source_badge_text(q: dict[str, Any]) -> str:
    src = q.get("question_source")
    if src == "hk261_exams":
        code = q.get("exam_code", "")
        return f"Bộ đề HK261 ({code})" if code else "Bộ đề HK261"
    if src == "supplemental":
        return "Bổ sung HK261"
    return "PDF đã chuẩn hóa"


def _render_result_and_explanation(q: dict[str, Any], chosen: str | None) -> None:
    correct_key = q["answer"]
    correct_text = q["options"][correct_key]
    if chosen == correct_key:
        st.success(
            f"Bạn chọn **[{correct_key.upper()}] {correct_text}**",
            title="Chính xác",
            icon=":material/check_circle:",
        )
    elif chosen is not None:
        chosen_text = q["options"].get(chosen, "")
        st.error(
            f"Bạn chọn **[{chosen.upper()}] {chosen_text}** — Đáp án đúng là **[{correct_key.upper()}] {correct_text}**",
            title="Chưa chính xác",
            icon=":material/cancel:",
        )
    else:
        st.warning(
            f"Bạn chưa chọn đáp án — Đáp án đúng là **[{correct_key.upper()}] {correct_text}**",
            title="Chưa trả lời",
            icon=":material/help:",
        )

    if q.get("question_source") == "hk261_exams":
        code = q.get("exam_code", "")
        source_note = f" *(Bộ đề mẫu HK261 — Mã đề {code})*" if code else " *(Bộ đề mẫu HK261)*"
    elif q.get("question_source") == "supplemental":
        source_note = " *(Câu hỏi bổ sung theo cấu trúc CauTrucDeThi HK261)*"
    elif q.get("answer_source") == "corrected":
        source_note = " *(Đáp án & diễn đạt đã hiệu đính chuẩn theo giáo trình)*"
    elif q.get("answer_source") == "supplemented":
        source_note = " *(Đáp án bổ sung theo kiến thức chuẩn)*"
    else:
        source_note = ""

    st.info(
        f"{q['explanation']}{source_note}",
        title="Giải thích câu trả lời",
        icon=":material/lightbulb:",
    )


def render_sidebar(questions: list[dict[str, Any]], progress: dict[str, Any]) -> str:
    stats = progress_store.get_summary_stats(questions, progress)
    total = stats["total_questions"]
    studied = stats["studied_count"]
    pdf_count = sum(1 for q in questions if q.get("question_source") == "pdf")
    supp_count = sum(1 for q in questions if q.get("question_source") == "supplemental")
    hk261_count = sum(1 for q in questions if q.get("question_source") == "hk261_exams")

    with st.sidebar:
        st.title(f"Ôn tập CSDL ({total} câu)")
        st.caption(f"{hk261_count} đề mẫu HK261 + {supp_count} bổ sung + {pdf_count} PDF chuẩn hóa")

        mode = st.radio(
            "Chế độ học tập",
            options=[
                "Random 50 câu",
                "Bộ đề mẫu HK261",
                "Ôn tập & Tìm kiếm",
                "Tài liệu ôn tập",
                "Tiến trình & Lịch sử",
            ],
            key="nav_mode",
        )

        st.divider()
        st.subheader("Tiến trình tổng quan")
        pct = studied / total if total > 0 else 0.0
        st.progress(pct, text=f"Đã học: {studied}/{total} câu ({pct * 100:.1f}%)")

        col1, col2 = st.columns(2)
        col1.metric("Đúng gần nhất", stats["correct_latest_count"])
        col2.metric("Sai gần nhất", stats["wrong_latest_count"])

        col3, col4 = st.columns(2)
        col3.metric("Đánh dấu sao", stats["bookmarked_count"])
        col4.metric("Độ chính xác", f"{stats['accuracy_percent']}%")

        history = progress.get("exam_history", [])
        if history:
            latest = history[-1]
            st.caption(
                f"Đề 50 câu gần nhất: **{latest['score']}/{latest['total']}** ({latest['percent']}%)"
            )

    return mode


def _render_exam_runner(
    *,
    prefix: str,
    state_prefix: str,
    q_by_id: dict[int, dict[str, Any]],
    progress: dict[str, Any],
    blueprint: dict[str, Any],
    time_limit_minutes: int,
    history_mode_label: str,
    result_title: str,
    show_blueprint_expander: bool = True,
) -> None:
    ids_key = f"{state_prefix}_ids"
    answers_key = f"{state_prefix}_answers"
    recorded_key = f"{state_prefix}_recorded"
    idx_key = f"{state_prefix}_idx"
    jump_key = f"{state_prefix}_jump_select"
    submitted_key = f"{state_prefix}_submitted"
    start_ts_key = f"{state_prefix}_start_ts"
    duration_key = f"{state_prefix}_duration_sec"
    feedback_key = f"{state_prefix}_feedback_mode"

    exam_ids: list[int] = st.session_state[ids_key]
    exam_answers: dict[int, str] = st.session_state[answers_key]
    answered_count = sum(1 for qid in exam_ids if qid in exam_answers)
    st.progress(
        answered_count / len(exam_ids),
        text=f"Tiến độ đề hiện tại: {answered_count}/{len(exam_ids)} câu đã chọn đáp án",
    )

    immediate_mode = st.session_state[feedback_key] == "Hiện giải thích ngay sau khi chọn"
    submitted = st.session_state[submitted_key]

    if show_blueprint_expander:
        bp_exp = st.expander(
            "Xem phân bổ 14 mục L.O. của đề hiện tại (CauTrucDeThi HK261)",
            on_change="rerun",
            key=f"exp_bp_{prefix}",
        )
        if bp_exp.open:
            sec_rows = []
            for sec in blueprint["sections"]:
                code = sec["lo_code"]
                sec_qids = [qid for qid in exam_ids if q_by_id[qid]["lo_code"] == code]
                sec_answered = sum(1 for qid in sec_qids if qid in exam_answers)
                row: dict[str, Any] = {
                    "STT": sec["stt"],
                    "Chủ đề (L.O.)": sec["lo_title"],
                    "Chuẩn đề": sec["count"],
                    "Trong đề này": len(sec_qids),
                    "Đã trả lời": sec_answered,
                }
                if immediate_mode or submitted:
                    row["Số câu đúng"] = sum(
                        1 for qid in sec_qids if exam_answers.get(qid) == q_by_id[qid]["answer"]
                    )
                sec_rows.append(row)
            st.dataframe(
                pd.DataFrame(sec_rows),
                alt="Bảng phân bổ 14 mục L.O. theo cấu trúc đề thi HK261",
                hide_index=True,
                width="stretch",
            )

    def _status_label(idx: int) -> str:
        qid = exam_ids[idx]
        chosen = exam_answers.get(qid)
        if chosen is None:
            tag = "Chưa làm"
        elif immediate_mode or submitted:
            tag = "Đúng" if chosen == q_by_id[qid]["answer"] else "Sai"
        else:
            tag = f"Đã chọn {chosen.upper()}"
        return f"Câu {idx + 1} (#{qid}) — {tag}"

    def _on_jump_change() -> None:
        st.session_state[idx_key] = int(st.session_state[jump_key])

    def _go_prev() -> None:
        st.session_state[idx_key] = max(0, st.session_state[idx_key] - 1)
        st.session_state[jump_key] = st.session_state[idx_key]

    def _go_next() -> None:
        st.session_state[idx_key] = min(len(exam_ids) - 1, st.session_state[idx_key] + 1)
        st.session_state[jump_key] = st.session_state[idx_key]

    st.session_state[jump_key] = st.session_state[idx_key]
    nav_col1, nav_col2, nav_col3, nav_col4 = st.columns([3, 1, 1, 1.4], vertical_alignment="bottom")
    nav_col1.selectbox(
        "Chuyển nhanh đến câu",
        options=list(range(len(exam_ids))),
        format_func=_status_label,
        on_change=_on_jump_change,
        key=jump_key,
    )

    nav_col2.button(
        "Câu trước",
        icon=":material/arrow_back:",
        disabled=st.session_state[idx_key] <= 0,
        on_click=_go_prev,
        width="stretch",
        key=f"btn_{prefix}_prev",
    )

    nav_col3.button(
        "Câu tiếp",
        icon=":material/arrow_forward:",
        disabled=st.session_state[idx_key] >= len(exam_ids) - 1,
        on_click=_go_next,
        width="stretch",
        key=f"btn_{prefix}_next",
    )

    if nav_col4.button(
        "Nộp bài & Chấm điểm",
        type="primary",
        icon=":material/task_alt:",
        disabled=submitted,
        width="stretch",
        key=f"btn_submit_{prefix}",
    ):
        score = 0
        for qid in exam_ids:
            q_item = q_by_id[qid]
            chosen = exam_answers.get(qid)
            if chosen is not None:
                is_corr = chosen == q_item["answer"]
                if is_corr:
                    score += 1
                if st.session_state[recorded_key].get(qid) != chosen:
                    progress_store.record_answer(qid, chosen, is_corr)
                    st.session_state[recorded_key][qid] = chosen
        duration_sec = int(time.time() - st.session_state[start_ts_key])
        st.session_state[duration_key] = duration_sec
        st.session_state[submitted_key] = True
        progress_store.record_exam(score, len(exam_ids), duration_sec, history_mode_label)
        st.rerun()

    cur_idx = st.session_state[idx_key]
    cur_qid = exam_ids[cur_idx]
    cur_q = q_by_id[cur_qid]
    q_entry = progress.get("questions", {}).get(str(cur_qid), {})
    is_bookmarked = bool(q_entry.get("bookmarked", False))

    with st.container(border=True):
        top_l, top_r = st.columns([4, 1], vertical_alignment="center")
        top_l.caption(
            f"**Câu {cur_idx + 1}/{len(exam_ids)}** (Mã câu: **#{cur_qid}** • {_source_badge_text(cur_q)}) • "
            f"**{cur_q['lo_title']}**"
        )
        bm_label = "Đã đánh dấu sao" if is_bookmarked else "Đánh dấu sao"
        bm_icon = ":material/star:" if is_bookmarked else ":material/star_border:"
        if top_r.button(bm_label, icon=bm_icon, width="stretch", key=f"bm_{prefix}_{cur_qid}"):
            progress_store.toggle_bookmark(cur_qid)
            st.rerun()

        st.subheader(cur_q["question"])
        _render_question_image(cur_q)

        opt_keys = ["a", "b", "c", "d"]
        prev_choice = exam_answers.get(cur_qid)
        default_idx = opt_keys.index(prev_choice) if prev_choice in opt_keys else None
        radio_key = f"{prefix}_radio_{cur_qid}"

        def _on_answer_change(
            _qid: int = cur_qid,
            _rkey: str = radio_key,
            _ans: dict[int, str] = exam_answers,
            _imm: bool = immediate_mode,
            _q_item: dict[str, Any] = cur_q,
        ) -> None:
            new_choice = st.session_state.get(_rkey)
            if new_choice is None or new_choice == _ans.get(_qid):
                return
            _ans[_qid] = new_choice
            if _imm:
                is_corr = new_choice == _q_item["answer"]
                progress_store.record_answer(_qid, new_choice, is_corr)
                st.session_state[recorded_key][_qid] = new_choice

        st.radio(
            "Chọn một đáp án",
            options=opt_keys,
            index=default_idx,
            format_func=lambda k: f"[{k.upper()}] {cur_q['options'][k]}",
            disabled=submitted,
            label_visibility="collapsed",
            on_change=_on_answer_change,
            key=radio_key,
        )

        if (immediate_mode and cur_qid in exam_answers) or submitted:
            _render_result_and_explanation(cur_q, exam_answers.get(cur_qid))

    if submitted:
        st.divider()
        correct_items = []
        wrong_items = []
        unanswered_items = []
        for idx, qid in enumerate(exam_ids, start=1):
            q_item = q_by_id[qid]
            chosen = exam_answers.get(qid)
            if chosen is None:
                unanswered_items.append((idx, q_item, None))
            elif chosen == q_item["answer"]:
                correct_items.append((idx, q_item, chosen))
            else:
                wrong_items.append((idx, q_item, chosen))

        total = len(exam_ids)
        score = len(correct_items)
        pct = round((score / total) * 100, 1)
        dur = st.session_state[duration_key]
        time_text = (
            f"{_format_duration(dur)} / {time_limit_minutes}:00"
            if time_limit_minutes > 0
            else _format_duration(dur)
        )

        st.subheader(result_title)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Điểm số", f"{score}/{total}")
        m2.metric("Tỷ lệ đúng", f"{pct}%")
        m3.metric("Câu sai / Bỏ trống", f"{len(wrong_items)} sai / {len(unanswered_items)} trống")
        m4.metric("Thời gian làm", time_text)

        lo_result_rows = []
        for sec in blueprint["sections"]:
            code = sec["lo_code"]
            sec_qids = [qid for qid in exam_ids if q_by_id[qid]["lo_code"] == code]
            if not sec_qids:
                continue
            sec_correct = sum(1 for qid in sec_qids if exam_answers.get(qid) == q_by_id[qid]["answer"])
            lo_result_rows.append(
                {
                    "STT": sec["stt"],
                    "Mục L.O.": sec["lo_title"],
                    "Số câu trong đề": len(sec_qids),
                    "Số câu đúng": sec_correct,
                    "Tỷ lệ đúng (%)": round((sec_correct / len(sec_qids)) * 100, 1),
                }
            )
        st.dataframe(
            pd.DataFrame(lo_result_rows),
            alt=f"Phân tích điểm theo từng mục L.O. — {history_mode_label}",
            hide_index=True,
            width="stretch",
        )

        review_targets = wrong_items + unanswered_items
        if not review_targets:
            st.success(f"Xuất sắc! MemBau trả lời đúng toàn bộ {total}/{total} câu.", title="Hoàn hảo")
        else:
            st.subheader(f"Xem lại {len(review_targets)} câu chưa đúng hoặc bỏ trống")
            for idx, q_item, chosen in review_targets:
                with st.container(border=True):
                    st.markdown(f"**Câu {idx} (#{q_item['id']})** — *{q_item['lo_title']}*")
                    st.write(q_item["question"])
                    _render_question_image(q_item)
                    _render_result_and_explanation(q_item, chosen)


def render_random_50_mode(
    questions: list[dict[str, Any]],
    q_by_id: dict[int, dict[str, Any]],
    progress: dict[str, Any],
    blueprint: dict[str, Any],
) -> None:
    st.header("Thi thử 50 câu theo cấu trúc HK261")
    time_limit = int(blueprint.get("time_limit_minutes", 90))
    st.caption(
        f"**{blueprint['title']}** • **{blueprint['total_questions']} câu** • "
        f"Thời gian chuẩn: **{time_limit} phút** — {blueprint.get('notes', '')}"
    )

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([2, 1.5, 2, 1.2], vertical_alignment="bottom")
        source_mode = c1.selectbox(
            "Nguồn chọn 50 câu",
            options=exam_generator.EXAM_SOURCE_MODES,
            key="ui_exam_source_mode",
        )
        order_mode = c2.selectbox(
            "Thứ tự câu hỏi",
            options=["Theo thứ tự Chương 1 → 7", "Trộn ngẫu nhiên 50 câu"],
            key="ui_exam_order_mode",
        )
        feedback_mode = c3.segmented_control(
            "Chế độ hiển thị đáp án",
            options=["Hiện giải thích ngay sau khi chọn", "Nộp bài mới chấm & hiện giải thích"],
            default=st.session_state.exam_feedback_mode,
            key="ui_exam_feedback_mode",
        )
        if feedback_mode is not None:
            st.session_state.exam_feedback_mode = feedback_mode

        if c4.button(
            "Tạo đề 50 câu mới",
            type="primary",
            icon=":material/shuffle:",
            width="stretch",
            key="btn_new_exam",
        ):
            _start_new_exam(questions, progress, blueprint, source_mode, order_mode)
            st.rerun()

    if not st.session_state.exam_ids:
        _start_new_exam(questions, progress, blueprint, source_mode, order_mode)

    _render_exam_runner(
        prefix="exam",
        state_prefix="exam",
        q_by_id=q_by_id,
        progress=progress,
        blueprint=blueprint,
        time_limit_minutes=time_limit,
        history_mode_label=st.session_state.exam_source_mode,
        result_title="Kết quả bài thi 50 câu",
        show_blueprint_expander=True,
    )


def render_preset_exams_mode(
    questions: list[dict[str, Any]],
    q_by_id: dict[int, dict[str, Any]],
    progress: dict[str, Any],
    blueprint: dict[str, Any],
) -> None:
    st.header("Bộ đề mẫu HK261, Đề thật HCMUT & Đề ôn chuyên đề (16 bộ đề)")
    st.caption(
        "7 mã đề chuẩn ma trận (**101–107**, 50 câu / 90 phút), **Đề ôn tập** (79 câu), "
        "**SQL_HARD** (40 câu), **ER_VISUAL** (80 câu hình ảnh), "
        "**3 đề thật HCMUT** (**HK142**, **HK202** — 40 câu; **HK211** — 60 câu), "
        "**2 đề phát triển nâng cao** (**DEV_142**, **DEV_202** — 40 câu) và "
        "**CONCEPTS** (50 câu bẫy khái niệm)."
    )

    qmap = progress.get("questions", {})
    codes = [e["code"] for e in exam_generator.PRESET_EXAMS]
    if st.session_state.preset_active_code not in codes:
        st.session_state.preset_active_code = codes[0]
    if st.session_state.preset_exam_code not in codes:
        st.session_state.preset_exam_code = st.session_state.preset_active_code

    def _format_preset(code: str) -> str:
        meta = exam_generator.PRESET_EXAM_BY_CODE[code]
        return f"{meta['label']} ({meta['count']} câu)"

    with st.container(border=True):
        c1, c2 = st.columns([2.2, 1.2], vertical_alignment="bottom")
        selected_code = c1.selectbox(
            "Chọn mã đề",
            options=codes,
            format_func=_format_preset,
            key="preset_exam_code",
        )
        st.session_state.preset_active_code = selected_code
        order_mode = c2.selectbox(
            "Thứ tự câu hỏi",
            options=["Giữ nguyên thứ tự đề gốc", "Trộn ngẫu nhiên câu hỏi"],
            key="ui_preset_order_mode",
        )

        feedback_mode = st.segmented_control(
            "Chế độ hiển thị đáp án",
            options=["Hiện giải thích ngay sau khi chọn", "Nộp bài mới chấm & hiện giải thích"],
            default=st.session_state.preset_exam_feedback_mode,
            key="ui_preset_feedback_mode",
        )
        if feedback_mode is not None:
            st.session_state.preset_exam_feedback_mode = feedback_mode

        cur_meta = exam_generator.PRESET_EXAM_BY_CODE[selected_code]
        a1, a2 = st.columns([1.2, 1.2], vertical_alignment="bottom")
        restart_clicked = a1.button(
            "Bắt đầu / Làm lại đề này",
            type="primary",
            icon=":material/replay:",
            width="stretch",
            key="btn_start_preset_exam",
        )
        standalone_html = load_standalone_exam_html(cur_meta["html_filename"])
        a2.download_button(
            "Tải đề HTML (mở Safari)",
            data=standalone_html.encode("utf-8"),
            file_name=cur_meta["html_filename"],
            mime="text/html",
            icon=":material/download:",
            width="stretch",
            key="btn_preset_download",
        )

    if (
        restart_clicked
        or not st.session_state.preset_exam_ids
        or st.session_state.preset_loaded_code != selected_code
    ):
        _start_preset_exam(questions, selected_code, order_mode)
        if restart_clicked:
            st.rerun()

    cur_meta = exam_generator.PRESET_EXAM_BY_CODE[selected_code]
    time_limit = int(cur_meta["time_limit_minutes"])
    limit_text = f"{time_limit} phút" if time_limit > 0 else "Không giới hạn thời gian"
    cur_done = sum(
        1
        for qid in st.session_state.preset_exam_ids
        if qmap.get(str(qid), {}).get("last_correct") is True
    )
    st.caption(
        f"Đang mở: **{cur_meta['label']}** • **{len(st.session_state.preset_exam_ids)} câu** • "
        f"**{limit_text}** • Đúng gần nhất: **{cur_done}/{len(st.session_state.preset_exam_ids)}**"
    )

    _render_exam_runner(
        prefix="preset",
        state_prefix="preset_exam",
        q_by_id=q_by_id,
        progress=progress,
        blueprint=blueprint,
        time_limit_minutes=time_limit,
        history_mode_label=f"Bộ đề mẫu HK261 — {cur_meta['label']}",
        result_title=f"Kết quả: {cur_meta['label']}",
        show_blueprint_expander=(selected_code in {"101", "102", "103", "104", "105", "106", "107"}),
    )


def render_review_mode(
    questions: list[dict[str, Any]],
    progress: dict[str, Any],
    blueprint: dict[str, Any],
) -> None:
    st.header("Ôn tập theo cấu trúc L.O. & Tìm kiếm câu hỏi")

    topics = ["Tất cả chủ đề"] + sorted({q["topic"] for q in questions})
    lo_options = ["Tất cả mục L.O."] + [sec["lo_title"] for sec in blueprint["sections"]]
    qmap = progress.get("questions", {})

    with st.container(border=True):
        f1, f2, f3 = st.columns([1.8, 1.3, 1.3], vertical_alignment="bottom")
        selected_lo = f1.selectbox("Lọc theo mục L.O. (HK261)", options=lo_options, key="rev_lo")
        selected_topic = f2.selectbox("Lọc theo chủ đề", options=topics, key="rev_topic")
        selected_source = f3.selectbox(
            "Nguồn câu hỏi",
            options=["Tất cả", "Bộ đề mẫu HK261", "Câu bổ sung HK261", "PDF đã chuẩn hóa"],
            key="rev_source",
        )

        f4, f5 = st.columns([1.4, 2.6], vertical_alignment="bottom")
        selected_status = f4.selectbox(
            "Trạng thái học",
            options=["Tất cả", "Chưa học", "Làm sai gần nhất", "Đúng gần nhất", "Đã đánh dấu sao"],
            key="rev_status",
        )
        keyword = f5.text_input(
            f"Tìm theo từ khóa hoặc số câu (1–{len(questions)})",
            placeholder="Ví dụ: B+-Tree, EER, 3NF, SELECT, hoặc nhập số 380",
            key="rev_keyword",
        ).strip()

    filtered: list[dict[str, Any]] = []
    kw_lower = keyword.lower()
    is_num = keyword.isdigit()

    for q in questions:
        if selected_lo != "Tất cả mục L.O." and q.get("lo_title") != selected_lo:
            continue
        if selected_topic != "Tất cả chủ đề" and q["topic"] != selected_topic:
            continue
        if selected_source == "Bộ đề mẫu HK261" and q.get("question_source") != "hk261_exams":
            continue
        if selected_source == "Câu bổ sung HK261" and q.get("question_source") != "supplemental":
            continue
        if selected_source == "PDF đã chuẩn hóa" and q.get("question_source") != "pdf":
            continue

        entry = qmap.get(str(q["id"]), {})
        attempts = int(entry.get("attempts", 0))
        last_correct = entry.get("last_correct")
        bookmarked = bool(entry.get("bookmarked", False))

        if selected_status == "Chưa học" and attempts > 0:
            continue
        if selected_status == "Làm sai gần nhất" and last_correct is not False:
            continue
        if selected_status == "Đúng gần nhất" and last_correct is not True:
            continue
        if selected_status == "Đã đánh dấu sao" and not bookmarked:
            continue

        if keyword:
            if is_num:
                if str(q["id"]) != keyword:
                    continue
            else:
                haystack = (
                    q["question"]
                    + " "
                    + " ".join(q["options"].values())
                    + " "
                    + q["explanation"]
                ).lower()
                if kw_lower not in haystack:
                    continue

        filtered.append(q)

    total_filtered = len(filtered)
    if total_filtered == 0:
        st.info("Không tìm thấy câu hỏi nào khớp với bộ lọc hiện tại.", title="Không có kết quả")
        return

    total_pages = max(1, (total_filtered + PAGE_SIZE - 1) // PAGE_SIZE)
    st.session_state.rev_page_input = min(max(1, int(st.session_state.rev_page_input)), total_pages)
    st.session_state.review_page = st.session_state.rev_page_input

    p1, p2 = st.columns([3, 1.2], vertical_alignment="bottom")
    p1.caption(f"Tìm thấy **{total_filtered}** câu hỏi (hiển thị {PAGE_SIZE} câu/trang).")
    page_num = p2.number_input(
        f"Trang (1–{total_pages})",
        min_value=1,
        max_value=total_pages,
        step=1,
        key="rev_page_input",
    )
    st.session_state.review_page = int(page_num)

    start = (st.session_state.review_page - 1) * PAGE_SIZE
    page_items = filtered[start : start + PAGE_SIZE]

    for q in page_items:
        qid = q["id"]
        entry = qmap.get(str(qid), {})
        is_bookmarked = bool(entry.get("bookmarked", False))
        attempts = int(entry.get("attempts", 0))
        if attempts == 0:
            status_text = "Chưa học"
        elif entry.get("last_correct") is True:
            status_text = f"Đúng gần nhất ({entry.get('correct', 0)}/{attempts} lần)"
        else:
            status_text = f"Sai gần nhất ({entry.get('correct', 0)}/{attempts} lần)"

        with st.container(border=True):
            h1, h2 = st.columns([4, 1], vertical_alignment="center")
            h1.caption(
                f"**Câu #{qid}** ({_source_badge_text(q)}) • {q.get('lo_title', q['topic'])} • "
                f"Trạng thái: **{status_text}**"
            )
            bm_label = "Đã đánh dấu sao" if is_bookmarked else "Đánh dấu sao"
            bm_icon = ":material/star:" if is_bookmarked else ":material/star_border:"
            if h2.button(bm_label, icon=bm_icon, width="stretch", key=f"bm_rev_{qid}"):
                progress_store.toggle_bookmark(qid)
                st.rerun()

            st.markdown(f"**{q['question']}**")
            _render_question_image(q)

            opt_keys = ["a", "b", "c", "d"]
            chosen = st.radio(
                f"Chọn đáp án cho câu {qid}",
                options=opt_keys,
                index=None,
                format_func=lambda k: f"[{k.upper()}] {q['options'][k]}",
                label_visibility="collapsed",
                key=f"rev_radio_{qid}",
            )

            b1, b2, _ = st.columns([1.3, 1.3, 2.4])
            if b1.button(
                "Kiểm tra đáp án",
                type="primary",
                icon=":material/check:",
                disabled=chosen is None,
                width="stretch",
                key=f"btn_check_{qid}",
            ):
                is_corr = chosen == q["answer"]
                progress_store.record_answer(qid, chosen, is_corr)
                st.session_state.review_checked[qid] = chosen
                st.rerun()

            if b2.button(
                "Xem giải thích",
                icon=":material/lightbulb:",
                width="stretch",
                key=f"btn_reveal_{qid}",
            ):
                if qid in st.session_state.review_revealed:
                    st.session_state.review_revealed.remove(qid)
                else:
                    st.session_state.review_revealed.add(qid)
                st.rerun()

            if qid in st.session_state.review_checked:
                _render_result_and_explanation(q, st.session_state.review_checked[qid])
            elif qid in st.session_state.review_revealed:
                correct_key = q["answer"]
                st.info(
                    f"Đáp án đúng: **[{correct_key.upper()}] {q['options'][correct_key]}**\n\n{q['explanation']}",
                    title="Đáp án & Giải thích",
                    icon=":material/lightbulb:",
                )


def render_progress_mode(
    questions: list[dict[str, Any]],
    progress: dict[str, Any],
    blueprint: dict[str, Any],
) -> None:
    st.header("Theo dõi tiến trình học & Lịch sử làm đề")
    stats = progress_store.get_summary_stats(questions, progress)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Số câu đã học", f"{stats['studied_count']}/{stats['total_questions']}")
    c2.metric("Đúng ở lần gần nhất", stats["correct_latest_count"])
    c3.metric("Sai ở lần gần nhất", stats["wrong_latest_count"])
    c4.metric("Tỷ lệ chính xác chung", f"{stats['accuracy_percent']}%")

    st.divider()
    st.subheader("Tiến độ theo 14 mục L.O. (Cấu trúc đề thi HK261)")
    lo_rows = []
    lo_stats = stats.get("lo_stats", {})
    for sec in blueprint["sections"]:
        code = sec["lo_code"]
        ls = lo_stats.get(code, {"total": 0, "studied": 0, "correct_latest": 0, "wrong_latest": 0, "bookmarked": 0})
        total_l = ls["total"]
        studied_l = ls["studied"]
        lo_rows.append(
            {
                "STT": sec["stt"],
                "Mục L.O.": sec["lo_title"],
                "Số câu trong đề": sec["count"],
                "Kho câu hỏi": total_l,
                "Đã học": studied_l,
                "Hoàn thành (%)": round((studied_l / total_l) * 100, 1) if total_l > 0 else 0.0,
                "Đúng gần nhất": ls["correct_latest"],
                "Sai gần nhất": ls["wrong_latest"],
            }
        )
    st.dataframe(
        pd.DataFrame(lo_rows),
        alt="Bảng thống kê tiến độ học theo 14 mục L.O. của đề thi HK261",
        hide_index=True,
        width="stretch",
    )

    st.divider()
    st.subheader("Tiến độ theo chủ đề")
    topic_rows = []
    for topic, ts in sorted(stats["topic_stats"].items(), key=lambda x: -x[1]["total"]):
        total_t = ts["total"]
        studied_t = ts["studied"]
        pct_t = round((studied_t / total_t) * 100, 1) if total_t > 0 else 0.0
        topic_rows.append(
            {
                "Chủ đề": topic,
                "Tổng số câu": total_t,
                "Đã học": studied_t,
                "Hoàn thành (%)": pct_t,
                "Đúng gần nhất": ts["correct_latest"],
                "Sai gần nhất": ts["wrong_latest"],
                "Đánh dấu sao": ts["bookmarked"],
            }
        )
    st.dataframe(
        pd.DataFrame(topic_rows),
        alt="Bảng thống kê tiến trình học theo 7 chủ đề Cơ sở dữ liệu",
        hide_index=True,
        width="stretch",
    )

    st.divider()
    st.subheader("Lịch sử các lần thi thử 50 câu")
    history = progress.get("exam_history", [])
    if not history:
        st.info("Chưa có bài thi 50 câu nào được nộp.", title="Chưa có lịch sử")
    else:
        hist_rows = [
            {
                "Thời gian": item.get("timestamp", "").replace("T", " "),
                "Điểm": f"{item.get('score')}/{item.get('total')}",
                "Tỷ lệ (%)": item.get("percent"),
                "Thời lượng": _format_duration(item.get("duration_sec", 0)),
                "Nguồn đề": item.get("mode", ""),
            }
            for item in reversed(history)
        ]
        st.dataframe(
            pd.DataFrame(hist_rows),
            alt="Bảng lịch sử các bài thi 50 câu đã nộp",
            hide_index=True,
            width="stretch",
        )

    st.divider()
    wrong_questions = []
    qmap = progress.get("questions", {})
    for q in questions:
        entry = qmap.get(str(q["id"]), {})
        if entry.get("last_correct") is False:
            wrong_questions.append((q, entry))

    st.subheader(f"Danh sách câu làm sai gần nhất ({len(wrong_questions)} câu)")
    if not wrong_questions:
        st.success("Hiện không có câu nào ở trạng thái làm sai gần nhất.", title="Tốt lắm")
    else:
        for q, entry in wrong_questions[:30]:
            ans = q["answer"]
            with st.expander(
                f"Câu #{q['id']} ({q.get('lo_title', q['topic'])}) — Sai {entry.get('wrong', 0)}/{entry.get('attempts', 0)} lần"
            ):
                st.write(q["question"])
                _render_question_image(q)
                st.success(
                    f"**[{ans.upper()}] {q['options'][ans]}**",
                    title="Đáp án đúng",
                )
                st.info(q["explanation"], title="Giải thích")
        if len(wrong_questions) > 30:
            st.caption(f"Đang hiển thị 30/{len(wrong_questions)} câu sai gần nhất. Dùng tab Ôn tập & Tìm kiếm để xem toàn bộ.")

    st.divider()
    with st.container(border=True):
        st.subheader("Đặt lại tiến trình học")
        st.caption("Thao tác này sẽ xóa toàn bộ thống kê số câu đã làm, đánh dấu sao và lịch sử thi thử.")
        confirm_reset = st.checkbox(
            "Tôi xác nhận muốn xóa toàn bộ tiến trình học đã lưu",
            key="confirm_reset_progress",
        )
        if st.button(
            "Reset toàn bộ tiến trình",
            icon=":material/delete_forever:",
            disabled=not confirm_reset,
            key="btn_reset_progress",
        ):
            progress_store.reset_progress()
            progress_store.clear_active_session()
            st.session_state._last_saved_session = None
            st.session_state.exam_recorded = {}
            st.session_state.exam_answers = {}
            st.session_state.preset_exam_recorded = {}
            st.session_state.preset_exam_answers = {}
            st.session_state.review_checked = {}
            st.session_state.review_revealed = set()
            st.rerun()


def _set_study_doc(doc_id: str) -> None:
    st.session_state.study_doc_id = doc_id


def render_study_guide_mode() -> None:
    st.header("Tài liệu ôn tập CSDL (HK261)")
    st.caption(
        "Bản tài liệu dark mode đơn sắc kiểu .docx — tối ưu hiển thị trên iPhone 15 Safari "
        "(công thức KaTeX, bảng cuộn ngang mượt, ẩn/hiện đáp án tự kiểm tra)."
    )

    doc_ids = [doc["id"] for doc in study_docs.STUDY_DOCS]
    if st.session_state.study_doc_id not in doc_ids:
        st.session_state.study_doc_id = doc_ids[0]

    cur_idx = doc_ids.index(st.session_state.study_doc_id)
    cur_doc = study_docs.STUDY_DOCS[cur_idx]
    prev_id = doc_ids[cur_idx - 1] if cur_idx > 0 else None
    next_id = doc_ids[cur_idx + 1] if cur_idx < len(doc_ids) - 1 else None

    with st.container(border=True):
        c_sel, c_search = st.columns([1.6, 1.4], vertical_alignment="bottom")
        c_sel.selectbox(
            "Chọn chương / tài liệu",
            options=doc_ids,
            format_func=lambda did: (
                f"{study_docs.STUDY_DOC_BY_ID[did]['title']} — "
                f"{study_docs.STUDY_DOC_BY_ID[did]['weight']}"
            ),
            key="study_doc_id",
        )
        keyword = c_search.text_input(
            "Tìm nhanh trong cả 8 tài liệu",
            placeholder="Ví dụ: BCNF, B+-Tree, HAVING, DAC...",
            key="study_search",
        ).strip()

        # Re-read in case selectbox updated session state during this rerun
        cur_idx = doc_ids.index(st.session_state.study_doc_id)
        cur_doc = study_docs.STUDY_DOCS[cur_idx]
        prev_id = doc_ids[cur_idx - 1] if cur_idx > 0 else None
        next_id = doc_ids[cur_idx + 1] if cur_idx < len(doc_ids) - 1 else None

        n1, n2, n3 = st.columns([1, 1, 1.4], vertical_alignment="bottom")
        n1.button(
            "Chương trước",
            icon=":material/arrow_back:",
            disabled=prev_id is None,
            width="stretch",
            key="btn_study_prev_top",
            on_click=_set_study_doc,
            args=(prev_id,) if prev_id else (doc_ids[0],),
        )
        n2.button(
            "Chương tiếp",
            icon=":material/arrow_forward:",
            disabled=next_id is None,
            width="stretch",
            key="btn_study_next_top",
            on_click=_set_study_doc,
            args=(next_id,) if next_id else (doc_ids[-1],),
        )
        standalone_html = load_standalone_study_html(cur_doc["id"])
        n3.download_button(
            "Tải HTML (mở Safari)",
            data=standalone_html.encode("utf-8"),
            file_name=cur_doc["filename"],
            mime="text/html",
            icon=":material/download:",
            width="stretch",
            key="btn_study_download",
        )

    if keyword:
        matches = run_study_search(keyword)
        with st.container(border=True):
            if not matches:
                st.caption(f"Không tìm thấy từ khóa \"{keyword}\" trong 8 tài liệu ôn tập.")
            else:
                st.caption(f"Tìm thấy **{len(matches)}** tài liệu khớp từ khóa \"{keyword}\":")
                for m in matches:
                    mc1, mc2 = st.columns([3.5, 1.1], vertical_alignment="center")
                    with mc1:
                        st.markdown(f"**{m['title']}**")
                        st.caption(m["snippet"])
                    mc2.button(
                        f"Mở {m['short_label']}",
                        width="stretch",
                        key=f"btn_study_jump_{m['id']}",
                        on_click=_set_study_doc,
                        args=(m["id"],),
                    )

    embedded_html = load_embedded_study_html(cur_doc["id"])
    st.iframe(
        embedded_html,
        width="stretch",
        height="content",
        alt=f"Tài liệu ôn tập {cur_doc['title']}",
    )

    b1, b2 = st.columns([1, 1], vertical_alignment="bottom")
    b1.button(
        "Chương trước",
        icon=":material/arrow_back:",
        disabled=prev_id is None,
        width="stretch",
        key="btn_study_prev_bottom",
        on_click=_set_study_doc,
        args=(prev_id,) if prev_id else (doc_ids[0],),
    )
    b2.button(
        "Chương tiếp",
        icon=":material/arrow_forward:",
        disabled=next_id is None,
        width="stretch",
        key="btn_study_next_bottom",
        on_click=_set_study_doc,
        args=(next_id,) if next_id else (doc_ids[-1],),
    )


def main() -> None:
    st.html(_DISABLE_PULL_TO_REFRESH_CSS)
    questions = load_questions()
    blueprint = load_blueprint()
    q_by_id = {q["id"]: q for q in questions}
    _init_session_state(q_by_id)
    progress = progress_store.load_progress()

    mode = render_sidebar(questions, progress)
    if mode == "Random 50 câu":
        render_random_50_mode(questions, q_by_id, progress, blueprint)
    elif mode == "Bộ đề mẫu HK261":
        render_preset_exams_mode(questions, q_by_id, progress, blueprint)
    elif mode == "Ôn tập & Tìm kiếm":
        render_review_mode(questions, progress, blueprint)
    elif mode == "Tài liệu ôn tập":
        render_study_guide_mode()
    else:
        render_progress_mode(questions, progress, blueprint)

    _persist_active_session()


main()
