"""
tests/test_app_ui.py
End-to-end UI tests for app.py using Streamlit's AppTest harness.
Verifies every button, input validation, step slider, and test case panel.
"""

import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_PATH = str(PROJECT_ROOT / "app.py")


def test_app_initial_load_and_start_simulation():
    at = AppTest.from_file(APP_PATH, default_timeout=10)
    at.run()
    assert not at.exception

    # Verify course heading, module, project title, USN, and absence of assignment numbers
    markdown_text = "\n".join(m.value for m in at.markdown)
    assert "Computer Networks" in markdown_text
    assert "Module 2: Data Link Layer &amp; Medium Access Control" in markdown_text
    assert "Selective Repeat Buffer Management Model" in markdown_text
    assert "1OX24CS093" in markdown_text
    assert "Assignment No." not in markdown_text
    assert "Student No." not in markdown_text

    # Default input is "1, 3, 4, 2" and window size is 4
    assert at.text_input[0].value == "1, 3, 4, 2"
    assert at.number_input[0].value == 4

    # Click Start Simulation
    start_btn = [b for b in at.button if "Start Simulation" in b.label][0]
    start_btn.click().run()
    assert not at.exception

    # Verify metrics & dataframe rendered
    assert len(at.metric) == 5
    assert at.metric[0].value == "4"  # Incoming frames
    assert at.metric[1].value == "4"  # Delivered frames
    assert at.metric[2].value == "0"  # Currently buffered
    assert len(at.dataframe) == 1

    # Scrub step slider back to Step 2 and Step 3 (where frames 3 and 4 are buffered)
    assert len(at.slider) == 1
    at.slider[0].set_value(3).run()
    assert not at.exception


def test_app_sample_test_cases_and_load_in_app():
    at = AppTest.from_file(APP_PATH, default_timeout=10)
    at.run()
    assert not at.exception

    # Toggle Sample Test Cases
    tc_btn = [b for b in at.button if "Sample Test Cases" in b.label][0]
    tc_btn.click().run()
    assert not at.exception
    assert any("7 / 7 scenarios passed" in s.value for s in at.success)

    # Click "Run in App" for TC-07 (Receiver window boundary conditions)
    run_tc07 = [b for b in at.button if b.key == "load_TC-07"][0]
    run_tc07.click().run()
    assert not at.exception
    assert at.text_input[0].value == "4, 5, 1, 2, 3, 5"
    assert at.metric[1].value == "5"  # Delivered 1,2,3,4,5


def test_app_reset_and_load_example_and_invalid_input():
    at = AppTest.from_file(APP_PATH, default_timeout=10)
    at.run()

    # Click Reset
    reset_btn = [b for b in at.button if "Reset" in b.label][0]
    reset_btn.click().run()
    assert not at.exception
    assert at.text_input[0].value == ""
    assert len(at.metric) == 0

    # Click Start Simulation with empty input -> should show validation error cleanly
    start_btn = [b for b in at.button if "Start Simulation" in b.label][0]
    start_btn.click().run()
    assert not at.exception
    assert len(at.error) == 1
    assert "empty" in at.error[0].value.lower()

    # Click Load Example (1, 3, 4, 2)
    example_btn = [b for b in at.button if "Load Example" in b.label][0]
    example_btn.click().run()
    assert not at.exception
    assert at.text_input[0].value == "1, 3, 4, 2"
    assert len(at.metric) == 5
    assert at.metric[1].value == "4"
