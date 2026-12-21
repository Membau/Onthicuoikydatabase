from __future__ import annotations

import json
import random
import tempfile
from collections import Counter
from pathlib import Path

from streamlit.testing.v1 import AppTest

import exam_generator
import progress_store
import study_docs

APP_PATH = Path(__file__).resolve().parent / "app.py"
QUESTIONS_PATH = Path(__file__).resolve().parent / "data" / "questions.json"


def test_progress_store() -> None:
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_prog = Path(tmpdir) / "progress.json"

        p0 = progress_store.load_progress(tmp_prog)
        assert p0 == {"questions": {}, "exam_history": []}

        progress_store.record_answer(1, "d", True, path=tmp_prog)
        progress_store.record_answer(2, "a", False, path=tmp_prog)
        progress_store.toggle_bookmark(2, path=tmp_prog)
        progress_store.record_exam(40, 50, 125, exam_generator.MODE_BLUEPRINT, path=tmp_prog)

        p1 = progress_store.load_progress(tmp_prog)
        stats = progress_store.get_summary_stats(questions, p1)
        assert stats["total_questions"] == len(questions)
        assert stats["studied_count"] == 2
        assert stats["correct_latest_count"] == 1
        assert stats["wrong_latest_count"] == 1
        assert stats["bookmarked_count"] == 1
        assert stats["accuracy_percent"] == 50.0
        assert "lo_1_1_db_concepts" in stats["lo_stats"]
        assert len(p1["exam_history"]) == 1

        progress_store.reset_progress(tmp_prog)
        p2 = progress_store.load_progress(tmp_prog)
        assert p2 == {"questions": {}, "exam_history": []}

        # Concurrent rapid-click stress test (10 threads writing simultaneously)
        from concurrent.futures import ThreadPoolExecutor

        def _worker(i: int) -> None:
            for j in range(5):
                opt = ("a", "b", "c", "d")[(i + j) % 4]
                progress_store.record_answer(100 + i, opt, opt == "a", path=tmp_prog)

        with ThreadPoolExecutor(max_workers=10) as pool:
            list(pool.map(_worker, range(10)))

        p3 = progress_store.load_progress(tmp_prog)
        assert len(p3["questions"]) == 10
        assert all(entry["attempts"] == 5 for entry in p3["questions"].values())
        assert not list(Path(tmpdir).glob("*.tmp")), "Leftover temp files found!"
    print("test_progress_store PASSED")


def test_blueprint_exam_generation() -> None:
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    blueprint = exam_generator.load_blueprint()
    q_by_id = {q["id"]: q for q in questions}
    expected_counts = {sec["lo_code"]: sec["count"] for sec in blueprint["sections"]}

    # Mark all but 3 questions in lo_1_1_db_concepts as already mastered (last_correct=True)
    db_concept_ids = [q["id"] for q in questions if q["lo_code"] == "lo_1_1_db_concepts"]
    mock_progress = {"questions": {}, "exam_history": []}
    for qid in db_concept_ids[3:]:
        mock_progress["questions"][str(qid)] = {"attempts": 1, "correct": 1, "wrong": 0, "last_correct": True}
    # Mark one mastered item as wrong to ensure priority picks unstudied + wrong
    mock_progress["questions"][str(db_concept_ids[0])] = {"attempts": 2, "correct": 1, "wrong": 1, "last_correct": False}

    for mode in (exam_generator.MODE_BLUEPRINT, exam_generator.MODE_BLUEPRINT_PRIORITY):
        for shuffle_flag in (False, True):
            ids = exam_generator.build_exam_50(
                questions=questions,
                progress=mock_progress,
                blueprint=blueprint,
                source_mode=mode,
                shuffle_order=shuffle_flag,
                rng=random.Random(42),
            )
            assert len(ids) == 50
            assert len(set(ids)) == 50
            actual_counts = Counter(q_by_id[qid]["lo_code"] for qid in ids)
            assert dict(actual_counts) == expected_counts, f"Mismatch in {mode}: {actual_counts}"

    # Verify priority mode picked the 3 weak/unstudied lo_1_1_db_concepts items
    priority_ids = exam_generator.build_exam_50(
        questions=questions,
        progress=mock_progress,
        blueprint=blueprint,
        source_mode=exam_generator.MODE_BLUEPRINT_PRIORITY,
        shuffle_order=False,
        rng=random.Random(7),
    )
    picked_db_concepts = {qid for qid in priority_ids if q_by_id[qid]["lo_code"] == "lo_1_1_db_concepts"}
    assert picked_db_concepts == set(db_concept_ids[:3]), f"Expected {db_concept_ids[:3]}, got {picked_db_concepts}"
    print("test_blueprint_exam_generation PASSED")


def test_study_docs() -> None:
    assert len(study_docs.STUDY_DOCS) == 8
    for doc in study_docs.STUDY_DOCS:
        for embedded in (True, False):
            rendered = study_docs.load_study_html(doc["id"], embedded=embedded)
            assert "<style>" in rendered, f"Missing inlined CSS in {doc['id']}"
            assert "<script>" in rendered, f"Missing inlined JS in {doc['id']}"
            assert 'href="assets/style.css"' not in rendered, f"Relative CSS left in {doc['id']}"
            assert 'src="assets/app.js"' not in rendered, f"Relative JS left in {doc['id']}"
            assert 'class="doc-nav"' not in rendered, f"doc-nav left in {doc['id']}"
            assert 'class="doc-pager"' not in rendered, f"doc-pager left in {doc['id']}"
            banned = "poly" + "fill.io"
            assert banned not in rendered.lower(), f"Forbidden dependency found in {doc['id']}"
            assert "renderMathInElement" in rendered, f"KaTeX runner missing in {doc['id']}"
            assert "window.addEventListener('load'" in rendered, f"KaTeX load fallback missing in {doc['id']}"

    matches = study_docs.search_study_docs("BCNF")
    match_ids = {m["id"] for m in matches}
    assert "chuong_5" in match_ids, f"Expected chuong_5 in BCNF search, got {match_ids}"
    assert "tong_hop_cheat_sheet" in match_ids, f"Expected tong_hop_cheat_sheet in BCNF search, got {match_ids}"
    assert study_docs.search_study_docs("   ") == []
    print("test_study_docs PASSED")


def test_preset_exams() -> None:
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    blueprint = exam_generator.load_blueprint()
    q_by_id = {q["id"]: q for q in questions}
    expected_counts = {sec["lo_code"]: sec["count"] for sec in blueprint["sections"]}

    assert len(exam_generator.PRESET_EXAMS) == 16
    banned = "poly" + "fill.io"
    for meta in exam_generator.PRESET_EXAMS:
        code = meta["code"]
        ids = exam_generator.build_preset_exam(questions, code, shuffle_order=False)
        assert len(ids) == meta["count"], f"{code}: expected {meta['count']}, got {len(ids)}"
        assert len(set(ids)) == meta["count"], f"{code}: duplicate IDs"
        lo_counts = Counter(q_by_id[qid]["lo_code"] for qid in ids)
        if code == "on_tap":
            assert set(lo_counts.keys()) == set(expected_counts.keys()), f"on_tap missing L.O.s: {lo_counts}"
        elif code == "sql_hard":
            assert set(lo_counts.keys()) == {"lo_3_1_sql", "lo_3_1_adv_sql"}, f"sql_hard L.O. mismatch: {lo_counts}"
        elif code == "er_visual":
            assert set(lo_counts.keys()) == {"lo_2_1_erd", "lo_2_1_eerd"}, f"er_visual L.O. mismatch: {lo_counts}"
            for qid in ids:
                assert q_by_id[qid].get("image"), f"er_visual Q{qid} missing image"
                if qid >= 855:
                    lens = [len(q_by_id[qid]["options"][k]) for k in ("a", "b", "c", "d")]
                    assert max(lens) / min(lens) <= 1.20, f"Q{qid} unequal option lengths: {lens}"
        elif code in {"hk142", "hk202", "dev_142", "dev_202", "hk211", "concepts"}:
            assert set(lo_counts.keys()).issubset(set(expected_counts.keys())), f"{code} invalid L.O.: {lo_counts}"
            if code == "concepts":
                assert set(lo_counts.keys()) == set(expected_counts.keys()), f"concepts missing L.O.s: {lo_counts}"
                for qid in ids:
                    lens = [len(q_by_id[qid]["options"][k]) for k in ("a", "b", "c", "d")]
                    assert max(lens) / min(lens) <= 1.25, f"concepts Q{qid} unequal option lengths: {lens}"
        else:
            assert dict(lo_counts) == expected_counts, f"{code} LO mismatch: {lo_counts}"

        shuffled_ids = exam_generator.build_preset_exam(questions, code, shuffle_order=True, rng=random.Random(99))
        assert set(shuffled_ids) == set(ids) and len(shuffled_ids) == len(ids)

        html_out = study_docs.load_standalone_html_file(meta["html_filename"])
        assert "<style>" in html_out, f"Missing CSS in {meta['html_filename']}"
        assert "<script>" in html_out, f"Missing JS in {meta['html_filename']}"
        assert 'href="assets/style.css"' not in html_out
        assert 'src="assets/app.js"' not in html_out
        assert 'class="doc-nav"' not in html_out
        assert 'class="doc-pager"' not in html_out
        assert banned not in html_out.lower(), f"Banned lib in {meta['html_filename']}"
        if code in {"er_visual", "hk211"}:
            assert "data:image/png;base64," in html_out, f"{code} standalone HTML must inline base64 PNGs"
            assert 'src="assets/images/' not in html_out, f"{code} HTML left relative image src"

    print("test_preset_exams PASSED")


def test_streamlit_app() -> None:
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    blueprint = exam_generator.load_blueprint()
    q_by_id = {q["id"]: q for q in questions}
    expected_counts = {sec["lo_code"]: sec["count"] for sec in blueprint["sections"]}

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_prog = Path(tmpdir) / "progress.json"
        tmp_session = Path(tmpdir) / "active_session.json"
        orig_defaults = {
            fn: fn.__defaults__
            for fn in (
                progress_store.load_progress,
                progress_store.save_progress,
                progress_store.record_answer,
                progress_store.toggle_bookmark,
                progress_store.record_exam,
                progress_store.reset_progress,
                progress_store.load_active_session,
                progress_store.save_active_session,
                progress_store.clear_active_session,
            )
        }
        try:
            progress_store.load_progress.__defaults__ = (tmp_prog,)
            progress_store.save_progress.__defaults__ = (tmp_prog,)
            progress_store.record_answer.__defaults__ = (tmp_prog,)
            progress_store.toggle_bookmark.__defaults__ = (tmp_prog,)
            progress_store.record_exam.__defaults__ = (tmp_prog,)
            progress_store.reset_progress.__defaults__ = (tmp_prog,)
            progress_store.load_active_session.__defaults__ = (tmp_session,)
            progress_store.save_active_session.__defaults__ = (tmp_session,)
            progress_store.clear_active_session.__defaults__ = (tmp_session,)

            at = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
            assert not at.exception, f"Initial load exception: {at.exception}"

            exam_ids = at.session_state["exam_ids"]
            assert len(exam_ids) == 50
            assert len(set(exam_ids)) == 50
            assert dict(Counter(q_by_id[qid]["lo_code"] for qid in exam_ids)) == expected_counts

            # Select options rapidly on the first question (immediate feedback mode)
            first_qid = exam_ids[0]
            for opt in ("a", "b", "c"):
                at.radio(key=f"exam_radio_{first_qid}").set_value(opt).run()
                assert not at.exception
                assert at.session_state["exam_answers"].get(first_qid) == opt
            assert len(at.info) >= 1

            # Navigate forward and back
            at.button(key="btn_exam_next").click().run()
            assert not at.exception
            assert at.session_state["exam_idx"] == 1
            at.button(key="btn_exam_prev").click().run()
            assert not at.exception
            assert at.session_state["exam_idx"] == 0

            # Submit exam -> per-L.O. breakdown dataframe rendered
            at.button(key="btn_submit_exam").click().run()
            assert not at.exception
            assert at.session_state["exam_submitted"] is True
            assert len(at.dataframe) >= 1
            assert len(progress_store.load_progress(tmp_prog)["exam_history"]) == 1

            # Switch to "Bộ đề mẫu HK261" -> test exam 101, answer Q1, switch to on_tap (79), submit
            at.sidebar.radio(key="nav_mode").set_value("Bộ đề mẫu HK261").run()
            assert not at.exception, f"Preset exams load exception: {at.exception}"
            assert len(at.session_state["preset_exam_ids"]) == 50
            assert at.session_state["preset_loaded_code"] == "101"
            p_first = at.session_state["preset_exam_ids"][0]
            at.radio(key=f"preset_radio_{p_first}").set_value("a").run()
            assert not at.exception
            assert p_first in at.session_state["preset_exam_answers"]

            at.selectbox(key="preset_exam_code").set_value("on_tap").run()
            assert not at.exception, f"Preset switch to on_tap exception: {at.exception}"
            assert at.session_state["preset_loaded_code"] == "on_tap"
            assert len(at.session_state["preset_exam_ids"]) == 79

            at.selectbox(key="preset_exam_code").set_value("sql_hard").run()
            assert not at.exception, f"Preset switch to sql_hard exception: {at.exception}"
            assert at.session_state["preset_loaded_code"] == "sql_hard"
            assert len(at.session_state["preset_exam_ids"]) == 40

            at.selectbox(key="preset_exam_code").set_value("er_visual").run()
            assert not at.exception, f"Preset switch to er_visual exception: {at.exception}"
            assert at.session_state["preset_loaded_code"] == "er_visual"
            assert len(at.session_state["preset_exam_ids"]) == 80

            # Regression check: answering questions correctly must NOT reset preset_exam_code to "101"
            for step in range(3):
                cur_qid = at.session_state["preset_exam_ids"][step]
                correct_opt = q_by_id[cur_qid]["answer"]
                at.radio(key=f"preset_radio_{cur_qid}").set_value(correct_opt).run()
                assert not at.exception
                assert at.session_state["preset_exam_code"] == "er_visual", (
                    f"Step {step}: preset_exam_code jumped to {at.session_state['preset_exam_code']}"
                )
                assert at.session_state["preset_loaded_code"] == "er_visual"
                assert len(at.session_state["preset_exam_ids"]) == 80
                if step < 2:
                    at.button(key="btn_preset_next").click().run()
                    assert not at.exception
                    assert at.session_state["preset_exam_code"] == "er_visual"

            for extra_code, expected_len in (
                ("hk142", 40),
                ("hk202", 40),
                ("dev_142", 40),
                ("dev_202", 40),
                ("hk211", 60),
                ("concepts", 50),
            ):
                at.selectbox(key="preset_exam_code").set_value(extra_code).run()
                assert not at.exception, f"Preset switch to {extra_code} exception: {at.exception}"
                assert at.session_state["preset_loaded_code"] == extra_code
                assert len(at.session_state["preset_exam_ids"]) == expected_len

            at.button(key="btn_submit_preset").click().run()
            assert not at.exception, f"Preset submit exception: {at.exception}"
            assert at.session_state["preset_exam_submitted"] is True
            assert len(progress_store.load_progress(tmp_prog)["exam_history"]) == 2

            # Switch to "Ôn tập & Tìm kiếm" and search supplemental Q380
            at.sidebar.radio(key="nav_mode").set_value("Ôn tập & Tìm kiếm").run()
            assert not at.exception
            at.text_input(key="rev_keyword").set_value("380").run()
            assert not at.exception
            at.button(key="btn_reveal_380").click().run()
            assert not at.exception
            assert len(at.info) >= 1

            # Switch to "Tài liệu ôn tập", switch chapter, and search "BCNF"
            at.sidebar.radio(key="nav_mode").set_value("Tài liệu ôn tập").run()
            assert not at.exception, f"Study guide load exception: {at.exception}"
            at.selectbox(key="study_doc_id").set_value("tong_hop_cheat_sheet").run()
            assert not at.exception, f"Study doc select exception: {at.exception}"
            at.text_input(key="study_search").set_value("BCNF").run()
            assert not at.exception, f"Study doc search exception: {at.exception}"
            at.button(key="btn_study_jump_chuong_5").click().run()
            assert not at.exception, f"Study doc jump exception: {at.exception}"
            assert at.session_state["study_doc_id"] == "chuong_5"

            # Switch to "Tiến trình & Lịch sử" -> 14-LO table, topic table, exam history table
            at.sidebar.radio(key="nav_mode").set_value("Tiến trình & Lịch sử").run()
            assert not at.exception
            assert len(at.dataframe) >= 3

            # Simulate accidental mobile reload mid-exam on CONCEPTS
            at.sidebar.radio(key="nav_mode").set_value("Bộ đề mẫu HK261").run()
            at.selectbox(key="preset_exam_code").set_value("concepts").run()
            assert not at.exception
            c_ids = at.session_state["preset_exam_ids"]
            q0, q1 = c_ids[0], c_ids[1]
            at.radio(key=f"preset_radio_{q0}").set_value("b").run()
            at.button(key="btn_preset_next").click().run()
            at.radio(key=f"preset_radio_{q1}").set_value("d").run()
            at.button(key="btn_preset_next").click().run()
            assert at.session_state["preset_exam_idx"] == 2

            # Fresh AppTest instance = wiped session_state after browser pull-to-refresh
            at_reloaded = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
            assert not at_reloaded.exception, f"Reload exception: {at_reloaded.exception}"
            assert at_reloaded.session_state["nav_mode"] == "Bộ đề mẫu HK261"
            assert at_reloaded.session_state["preset_exam_code"] == "concepts"
            assert at_reloaded.session_state["preset_loaded_code"] == "concepts"
            assert at_reloaded.session_state["preset_exam_idx"] == 2
            restored_ans = at_reloaded.session_state["preset_exam_answers"]
            assert restored_ans.get(q0) == "b"
            assert restored_ans.get(q1) == "d"
            assert at_reloaded.session_state["preset_exam_submitted"] is False
        finally:
            for fn, dflt in orig_defaults.items():
                fn.__defaults__ = dflt

    print("test_streamlit_app PASSED")


if __name__ == "__main__":
    test_progress_store()
    test_blueprint_exam_generation()
    test_study_docs()
    test_preset_exams()
    test_streamlit_app()
