# Computer Networks

## Selective Repeat Buffer Management Model

- **Module:** Module 2: Data Link Layer & Medium Access Control  
- **Project Title:** Selective Repeat Buffer Management Model  
- **USN:** 1OX24CS093  

---

## Overview

This project is an interactive **Selective Repeat ARQ (Automatic Repeat Request) Receiver-Side Buffer Management Simulator** built with **Python**, **Streamlit**, and custom **HTML/CSS**.

Unlike Go-Back-N (which discards all out-of-order frames), **Selective Repeat ARQ** accepts out-of-order frames that fall inside the receiver's sliding window `[R_next, R_next + W - 1]`, stores them in a receiver buffer, sends individual acknowledgments (`ACK`), detects duplicates, and delivers consecutive buffered frames in exact sequence order once missing frames arrive.

---

## Key Features

- **Real Selective Repeat Receiver Logic (`receiver.py`):**
  - Accepts in-order frames and delivers them immediately while advancing the receiver window.
  - Buffers out-of-order frames within the active receiver window `[window_start .. window_end]`.
  - Detects missing frame gaps blocking buffered frames.
  - Generates individual `ACK` messages for every valid or duplicate frame.
  - Detects duplicate frames (both already-delivered and already-buffered) and re-ACKs them without duplicate delivery.
  - Discards frames outside the receiver window (`frame > window_end`).
  - Flushes consecutive buffered frames in order as soon as a missing frame arrives.
- **Interactive Visualization (`app.py` + `styles.css`):**
  - Color-coded visual states for **Received**, **Buffered**, **Missing**, **Duplicate**, **Successfully Delivered**, and **Out-of-Window** frames.
  - Step-by-step slider to inspect the receiver window and buffer after every frame arrival.
  - Complete output summary: Incoming frames, ACK history, Receiver buffer contents, Missing frames, Delivered frames, Final reconstructed sequence, and Simulation status.
- **Built-in Verification Suite (`test_cases.py` + `tests/test_receiver.py`):**
  - Tests all 7 core scenarios (normal, out-of-order, duplicates, delayed missing frame, empty input, invalid input, window boundaries) and compares expected vs actual results.

---

## Project Structure

```text
buffer_cn/
├── app.py                  # Streamlit web application & visualization UI
├── receiver.py             # Core Selective Repeat ARQ receiver buffer logic
├── test_cases.py           # 7 structured test scenarios (expected vs actual)
├── styles.css              # Custom HTML/CSS styling for cards and buffer slots
├── requirements.txt        # Python dependencies
├── README.md               # Documentation & demonstration guide
└── tests/
    └── test_receiver.py    # Automated pytest unit & scenario tests
```

---

## Installation & Running Locally

### 1. Install Dependencies
Open a terminal in the `buffer_cn` project folder and run:

```bash
pip install -r requirements.txt
```

### 2. Run Automated Tests (Optional but Recommended)
```bash
pytest -v
```

### 3. Start the Streamlit Application
```bash
streamlit run app.py
```

Your browser will open automatically (usually at `http://localhost:8501`).

---

## Simulation Example Walkthrough (`1, 3, 4, 2`)

With **Receiver Window Size = 4** (initial window `[1, 2, 3, 4]`):

1. **Frame `1` arrives:** Matches expected frame `1` -> **Delivered** immediately, `ACK 1` sent, window slides to `[2, 3, 4, 5]`.
2. **Frame `3` arrives:** Out of order (expected `2`) -> **Buffered** `[3]`, missing `[2]`, `ACK 3` sent.
3. **Frame `4` arrives:** Out of order (expected `2`) -> **Buffered** `[3, 4]`, missing `[2]`, `ACK 4` sent.
4. **Frame `2` arrives:** Missing frame `2` arrives -> `ACK 2` sent, **Frames `2, 3, 4` delivered in order**, buffer becomes empty, window slides to `[5, 6, 7, 8]`.
5. **Final Reconstructed Sequence:** `1, 2, 3, 4`.
