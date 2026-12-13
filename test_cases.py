"""
test_cases.py
Structured Test Scenarios for Selective Repeat Buffer Management Model

Provides the 7 core test scenarios for the Selective Repeat Buffer Management Model:
1. Normal frame delivery
2. Out-of-order frame delivery
3. Duplicate frame detection
4. Delayed missing frame arrival
5. Empty input
6. Invalid frame number
7. Receiver window boundary conditions

Each test case compares expected results against the actual output produced by
`receiver.run_simulation()`.
"""

from typing import Any, Dict, List
from receiver import run_simulation


TEST_SCENARIOS: List[Dict[str, Any]] = [
    {
        "id": "TC-01",
        "name": "Normal frame delivery",
        "description": "Frames arrive sequentially in the exact expected order.",
        "input": "1, 2, 3, 4",
        "window_size": 4,
        "expected": {
            "valid": True,
            "delivered_frames": [1, 2, 3, 4],
            "buffer": [],
            "missing_frames": [],
            "duplicate_frames": [],
            "out_of_window_frames": [],
            "ack_history": ["ACK 1", "ACK 2", "ACK 3", "ACK 4"],
        },
        "expected_summary": "Delivered: [1, 2, 3, 4] | Buffer: [] | ACKs: ACK 1..4",
    },
    {
        "id": "TC-02",
        "name": "Out-of-order frame delivery",
        "description": "Out-of-order example: Frame 1 delivers immediately, 3 & 4 buffer, Frame 2 triggers ordered delivery.",
        "input": "1, 3, 4, 2",
        "window_size": 4,
        "expected": {
            "valid": True,
            "delivered_frames": [1, 2, 3, 4],
            "buffer": [],
            "missing_frames": [],
            "duplicate_frames": [],
            "out_of_window_frames": [],
            "ack_history": ["ACK 1", "ACK 3", "ACK 4", "ACK 2"],
        },
        "expected_summary": "Delivered: [1, 2, 3, 4] | Buffer: [] | ACKs: ACK 1, 3, 4, 2",
    },
    {
        "id": "TC-03",
        "name": "Duplicate frame detection",
        "description": "Frame 3 (already buffered) and Frame 1 (already delivered) arrive again; ACKed without double delivery.",
        "input": "1, 3, 3, 1, 2",
        "window_size": 4,
        "expected": {
            "valid": True,
            "delivered_frames": [1, 2, 3],
            "buffer": [],
            "missing_frames": [],
            "duplicate_frames": [3, 1],
            "out_of_window_frames": [],
            "ack_history": ["ACK 1", "ACK 3", "ACK 3", "ACK 1", "ACK 2"],
        },
        "expected_summary": "Delivered: [1, 2, 3] | Duplicates: [3, 1] | Re-ACKed without double delivery",
    },
    {
        "id": "TC-04",
        "name": "Delayed missing frame arrival",
        "description": "Frames 2, 3, 4 wait in buffer while Frame 1 is missing; Frame 1 arrives last and flushes all 4.",
        "input": "2, 3, 4, 1",
        "window_size": 4,
        "expected": {
            "valid": True,
            "delivered_frames": [1, 2, 3, 4],
            "buffer": [],
            "missing_frames": [],
            "duplicate_frames": [],
            "out_of_window_frames": [],
            "ack_history": ["ACK 2", "ACK 3", "ACK 4", "ACK 1"],
        },
        "expected_summary": "Delivered: [1, 2, 3, 4] | Buffer flushed once Frame 1 arrives",
    },
    {
        "id": "TC-05",
        "name": "Empty input",
        "description": "Empty input string is gracefully rejected with a helpful validation message.",
        "input": "",
        "window_size": 4,
        "expected": {
            "valid": False,
        },
        "expected_summary": "Validation Error (Input cannot be empty)",
    },
    {
        "id": "TC-06",
        "name": "Invalid frame number",
        "description": "Negative numbers, zero, or non-numeric characters are rejected cleanly.",
        "input": "1, -2, abc, 0",
        "window_size": 4,
        "expected": {
            "valid": False,
        },
        "expected_summary": "Validation Error (Invalid frame numbers: -2, abc, 0)",
    },
    {
        "id": "TC-07",
        "name": "Receiver window boundary conditions",
        "description": (
            "With Window=4 ([1..4]): Frame 4 (upper boundary) is buffered; Frame 5 (beyond window) is discarded; "
            "once 1, 2, 3 arrive and slide window to [5..8], retransmitted Frame 5 is accepted and delivered."
        ),
        "input": "4, 5, 1, 2, 3, 5",
        "window_size": 4,
        "expected": {
            "valid": True,
            "delivered_frames": [1, 2, 3, 4, 5],
            "buffer": [],
            "missing_frames": [],
            "duplicate_frames": [],
            "out_of_window_frames": [5],
            "ack_history": ["ACK 4", "ACK 1", "ACK 2", "ACK 3", "ACK 5"],
        },
        "expected_summary": "First Frame 5 discarded (out of window); after window slides, Delivered: [1, 2, 3, 4, 5]",
    },
]


def evaluate_test_case(scenario: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute one test scenario against the Selective Repeat simulator and
    compare expected vs actual results.
    """
    actual = run_simulation(scenario["input"], window_size=scenario["window_size"])
    expected = scenario["expected"]

    passed = True
    for key, expected_val in expected.items():
        if actual.get(key) != expected_val:
            passed = False
            break

    if actual.get("valid"):
        actual_summary = (
            f"Delivered: {actual['delivered_frames']} | "
            f"Buffer: {actual['buffer']} | "
            f"Duplicates: {actual['duplicate_frames']} | "
            f"Discarded: {actual['out_of_window_frames']} | "
            f"ACKs: {', '.join(actual['ack_history'])}"
        )
    else:
        actual_summary = f"Validation Error: {actual.get('error', 'Unknown error')}"

    return {
        "id": scenario["id"],
        "name": scenario["name"],
        "description": scenario["description"],
        "input": scenario["input"] if scenario["input"] else "(empty)",
        "window_size": scenario["window_size"],
        "expected_summary": scenario["expected_summary"],
        "actual_summary": actual_summary,
        "passed": passed,
        "actual_result": actual,
        "valid_input": bool(actual.get("valid")),
    }


def run_all_test_cases() -> List[Dict[str, Any]]:
    """Run all 7 test scenarios and return their evaluation reports."""
    return [evaluate_test_case(case) for case in TEST_SCENARIOS]
