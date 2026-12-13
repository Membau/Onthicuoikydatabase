from __future__ import annotations

import json
import tempfile
from pathlib import Path

from streamlit.testing.v1 import AppTest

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
        progress_store.record_exam(40, 50, 125, "Ngẫu nhiên trong 356 câu", path=tmp_prog)

        p1 = progress_store.load_progress(tmp_prog)
        stats = progress_store.get_summary_stats(questions, p1)
        assert stats["total_questions"] == 356
        assert stats["studied_count"] == 2
        assert stats["correct_latest_count"] == 1
        assert stats["wrong_latest_count"] == 1
        assert stats["bookmarked_count"] == 1
        assert stats["accuracy_percent"] == 50.0
        assert len(p1["exam_history"]) == 1

        progress_store.reset_progress(tmp_prog)
        p2 = progress_store.load_progress(tmp_prog)
        assert p2 == {"questions": {}, "exam_history": []}
    print("test_progress_store PASSED")


def test_streamlit_app() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_prog = Path(tmpdir) / "progress.json"
        # Redirect default PROGRESS_PATH used when app calls progress_store functions without path arg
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

            # Select an option on the first question (immediate feedback mode)
            first_qid = exam_ids[0]
            at.radio(key=f"exam_radio_{first_qid}").set_value("a").run()
            assert not at.exception
            assert first_qid in at.session_state["exam_answers"]
            assert len(at.info) >= 1  # Explanation box rendered

            # Navigate to next question
            at.button(key="btn_exam_next").click().run()
            assert not at.exception
            assert at.session_state["exam_idx"] == 1

            # Submit exam
            at.button(key="btn_submit_exam").click().run()
            assert not at.exception
            assert at.session_state["exam_submitted"] is True
            assert len(progress_store.load_progress(tmp_prog)["exam_history"]) == 1

            # Switch to "Ôn tập & Tìm kiếm"
            at.sidebar.radio(key="nav_mode").set_value("Ôn tập & Tìm kiếm").run()
            assert not at.exception
            at.text_input(key="rev_keyword").set_value("120").run()
            assert not at.exception
            at.button(key="btn_reveal_120").click().run()
            assert not at.exception
            assert len(at.info) >= 1

            # Switch to "Tiến trình & Lịch sử"
            at.sidebar.radio(key="nav_mode").set_value("Tiến trình & Lịch sử").run()
            assert not at.exception
            assert len(at.dataframe) >= 2  # Topic table and exam history table
        finally:
            for fn, dflt in orig_defaults.items():
                fn.__defaults__ = dflt

    print("test_streamlit_app PASSED")


if __name__ == "__main__":
    test_progress_store()
    test_streamlit_app()
