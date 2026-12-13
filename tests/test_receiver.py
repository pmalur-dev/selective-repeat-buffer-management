"""
tests/test_receiver.py
Automated pytest suite for Selective Repeat Buffer Management Model.
"""

import sys
from pathlib import Path

import pytest

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from receiver import SelectiveRepeatReceiver, parse_frames, run_simulation
from test_cases import run_all_test_cases


def test_parse_frames_valid_formats():
    ok1, frames1, err1 = parse_frames("1, 3, 4, 2")
    assert ok1 is True
    assert frames1 == [1, 3, 4, 2]
    assert err1 == ""

    ok2, frames2, err2 = parse_frames("1 2 3 4")
    assert ok2 is True
    assert frames2 == [1, 2, 3, 4]
    assert err2 == ""


@pytest.mark.parametrize("bad_input", ["", "   ", "\t\n"])
def test_parse_frames_empty_input(bad_input):
    ok, frames, err = parse_frames(bad_input)
    assert ok is False
    assert frames == []
    assert "empty" in err.lower()


@pytest.mark.parametrize("bad_input", ["0", "-1, 2", "1, abc, 3", "1, 2.5, 3"])
def test_parse_frames_invalid_tokens(bad_input):
    ok, frames, err = parse_frames(bad_input)
    assert ok is False
    assert frames == []
    assert "invalid" in err.lower()


def test_assignment_example_1_3_4_2():
    """Verify the exact simulation example: 1, 3, 4, 2 -> 1, 2, 3, 4."""
    result = run_simulation("1, 3, 4, 2", window_size=4)
    assert result["valid"] is True
    assert result["delivered_frames"] == [1, 2, 3, 4]
    assert result["final_sequence"] == [1, 2, 3, 4]
    assert result["buffer"] == []
    assert result["missing_frames"] == []
    assert result["ack_history"] == ["ACK 1", "ACK 3", "ACK 4", "ACK 2"]

    steps = result["steps"]
    assert len(steps) == 4
    # Step 1: Frame 1 delivered immediately
    assert steps[0].status == "delivered"
    assert steps[0].delivered_this_step == [1]
    assert steps[0].buffer_snapshot == []
    # Step 2: Frame 3 buffered, Frame 2 missing
    assert steps[1].status == "buffered"
    assert steps[1].buffer_snapshot == [3]
    assert steps[1].missing_snapshot == [2]
    # Step 3: Frame 4 buffered, Frame 2 still missing
    assert steps[2].status == "buffered"
    assert steps[2].buffer_snapshot == [3, 4]
    assert steps[2].missing_snapshot == [2]
    # Step 4: Frame 2 arrives -> 2, 3, 4 delivered in order
    assert steps[3].status == "delivered"
    assert steps[3].delivered_this_step == [2, 3, 4]
    assert steps[3].buffer_snapshot == []
    assert steps[3].missing_snapshot == []


def test_all_seven_assignment_scenarios():
    """Verify all 7 scenarios in test_cases.py pass against SelectiveRepeatReceiver."""
    reports = run_all_test_cases()
    assert len(reports) == 7
    for report in reports:
        assert report["passed"] is True, f"{report['id']} ({report['name']}) failed: {report['actual_summary']}"


def test_partial_delivery_waiting_for_missing_frame():
    """If a missing frame never arrives, buffered frames stay buffered and missing list is accurate."""
    result = run_simulation("1, 3, 4", window_size=4)
    assert result["valid"] is True
    assert result["delivered_frames"] == [1]
    assert result["buffer"] == [3, 4]
    assert result["missing_frames"] == [2]
    assert "Waiting for missing frame(s): [2]" in result["simulation_status"]


def test_window_size_one_discards_out_of_order():
    """With window size 1 (Stop-and-Wait boundary), any frame > expected_frame is out-of-window."""
    receiver = SelectiveRepeatReceiver(window_size=1)
    s1 = receiver.receive_frame(2)
    assert s1.status == "out_of_window"
    assert s1.ack_sent is None

    s2 = receiver.receive_frame(1)
    assert s2.status == "delivered"
    assert s2.ack_sent == "ACK 1"
    assert receiver.window_start == 2
    assert receiver.window_end == 2

    s3 = receiver.receive_frame(2)
    assert s3.status == "delivered"
    assert receiver.delivered == [1, 2]


def test_invalid_window_size_rejected():
    result = run_simulation("1, 2", window_size=0)
    assert result["valid"] is False
    assert "window size" in result["error"].lower()
