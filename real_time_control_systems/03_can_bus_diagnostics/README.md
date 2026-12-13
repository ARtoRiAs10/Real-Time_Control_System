# CAN Bus Automotive Diagnostics & Telematics Simulation

Simulates a virtual CAN bus with standard OBD-II PID frames, a DBC-style decoder,
and a rule-based diagnostics engine that raises DTCs (Diagnostic Trouble Codes).

## Setup
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## Run core simulation (CLI)
```bash
python3 can_diagnostics.py
```

## Run dashboard
```bash
streamlit run streamlit_app.py
```

## Scope note
Uses a simplified signal map instead of a full DBC file, and a virtual bus instead of
python-can's real SocketCAN/USB-CAN interfaces. To connect to a real vehicle, swap the
`simulate_drive_cycle` frame source for `python-can`'s `Bus.recv()` on a physical interface.

## Hardware transport (v1.3)
`hardware_interface.py` is the HIL seam: `DictTransport` (in-memory mock bus used
by CI/tests) and `PythonCanTransport` (optional `python-can`; virtual bus or a real
channel such as PEAK/socketcan — `pip install python-can` only when needed).
Engine RPM is a proper 16-bit little-endian OBD-II PID 0x0C signal (0.25 rpm/bit),
so decoded RPM covers the real range (0–16,383 rpm) with no byte-wrap.
