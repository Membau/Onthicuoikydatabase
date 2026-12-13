from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

import progress_store

BASE_DIR = Path(__file__).resolve().parent
QUESTIONS_PATH = BASE_DIR / "data" / "questions.json"
RANDOM_EXAM_SIZE = 50
PAGE_SIZE = 10

st.set_page_config(
    page_title="Ôn tập 356 câu Trắc nghiệm CSDL",
    page_icon=":material/quiz:",
    layout="wide",
)


@st.cache_data
def load_questions() -> list[dict[str, Any]]:
    data = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    return data


def _init_session_state(questions: list[dict[str, Any]]) -> None:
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
        st.session_state.exam_source_mode = "Ngẫu nhiên trong 356 câu"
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


def _build_random_50(questions: list[dict[str, Any]], progress: dict[str, Any], source_mode: str) -> list[int]:
    all_ids = [q["id"] for q in questions]
    if source_mode == "Ưu tiên câu chưa học / làm sai":
        qmap = progress.get("questions", {})
        priority_ids = []
        other_ids = []
        for qid in all_ids:
            entry = qmap.get(str(qid))
            if not entry or int(entry.get("attempts", 0)) == 0 or entry.get("last_correct") is False:
                priority_ids.append(qid)
            else:
                other_ids.append(qid)
        random.shuffle(priority_ids)
        random.shuffle(other_ids)
        selected = (priority_ids + other_ids)[:RANDOM_EXAM_SIZE]
        random.shuffle(selected)
        return selected
    return random.sample(all_ids, k=min(RANDOM_EXAM_SIZE, len(all_ids)))


def _start_new_exam(questions: list[dict[str, Any]], progress: dict[str, Any], source_mode: str) -> None:
    exam_ids = _build_random_50(questions, progress, source_mode)
    st.session_state.exam_ids = exam_ids
    st.session_state.exam_answers = {}
    st.session_state.exam_recorded = {}
    st.session_state.exam_idx = 0
    st.session_state.exam_jump_select = 0
    st.session_state.exam_submitted = False
    st.session_state.exam_start_ts = time.time()
    st.session_state.exam_duration_sec = 0
    st.session_state.exam_source_mode = source_mode
    for qid in exam_ids:
        key = f"exam_radio_{qid}"
        if key in st.session_state:
            del st.session_state[key]


def _format_duration(seconds: int) -> str:
    mins, secs = divmod(max(0, int(seconds)), 60)
    return f"{mins:02d}:{secs:02d}"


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

    source_note = (
        " *(Đáp án bổ sung theo kiến thức chuẩn do PDF thiếu tô đỏ)*"
        if q.get("answer_source") == "supplemented"
        else ""
    )
    st.info(
        f"{q['explanation']}{source_note}",
        title="Giải thích câu trả lời",
        icon=":material/lightbulb:",
    )


def render_sidebar(questions: list[dict[str, Any]], progress: dict[str, Any]) -> str:
    stats = progress_store.get_summary_stats(questions, progress)
    total = stats["total_questions"]
    studied = stats["studied_count"]

    with st.sidebar:
        st.title("Ôn tập CSDL (356 câu)")
        st.caption("Trích xuất trực tiếp từ đề thi trắc nghiệm CSDL")

        mode = st.radio(
            "Chế độ học tập",
            options=["Random 50 câu", "Ôn tập & Tìm kiếm", "Tiến trình & Lịch sử"],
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


def render_random_50_mode(
    questions: list[dict[str, Any]],
    q_by_id: dict[int, dict[str, Any]],
    progress: dict[str, Any],
) -> None:
    st.header("Thi thử & Ôn tập Random 50 câu")

    with st.container(border=True):
        c1, c2, c3 = st.columns([2, 2, 1.3], vertical_alignment="bottom")
        source_mode = c1.selectbox(
            "Nguồn chọn 50 câu",
            options=["Ngẫu nhiên trong 356 câu", "Ưu tiên câu chưa học / làm sai"],
            key="ui_exam_source_mode",
        )
        feedback_mode = c2.segmented_control(
            "Chế độ hiển thị đáp án",
            options=["Hiện giải thích ngay sau khi chọn", "Nộp bài mới chấm & hiện giải thích"],
            default=st.session_state.exam_feedback_mode,
            key="ui_exam_feedback_mode",
        )
        if feedback_mode is not None:
            st.session_state.exam_feedback_mode = feedback_mode

        if c3.button(
            "Tạo đề 50 câu mới",
            type="primary",
            icon=":material/shuffle:",
            width="stretch",
            key="btn_new_exam",
        ):
            _start_new_exam(questions, progress, source_mode)
            st.rerun()

    if not st.session_state.exam_ids:
        _start_new_exam(questions, progress, source_mode)

    exam_ids: list[int] = st.session_state.exam_ids
    exam_answers: dict[int, str] = st.session_state.exam_answers
    answered_count = sum(1 for qid in exam_ids if qid in exam_answers)
    st.progress(
        answered_count / len(exam_ids),
        text=f"Tiến độ đề hiện tại: {answered_count}/{len(exam_ids)} câu đã chọn đáp án",
    )

    immediate_mode = st.session_state.exam_feedback_mode == "Hiện giải thích ngay sau khi chọn"
    submitted = st.session_state.exam_submitted

    # Question status selector for quick jump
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
        st.session_state.exam_idx = int(st.session_state.exam_jump_select)

    def _go_prev() -> None:
        st.session_state.exam_idx = max(0, st.session_state.exam_idx - 1)
        st.session_state.exam_jump_select = st.session_state.exam_idx

    def _go_next() -> None:
        st.session_state.exam_idx = min(len(exam_ids) - 1, st.session_state.exam_idx + 1)
        st.session_state.exam_jump_select = st.session_state.exam_idx

    st.session_state.exam_jump_select = st.session_state.exam_idx
    nav_col1, nav_col2, nav_col3, nav_col4 = st.columns([3, 1, 1, 1.4], vertical_alignment="bottom")
    nav_col1.selectbox(
        "Chuyển nhanh đến câu",
        options=list(range(len(exam_ids))),
        format_func=_status_label,
        on_change=_on_jump_change,
        key="exam_jump_select",
    )

    nav_col2.button(
        "Câu trước",
        icon=":material/arrow_back:",
        disabled=st.session_state.exam_idx <= 0,
        on_click=_go_prev,
        width="stretch",
        key="btn_exam_prev",
    )

    nav_col3.button(
        "Câu tiếp",
        icon=":material/arrow_forward:",
        disabled=st.session_state.exam_idx >= len(exam_ids) - 1,
        on_click=_go_next,
        width="stretch",
        key="btn_exam_next",
    )

    if nav_col4.button(
        "Nộp bài & Chấm điểm",
        type="primary",
        icon=":material/task_alt:",
        disabled=submitted,
        width="stretch",
        key="btn_submit_exam",
    ):
        score = 0
        for qid in exam_ids:
            q_item = q_by_id[qid]
            chosen = exam_answers.get(qid)
            if chosen is not None:
                is_corr = chosen == q_item["answer"]
                if is_corr:
                    score += 1
                if st.session_state.exam_recorded.get(qid) != chosen:
                    progress_store.record_answer(qid, chosen, is_corr)
                    st.session_state.exam_recorded[qid] = chosen
        duration_sec = int(time.time() - st.session_state.exam_start_ts)
        st.session_state.exam_duration_sec = duration_sec
        st.session_state.exam_submitted = True
        progress_store.record_exam(score, len(exam_ids), duration_sec, st.session_state.exam_source_mode)
        st.rerun()

    # Current question card
    cur_idx = st.session_state.exam_idx
    cur_qid = exam_ids[cur_idx]
    cur_q = q_by_id[cur_qid]
    q_entry = progress.get("questions", {}).get(str(cur_qid), {})
    is_bookmarked = bool(q_entry.get("bookmarked", False))

    with st.container(border=True):
        top_l, top_r = st.columns([4, 1], vertical_alignment="center")
        top_l.caption(
            f"**Câu {cur_idx + 1}/{len(exam_ids)}** (Mã đề PDF: **#{cur_qid}**) • Chủ đề: **{cur_q['topic']}**"
        )
        bm_label = "Đã đánh dấu sao" if is_bookmarked else "Đánh dấu sao"
        bm_icon = ":material/star:" if is_bookmarked else ":material/star_border:"
        if top_r.button(bm_label, icon=bm_icon, width="stretch", key=f"bm_exam_{cur_qid}"):
            progress_store.toggle_bookmark(cur_qid)
            st.rerun()

        st.subheader(cur_q["question"])

        opt_keys = ["a", "b", "c", "d"]
        prev_choice = exam_answers.get(cur_qid)
        default_idx = opt_keys.index(prev_choice) if prev_choice in opt_keys else None

        chosen_opt = st.radio(
            "Chọn một đáp án",
            options=opt_keys,
            index=default_idx,
            format_func=lambda k: f"[{k.upper()}] {cur_q['options'][k]}",
            disabled=submitted,
            label_visibility="collapsed",
            key=f"exam_radio_{cur_qid}",
        )

        if chosen_opt is not None and chosen_opt != prev_choice:
            exam_answers[cur_qid] = chosen_opt
            if immediate_mode:
                is_corr = chosen_opt == cur_q["answer"]
                progress_store.record_answer(cur_qid, chosen_opt, is_corr)
                st.session_state.exam_recorded[cur_qid] = chosen_opt
            st.rerun()

        if (immediate_mode and cur_qid in exam_answers) or submitted:
            _render_result_and_explanation(cur_q, exam_answers.get(cur_qid))

    # Exam summary after submission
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

        st.subheader("Kết quả bài thi Random 50 câu")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Điểm số", f"{score}/{total}")
        m2.metric("Tỷ lệ đúng", f"{pct}%")
        m3.metric("Câu sai / Bỏ trống", f"{len(wrong_items)} sai / {len(unanswered_items)} trống")
        m4.metric("Thời gian làm", _format_duration(st.session_state.exam_duration_sec))

        review_targets = wrong_items + unanswered_items
        if not review_targets:
            st.success("Xuất sắc! MemBau trả lời đúng toàn bộ 50/50 câu.", title="Hoàn hảo")
        else:
            st.subheader(f"Xem lại {len(review_targets)} câu chưa đúng hoặc bỏ trống")
            for idx, q_item, chosen in review_targets:
                with st.container(border=True):
                    st.markdown(f"**Câu {idx} (#{q_item['id']})** — *{q_item['topic']}*")
                    st.write(q_item["question"])
                    _render_result_and_explanation(q_item, chosen)


def render_review_mode(questions: list[dict[str, Any]], progress: dict[str, Any]) -> None:
    st.header("Ôn tập theo chủ đề & Tìm kiếm câu hỏi")

    topics = ["Tất cả chủ đề"] + sorted({q["topic"] for q in questions})
    qmap = progress.get("questions", {})

    with st.container(border=True):
        f1, f2, f3 = st.columns([1.6, 1.4, 2], vertical_alignment="bottom")
        selected_topic = f1.selectbox("Lọc theo chủ đề", options=topics, key="rev_topic")
        selected_status = f2.selectbox(
            "Trạng thái học",
            options=["Tất cả", "Chưa học", "Làm sai gần nhất", "Đúng gần nhất", "Đã đánh dấu sao"],
            key="rev_status",
        )
        keyword = f3.text_input(
            "Tìm theo từ khóa hoặc số câu (1–356)",
            placeholder="Ví dụ: 3NF, SELECT, hoặc nhập số 120",
            key="rev_keyword",
        ).strip()

    filtered: list[dict[str, Any]] = []
    kw_lower = keyword.lower()
    is_num = keyword.isdigit()

    for q in questions:
        if selected_topic != "Tất cả chủ đề" and q["topic"] != selected_topic:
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
            h1.caption(f"**Câu #{qid}** • {q['topic']} • Trạng thái: **{status_text}**")
            bm_label = "Đã đánh dấu sao" if is_bookmarked else "Đánh dấu sao"
            bm_icon = ":material/star:" if is_bookmarked else ":material/star_border:"
            if h2.button(bm_label, icon=bm_icon, width="stretch", key=f"bm_rev_{qid}"):
                progress_store.toggle_bookmark(qid)
                st.rerun()

            st.markdown(f"**{q['question']}**")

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


def render_progress_mode(questions: list[dict[str, Any]], progress: dict[str, Any]) -> None:
    st.header("Theo dõi tiến trình học & Lịch sử làm đề")
    stats = progress_store.get_summary_stats(questions, progress)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Số câu đã học", f"{stats['studied_count']}/{stats['total_questions']}")
    c2.metric("Đúng ở lần gần nhất", stats["correct_latest_count"])
    c3.metric("Sai ở lần gần nhất", stats["wrong_latest_count"])
    c4.metric("Tỷ lệ chính xác chung", f"{stats['accuracy_percent']}%")

    st.divider()
    st.subheader("Tiến độ theo từng chủ đề")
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
    st.subheader("Lịch sử các lần thi thử Random 50 câu")
    history = progress.get("exam_history", [])
    if not history:
        st.info("Chưa có bài thi Random 50 câu nào được nộp.", title="Chưa có lịch sử")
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
            alt="Bảng lịch sử các bài thi Random 50 câu đã nộp",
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
                f"Câu #{q['id']} ({q['topic']}) — Sai {entry.get('wrong', 0)}/{entry.get('attempts', 0)} lần"
            ):
                st.write(q["question"])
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
            st.session_state.exam_recorded = {}
            st.session_state.exam_answers = {}
            st.session_state.review_checked = {}
            st.session_state.review_revealed = set()
            st.rerun()


def main() -> None:
    questions = load_questions()
    q_by_id = {q["id"]: q for q in questions}
    _init_session_state(questions)
    progress = progress_store.load_progress()

    mode = render_sidebar(questions, progress)
    if mode == "Random 50 câu":
        render_random_50_mode(questions, q_by_id, progress)
    elif mode == "Ôn tập & Tìm kiếm":
        render_review_mode(questions, progress)
    else:
        render_progress_mode(questions, progress)


main()
