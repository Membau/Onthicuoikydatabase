from __future__ import annotations

import json
import random
import tempfile
from collections import Counter
from pathlib import Path

from streamlit.testing.v1 import AppTest

import exam_generator
import progress_store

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


def test_streamlit_app() -> None:
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    blueprint = exam_generator.load_blueprint()
    q_by_id = {q["id"]: q for q in questions}
    expected_counts = {sec["lo_code"]: sec["count"] for sec in blueprint["sections"]}

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_prog = Path(tmpdir) / "progress.json"
        orig_defaults = {
            fn: fn.__defaults__
            for fn in (
                progress_store.load_progress,
                progress_store.save_progress,
                progress_store.record_answer,
                progress_store.toggle_bookmark,
                progress_store.record_exam,
                progress_store.reset_progress,
            )
        }
        try:
            progress_store.load_progress.__defaults__ = (tmp_prog,)
            progress_store.save_progress.__defaults__ = (tmp_prog,)
            progress_store.record_answer.__defaults__ = (tmp_prog,)
            progress_store.toggle_bookmark.__defaults__ = (tmp_prog,)
            progress_store.record_exam.__defaults__ = (tmp_prog,)
            progress_store.reset_progress.__defaults__ = (tmp_prog,)

            at = AppTest.from_file(str(APP_PATH), default_timeout=15).run()
            assert not at.exception, f"Initial load exception: {at.exception}"

            exam_ids = at.session_state["exam_ids"]
            assert len(exam_ids) == 50
            assert len(set(exam_ids)) == 50
            assert dict(Counter(q_by_id[qid]["lo_code"] for qid in exam_ids)) == expected_counts

            # Select an option on the first question (immediate feedback mode)
            first_qid = exam_ids[0]
            at.radio(key=f"exam_radio_{first_qid}").set_value("a").run()
            assert not at.exception
            assert first_qid in at.session_state["exam_answers"]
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

            # Switch to "Ôn tập & Tìm kiếm" and search supplemental Q380
            at.sidebar.radio(key="nav_mode").set_value("Ôn tập & Tìm kiếm").run()
            assert not at.exception
            at.text_input(key="rev_keyword").set_value("380").run()
            assert not at.exception
            at.button(key="btn_reveal_380").click().run()
            assert not at.exception
            assert len(at.info) >= 1

            # Switch to "Tiến trình & Lịch sử" -> 14-LO table, topic table, exam history table
            at.sidebar.radio(key="nav_mode").set_value("Tiến trình & Lịch sử").run()
            assert not at.exception
            assert len(at.dataframe) >= 3
        finally:
            for fn, dflt in orig_defaults.items():
                fn.__defaults__ = dflt

    print("test_streamlit_app PASSED")


if __name__ == "__main__":
    test_progress_store()
    test_blueprint_exam_generation()
    test_streamlit_app()
