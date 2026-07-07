# FPGA-Style Precision Motor Control Simulation

Emulates a hardware (FPGA) motor-control core: deterministic 20kHz PWM control loop,
fixed-point PID arithmetic, quadrature encoder feedback discretization.

## Setup
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## Run core simulation (CLI)
```bash
python3 motor_control.py
```

## Run dashboard
```bash
streamlit run streamlit_app.py
```

## Scope note
This models the control algorithm and its fixed-point/deterministic-timing behavior in
software. A production version would be written in VHDL/Verilog (or HLS) and synthesized
onto FPGA fabric with a hardware PWM generator and encoder decoder IP core.
