"""
app.py
Streamlit Web Application for Selective Repeat Buffer Management Model

Course: Computer Networks
Module: Module 2: Data Link Layer & Medium Access Control
Project Title: Selective Repeat Buffer Management Model
USN: 1OX24CS093

Run locally with:
    streamlit run app.py
"""

import html
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from receiver import SimulationStep, run_simulation
from test_cases import run_all_test_cases


# Page setup must be the first Streamlit command
st.set_page_config(
    page_title="Selective Repeat Buffer Management Model",
    page_icon="📡",
    layout="wide",
)


def load_css() -> None:
    """Load external custom CSS from styles.css if available."""
    css_path = Path(__file__).parent / "styles.css"
    if css_path.exists():
        css_content = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)


def init_session_state() -> None:
    """Initialize Streamlit session state variables on first load."""
    if "frame_input" not in st.session_state:
        st.session_state.frame_input = "1, 3, 4, 2"
    if "window_size" not in st.session_state:
        st.session_state.window_size = 4
    if "sim_result" not in st.session_state:
        st.session_state.sim_result = None
    if "show_test_cases" not in st.session_state:
        st.session_state.show_test_cases = False
    if "selected_step" not in st.session_state:
        st.session_state.selected_step = 1
    if "step_slider" not in st.session_state:
        st.session_state.step_slider = 1


def reset_application() -> None:
    """Reset inputs, simulation output, and test case panel to a clean state."""
    st.session_state.frame_input = ""
    st.session_state.window_size = 4
    st.session_state.sim_result = None
    st.session_state.show_test_cases = False
    st.session_state.selected_step = 1
    st.session_state.step_slider = 1


def start_simulation(raw_frames: str, window_size: int) -> None:
    """Run the Selective Repeat receiver simulation and store the result."""
    result = run_simulation(raw_frames, window_size=window_size)
    st.session_state.sim_result = result
    if result.get("valid") and result.get("steps"):
        last_step = len(result["steps"])
        st.session_state.selected_step = last_step
        st.session_state.step_slider = last_step
    else:
        st.session_state.selected_step = 1
        st.session_state.step_slider = 1


def load_preset_and_run(raw_frames: str, window_size: int) -> None:
    """Load a test scenario into the input controls and execute it immediately."""
    st.session_state.frame_input = raw_frames
    st.session_state.window_size = window_size
    start_simulation(raw_frames, window_size)


def render_header() -> None:
    """Render the course heading, project title banner, and metadata badges."""
    st.markdown(
        """
        <div class="hero-banner">
            <h2 class="hero-course">Computer Networks</h2>
            <h1 class="hero-title">Selective Repeat Buffer Management Model</h1>
            <div class="hero-badge-row">
                <span class="hero-badge">Module 2: Data Link Layer &amp; Medium Access Control</span>
                <span class="hero-badge">USN: 1OX24CS093</span>
            </div>
            <p class="hero-subtitle">
                Interactive receiver-side Selective Repeat ARQ simulator demonstrating sliding receiver windows,
                out-of-order frame buffering, missing-frame gap detection, individual ACKs, duplicate detection,
                and ordered frame reconstruction.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_color_legend() -> None:
    """Display the color legend for all frame and buffer states."""
    st.markdown(
        """
        <div class="legend-bar">
            <span class="legend-item state-received"><span class="legend-dot dot-received"></span>Received Frame (Active)</span>
            <span class="legend-item state-buffered"><span class="legend-dot dot-buffered"></span>Buffered Frame (Out-of-Order)</span>
            <span class="legend-item state-missing"><span class="legend-dot dot-missing"></span>Missing Frame (Gap)</span>
            <span class="legend-item state-duplicate"><span class="legend-dot dot-duplicate"></span>Duplicate Frame (Re-ACKed)</span>
            <span class="legend-item state-delivered"><span class="legend-dot dot-delivered"></span>Successfully Delivered</span>
            <span class="legend-item state-out-of-window"><span class="legend-dot dot-out-of-window"></span>Out-of-Window (Discarded)</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_list(values: List[Any], empty_text: str = "None") -> str:
    """Format a Python list cleanly for display cards."""
    if not values:
        return empty_text
    return ", ".join(str(v) for v in values)


def get_status_css_class(status: str) -> str:
    """Map internal step status to its CSS badge class."""
    mapping = {
        "delivered": "state-delivered",
        "buffered": "state-buffered",
        "duplicate": "state-duplicate",
        "out_of_window": "state-out-of-window",
    }
    return mapping.get(status, "state-received")


def render_buffer_visualization(step: SimulationStep, window_size: int) -> None:
    """
    Render the visual representation of:
    - The currently received incoming frame
    - Successfully delivered frames
    - The active receiver window [window_start .. window_end] showing buffered, missing, and open slots
    - Detected duplicate and discarded out-of-window frames
    """
    status_class = get_status_css_class(step.status)
    ack_display = html.escape(step.ack_sent) if step.ack_sent else "No ACK Sent"
    desc_safe = html.escape(step.action_description)

    # 1. Active Incoming Frame Banner
    st.markdown(
        f"""
        <div class="event-banner">
            <div>
                <span class="event-pill state-received">Received: Frame {step.incoming_frame}</span>
                <span class="event-pill {status_class}" style="margin-left:0.4rem;">{html.escape(step.status_label)}</span>
                <div style="margin-top:0.45rem; font-size:0.9rem; color:#1e293b;">{desc_safe}</div>
            </div>
            <div>
                <span class="event-pill state-delivered">{ack_display}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. Delivered Frames Strip
    if step.delivered_all_snapshot:
        delivered_cards = "".join(
            f'<div class="frame-card state-delivered">'
            f'<div class="frame-num">F{f}</div>'
            f'<div class="frame-tag">Delivered</div>'
            f"</div>"
            for f in step.delivered_all_snapshot
        )
    else:
        delivered_cards = '<span style="color:#64748b; font-size:0.9rem;">No frames delivered yet.</span>'

    # 3. Current Receiver Window Slots [window_start .. window_end]
    window_cards_list: List[str] = []
    buffer_set = set(step.buffer_snapshot)
    missing_set = set(step.missing_snapshot)

    for seq in range(step.window_start, step.window_end + 1):
        if seq in buffer_set:
            card_cls = "state-buffered"
            tag = "Buffered"
        elif seq in missing_set:
            card_cls = "state-missing"
            tag = "Missing"
        elif seq == step.window_start:
            # Highlight the lower edge (R_next) when waiting for next expected frame
            card_cls = "state-received"
            tag = "Next Expected"
        else:
            card_cls = "state-waiting"
            tag = "Open Slot"

        window_cards_list.append(
            f'<div class="frame-card {card_cls}">'
            f'<div class="frame-num">F{seq}</div>'
            f'<div class="frame-tag">{tag}</div>'
            f"</div>"
        )
    window_cards_html = "".join(window_cards_list)

    # 4. Duplicate & Out-of-Window Tracking Strip (if any occurred up to this step)
    extra_html = ""
    if step.duplicate_frames_snapshot or step.out_of_window_snapshot:
        extra_cards: List[str] = []
        for dup in step.duplicate_frames_snapshot:
            extra_cards.append(
                f'<div class="frame-card state-duplicate">'
                f'<div class="frame-num">F{dup}</div>'
                f'<div class="frame-tag">Duplicate</div>'
                f"</div>"
            )
        for oow in step.out_of_window_snapshot:
            extra_cards.append(
                f'<div class="frame-card state-out-of-window">'
                f'<div class="frame-num">F{oow}</div>'
                f'<div class="frame-tag">Out of Window</div>'
                f"</div>"
            )
        extra_html = (
            '<div style="margin-top:0.85rem;">'
            '<div class="viz-row-title">Special Events Recorded (Duplicates &amp; Out-of-Window)</div>'
            f'<div class="slot-grid">{"".join(extra_cards)}</div>'
            "</div>"
        )

    st.markdown(
        f"""
        <div class="viz-wrapper">
            <div class="viz-row-title">Successfully Delivered Stream (In-Order Reconstruction)</div>
            <div class="slot-grid">{delivered_cards}</div>
            <div class="window-box">
                <div class="window-box-header">
                    <span class="window-title">Active Receiver Window [{step.window_start} .. {step.window_end}]</span>
                    <span class="window-meta">Window Size: {window_size} | Next Expected (R_next): Frame {step.window_start} | Buffered: {len(step.buffer_snapshot)}</span>
                </div>
                <div class="slot-grid">{window_cards_html}</div>
            </div>
            {extra_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_simulation_results(result: Dict[str, Any]) -> None:
    """Render the complete simulation dashboard, outputs, visualization, and trace table."""
    if not result.get("valid"):
        st.error(result.get("error", "Invalid simulation input."))
        return

    steps: List[SimulationStep] = result["steps"]
    status_text = result["simulation_status"]
    is_complete = "Completed" in status_text
    status_cls = "status-ok" if is_complete else "status-wait"

    st.markdown(
        f'<div class="{status_cls}">Simulation Status: {html.escape(status_text)}</div>',
        unsafe_allow_html=True,
    )

    # Top Summary Metrics
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Incoming Frames", len(result["incoming_frames"]))
    m2.metric("Delivered Frames", len(result["delivered_frames"]))
    m3.metric("Currently Buffered", len(result["buffer"]))
    m4.metric("Missing Frames", len(result["missing_frames"]))
    m5.metric("Duplicates Detected", len(result["duplicate_frames"]))

    # Color Legend & Step-by-Step Buffer Visualization
    st.subheader("Receiver Buffer & Sliding Window Visualization")
    render_color_legend()

    if len(steps) > 1:
        if st.session_state.get("step_slider", 1) > len(steps):
            st.session_state.step_slider = len(steps)
        step_idx = st.slider(
            "Inspect Step-by-Step Receiver State (drag slider to step through each incoming frame):",
            min_value=1,
            max_value=len(steps),
            key="step_slider",
        )
        st.session_state.selected_step = step_idx
    else:
        step_idx = 1

    active_step = steps[step_idx - 1]
    st.caption(
        f"Showing state after **Step {active_step.step_number} of {len(steps)}** "
        f"(Incoming Frame `{active_step.incoming_frame}`)"
    )
    render_buffer_visualization(active_step, result["window_size"])

    # Required Application Output Cards
    st.subheader("Simulation Output Summary")
    row1_c1, row1_c2, row1_c3 = st.columns(3)
    with row1_c1:
        st.markdown(
            f"""
            <div class="output-card">
                <div class="output-label">Incoming Frames</div>
                <div class="output-value">{html.escape(format_list(result["incoming_frames"]))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with row1_c2:
        st.markdown(
            f"""
            <div class="output-card">
                <div class="output-label">ACK History</div>
                <div class="output-value">{html.escape(format_list(result["ack_history"]))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with row1_c3:
        st.markdown(
            f"""
            <div class="output-card">
                <div class="output-label">Final Reconstructed Sequence</div>
                <div class="output-value">{html.escape(format_list(result["final_sequence"]))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    row2_c1, row2_c2, row2_c3, row2_c4 = st.columns(4)
    with row2_c1:
        st.markdown(
            f"""
            <div class="output-card">
                <div class="output-label">Receiver Buffer Contents</div>
                <div class="output-value">{html.escape(format_list(result["buffer"], "Empty"))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with row2_c2:
        st.markdown(
            f"""
            <div class="output-card">
                <div class="output-label">Missing Frames</div>
                <div class="output-value">{html.escape(format_list(result["missing_frames"], "None"))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with row2_c3:
        st.markdown(
            f"""
            <div class="output-card">
                <div class="output-label">Delivered Frames</div>
                <div class="output-value">{html.escape(format_list(result["delivered_frames"], "None"))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with row2_c4:
        st.markdown(
            f"""
            <div class="output-card">
                <div class="output-label">Current Receiver Window</div>
                <div class="output-value">[{result["window_start"]} .. {result["window_end"]}] (Size {result["window_size"]})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Step-by-Step Execution Log Table
    st.subheader("Step-by-Step Execution Log")
    table_rows = [
        {
            "Step": s.step_number,
            "Incoming Frame": s.incoming_frame,
            "Status": s.status_label,
            "ACK Generated": s.ack_sent if s.ack_sent else "Discarded (No ACK)",
            "Buffer After Step": format_list(s.buffer_snapshot, "Empty"),
            "Missing Frames": format_list(s.missing_snapshot, "None"),
            "Delivered This Step": format_list(s.delivered_this_step, "-"),
            "Receiver Window": f"[{s.window_start}, {s.window_end}]",
        }
        for s in steps
    ]
    df_trace = pd.DataFrame(table_rows)
    st.dataframe(df_trace, use_container_width=True, hide_index=True)


def render_test_cases_panel() -> None:
    """Execute and display all 7 required test scenarios with expected vs actual results."""
    st.markdown("---")
    st.subheader("Sample Test Cases & Verification Suite")
    st.write(
        "All 7 required scenarios are executed directly against the `SelectiveRepeatReceiver` engine "
        "below, comparing expected results with actual runtime results."
    )

    reports = run_all_test_cases()
    passed_count = sum(1 for r in reports if r["passed"])
    st.success(f"Test Suite Summary: {passed_count} / {len(reports)} scenarios passed.")

    for report in reports:
        badge_cls = "tc-pass" if report["passed"] else "tc-fail"
        badge_text = "PASS" if report["passed"] else "FAIL"

        col_info, col_action = st.columns([5, 1])
        with col_info:
            st.markdown(
                f"""
                <div class="tc-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.35rem;">
                        <strong>{html.escape(report["id"])}: {html.escape(report["name"])}</strong>
                        <span class="{badge_cls}">{badge_text}</span>
                    </div>
                    <div style="font-size:0.86rem; color:#475569; margin-bottom:0.45rem;">
                        {html.escape(report["description"])}
                    </div>
                    <div style="font-size:0.84rem; margin-bottom:0.25rem;">
                        <strong>Input:</strong> <code>{html.escape(report["input"])}</code> &nbsp;|&nbsp;
                        <strong>Window Size:</strong> <code>{report["window_size"]}</code>
                    </div>
                    <div style="font-size:0.84rem; color:#0f172a;">
                        <strong>Expected:</strong> {html.escape(report["expected_summary"])}<br/>
                        <strong>Actual:</strong> {html.escape(report["actual_summary"])}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_action:
            st.write("")
            raw_val = "" if report["input"] == "(empty)" else report["input"]
            st.button(
                "Run in App",
                key=f"load_{report['id']}",
                use_container_width=True,
                on_click=load_preset_and_run,
                args=(raw_val, report["window_size"]),
            )


def main() -> None:
    """Main entry point for the Streamlit application."""
    load_css()
    init_session_state()
    render_header()

    # Input Controls Card
    with st.container():
        st.markdown('<div class="section-heading">Simulation Controls</div>', unsafe_allow_html=True)
        col_input, col_window = st.columns([3, 1])

        with col_input:
            frame_input = st.text_input(
                "Enter Incoming Frame Sequence (comma or space separated positive integers):",
                key="frame_input",
                placeholder="Example: 1, 3, 4, 2",
                help="Enter sequence numbers in arrival order, e.g., 1, 3, 4, 2",
            )
        with col_window:
            window_size = st.number_input(
                "Receiver Window Size:",
                min_value=1,
                max_value=16,
                step=1,
                key="window_size",
                help="Maximum number of frames the receiver window [R_next .. R_next + W - 1] can track.",
            )

        btn_col1, btn_col2, btn_col3, btn_col4 = st.columns([1.4, 1, 1.5, 1.6])
        with btn_col1:
            if st.button("▶ Start Simulation", type="primary", use_container_width=True):
                start_simulation(frame_input, int(window_size))
        with btn_col2:
            st.button(
                "↺ Reset",
                use_container_width=True,
                on_click=reset_application,
            )
        with btn_col3:
            if st.button("🧪 Sample Test Cases", use_container_width=True):
                st.session_state.show_test_cases = not st.session_state.show_test_cases
        with btn_col4:
            st.button(
                "⚡ Load Example (1, 3, 4, 2)",
                use_container_width=True,
                on_click=load_preset_and_run,
                args=("1, 3, 4, 2", 4),
            )

    # Display Simulation Results (if started)
    if st.session_state.sim_result is not None:
        render_simulation_results(st.session_state.sim_result)
    else:
        st.info(
            "Enter incoming frame numbers above (or click **Load Example (1, 3, 4, 2)**) "
            "and click **Start Simulation** to visualize the Selective Repeat receiver buffer."
        )

    # Display Sample Test Cases when toggled
    if st.session_state.show_test_cases:
        render_test_cases_panel()


if __name__ == "__main__":
    main()
