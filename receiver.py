"""
receiver.py
Selective Repeat ARQ - Receiver-Side Buffer Management Engine

Course: Computer Networks
Module: Module 2: Data Link Layer & Medium Access Control
Project Title: Selective Repeat Buffer Management Model
USN: 1OX24CS093

This module implements the real receiver-side Selective Repeat ARQ logic:
- Validates incoming frame sequence numbers and receiver window size.
- Accepts in-order frames and delivers them immediately.
- Stores out-of-order frames (within the receiver window) in the buffer.
- Identifies missing frames (gaps before buffered frames).
- Generates individual ACK messages for accepted and duplicate frames.
- Detects duplicate frames and re-acknowledges them without duplicate delivery.
- Discards frames outside the current receiver window.
- Flushes consecutive buffered frames in order once a missing frame arrives.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class SimulationStep:
    """Stores the complete state of the receiver after processing one incoming frame."""

    step_number: int
    incoming_frame: int
    status: str  # "delivered", "buffered", "duplicate", "out_of_window"
    status_label: str
    action_description: str
    ack_sent: Optional[str]
    window_start: int
    window_end: int
    buffer_snapshot: List[int] = field(default_factory=list)
    missing_snapshot: List[int] = field(default_factory=list)
    delivered_this_step: List[int] = field(default_factory=list)
    delivered_all_snapshot: List[int] = field(default_factory=list)
    ack_history_snapshot: List[str] = field(default_factory=list)
    duplicate_frames_snapshot: List[int] = field(default_factory=list)
    out_of_window_snapshot: List[int] = field(default_factory=list)


def parse_frames(raw_input: str) -> Tuple[bool, List[int], str]:
    """
    Parse and validate a user-entered string of frame sequence numbers.

    Accepts comma-separated and/or space-separated positive integers
    (for example: "1, 3, 4, 2" or "1 3 4 2").

    Returns:
        (is_valid, parsed_frames, error_message)
    """
    if raw_input is None or not raw_input.strip():
        return False, [], "Input cannot be empty. Please enter one or more positive frame numbers (e.g., 1, 3, 4, 2)."

    # Replace commas with spaces so both comma and space separators work seamlessly
    tokens = raw_input.replace(",", " ").split()
    if not tokens:
        return False, [], "Input cannot be empty. Please enter valid frame numbers."

    frames: List[int] = []
    invalid_tokens: List[str] = []

    for token in tokens:
        try:
            # Reject decimal numbers like "2.5" or non-numeric strings like "abc"
            value = int(token)
            if value <= 0:
                invalid_tokens.append(f"{token} (must be >= 1)")
            else:
                frames.append(value)
        except ValueError:
            invalid_tokens.append(f"{token} (not a valid integer)")

    if invalid_tokens:
        details = ", ".join(invalid_tokens)
        return (
            False,
            [],
            f"Invalid frame number(s) detected: {details}. Frame numbers must be positive integers (>= 1).",
        )

    return True, frames, ""


class SelectiveRepeatReceiver:
    """
    Simulates the receiver side of the Selective Repeat ARQ protocol.

    The receiver maintains a sliding window:
        [expected_frame, expected_frame + window_size - 1]
    Frames inside this window are either delivered immediately (if equal to
    expected_frame) or stored in the receiver buffer until missing frames arrive.
    """

    def __init__(self, window_size: int = 4, start_frame: int = 1) -> None:
        """Initialize the receiver window, buffer, and tracking histories."""
        if not isinstance(window_size, int) or window_size < 1:
            raise ValueError("Receiver window size must be an integer >= 1.")
        if not isinstance(start_frame, int) or start_frame < 1:
            raise ValueError("Starting frame number must be an integer >= 1.")

        self.window_size: int = window_size
        self.expected_frame: int = start_frame  # Lower edge of the receiver window (R_next)
        self.buffer: Set[int] = set()           # Out-of-order frames currently buffered
        self.delivered: List[int] = []          # Reconstructed frames delivered to upper layer
        self.ack_history: List[str] = []        # All ACK messages generated
        self.duplicate_frames: List[int] = []   # Duplicate frames detected
        self.out_of_window_frames: List[int] = []  # Frames discarded because outside window
        self.incoming_frames: List[int] = []    # All frames received by the simulation
        self.steps: List[SimulationStep] = []   # Detailed trace of every step

    @property
    def window_start(self) -> int:
        """Return the lower bound (inclusive) of the current receiver window."""
        return self.expected_frame

    @property
    def window_end(self) -> int:
        """Return the upper bound (inclusive) of the current receiver window."""
        return self.expected_frame + self.window_size - 1

    def get_missing_frames(self) -> List[int]:
        """
        Identify missing frames that are blocking buffered frames from delivery.

        If the buffer contains frame 3 and 4 while expected_frame is 2, then
        frame 2 is missing. If nothing is buffered, no gap has been observed yet.
        """
        if not self.buffer:
            return []

        highest_buffered = max(self.buffer)
        missing = [
            seq
            for seq in range(self.expected_frame, highest_buffered)
            if seq not in self.buffer
        ]
        return missing

    def receive_frame(self, frame: int) -> SimulationStep:
        """
        Process a single incoming frame according to Selective Repeat ARQ rules.

        Rules applied:
        1. If frame < window_start:
           It was already delivered earlier -> Duplicate frame.
           Send ACK again so the sender can advance, do NOT deliver again.
        2. If frame > window_end:
           It lies outside the receiver window -> Discard (Out-of-Window).
        3. If frame is already in self.buffer:
           It was already buffered earlier -> Duplicate frame.
           Send ACK again, do NOT buffer or deliver twice.
        4. If frame == expected_frame:
           Missing/expected frame arrived! Send ACK, deliver it, advance window,
           and deliver all consecutive buffered frames in order.
        5. Otherwise (expected_frame < frame <= window_end):
           Out-of-order frame inside window -> Store in buffer and send ACK.
        """
        if not isinstance(frame, int) or frame < 1:
            raise ValueError(f"Invalid frame number: {frame}. Frame must be a positive integer (>= 1).")

        self.incoming_frames.append(frame)
        step_num = len(self.incoming_frames)
        delivered_now: List[int] = []
        ack_msg: Optional[str] = None

        if frame < self.window_start:
            # Case 1: Already delivered earlier -> Duplicate
            status = "duplicate"
            status_label = "Duplicate (Already Delivered)"
            ack_msg = f"ACK {frame}"
            self.ack_history.append(ack_msg)
            self.duplicate_frames.append(frame)
            description = (
                f"Frame {frame} was already delivered earlier (window starts at {self.window_start}). "
                f"Detected as duplicate -> Re-sent {ack_msg} without delivering again."
            )

        elif frame > self.window_end:
            # Case 2: Beyond the upper bound of the receiver window -> Discard
            status = "out_of_window"
            status_label = "Out of Window (Discarded)"
            self.out_of_window_frames.append(frame)
            description = (
                f"Frame {frame} is outside the current receiver window "
                f"[{self.window_start}, {self.window_end}]. Frame discarded; no ACK sent."
            )

        elif frame in self.buffer:
            # Case 3: Already waiting inside the receiver buffer -> Duplicate
            status = "duplicate"
            status_label = "Duplicate (Already Buffered)"
            ack_msg = f"ACK {frame}"
            self.ack_history.append(ack_msg)
            self.duplicate_frames.append(frame)
            description = (
                f"Frame {frame} is already present in the receiver buffer. "
                f"Detected as duplicate -> Re-sent {ack_msg} without buffering twice."
            )

        elif frame == self.expected_frame:
            # Case 4: Expected frame arrived -> Deliver + flush consecutive buffered frames
            status = "delivered"
            ack_msg = f"ACK {frame}"
            self.ack_history.append(ack_msg)

            # Deliver the newly arrived expected frame
            self.delivered.append(frame)
            delivered_now.append(frame)
            self.expected_frame += 1

            # Check if consecutive frames are waiting in the buffer
            flushed_from_buffer: List[int] = []
            while self.expected_frame in self.buffer:
                self.buffer.remove(self.expected_frame)
                self.delivered.append(self.expected_frame)
                delivered_now.append(self.expected_frame)
                flushed_from_buffer.append(self.expected_frame)
                self.expected_frame += 1

            if flushed_from_buffer:
                status_label = "Delivered + Buffer Flushed"
                flushed_str = ", ".join(str(x) for x in flushed_from_buffer)
                delivered_str = ", ".join(str(x) for x in delivered_now)
                description = (
                    f"Missing/expected Frame {frame} arrived -> Sent {ack_msg}. "
                    f"Delivered Frame(s) [{delivered_str}] in order (flushed buffered [{flushed_str}]). "
                    f"Window slid to [{self.window_start}, {self.window_end}]."
                )
            else:
                status_label = "Received & Delivered"
                description = (
                    f"Frame {frame} arrived in order -> Sent {ack_msg} and delivered immediately. "
                    f"Window slid to [{self.window_start}, {self.window_end}]."
                )

        else:
            # Case 5: Out-of-order frame inside window -> Buffer it
            status = "buffered"
            status_label = "Out-of-Order (Buffered)"
            self.buffer.add(frame)
            ack_msg = f"ACK {frame}"
            self.ack_history.append(ack_msg)
            missing_now = self.get_missing_frames()
            missing_str = ", ".join(str(m) for m in missing_now)
            description = (
                f"Frame {frame} arrived out of order (expected {self.expected_frame}) -> "
                f"Stored in receiver buffer and sent {ack_msg}. Waiting for missing frame(s): [{missing_str}]."
            )

        step = SimulationStep(
            step_number=step_num,
            incoming_frame=frame,
            status=status,
            status_label=status_label,
            action_description=description,
            ack_sent=ack_msg,
            window_start=self.window_start,
            window_end=self.window_end,
            buffer_snapshot=sorted(self.buffer),
            missing_snapshot=self.get_missing_frames(),
            delivered_this_step=delivered_now,
            delivered_all_snapshot=list(self.delivered),
            ack_history_snapshot=list(self.ack_history),
            duplicate_frames_snapshot=list(self.duplicate_frames),
            out_of_window_snapshot=list(self.out_of_window_frames),
        )
        self.steps.append(step)
        return step

    def get_simulation_status(self) -> str:
        """Return a clear overall status summary of the receiver buffer."""
        if not self.incoming_frames:
            return "Ready - Waiting for incoming frames"

        missing = self.get_missing_frames()
        if missing:
            missing_str = ", ".join(str(m) for m in missing)
            return f"In Progress - Waiting for missing frame(s): [{missing_str}]"

        if self.out_of_window_frames:
            return "Completed (with out-of-window frame(s) discarded)"

        return "Completed - All received frames delivered in order"

    def get_state(self) -> Dict[str, object]:
        """Return a dictionary containing the full current receiver state."""
        return {
            "window_size": self.window_size,
            "expected_frame": self.expected_frame,
            "window_start": self.window_start,
            "window_end": self.window_end,
            "incoming_frames": list(self.incoming_frames),
            "buffer": sorted(self.buffer),
            "missing_frames": self.get_missing_frames(),
            "delivered_frames": list(self.delivered),
            "final_sequence": list(self.delivered),
            "ack_history": list(self.ack_history),
            "duplicate_frames": list(self.duplicate_frames),
            "out_of_window_frames": list(self.out_of_window_frames),
            "simulation_status": self.get_simulation_status(),
            "steps": self.steps,
        }


def run_simulation(raw_input: str, window_size: int = 4, start_frame: int = 1) -> Dict[str, object]:
    """
    Validate user input, run the Selective Repeat receiver simulation, and return results.
    """
    if not isinstance(window_size, int) or window_size < 1:
        return {
            "valid": False,
            "error": "Receiver window size must be an integer greater than or equal to 1.",
        }

    is_valid, frames, error_msg = parse_frames(raw_input)
    if not is_valid:
        return {
            "valid": False,
            "error": error_msg,
        }

    receiver = SelectiveRepeatReceiver(window_size=window_size, start_frame=start_frame)
    for frame in frames:
        receiver.receive_frame(frame)

    result = receiver.get_state()
    result["valid"] = True
    result["error"] = ""
    return result
