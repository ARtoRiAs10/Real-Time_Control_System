# RTOS-Style Drone Flight Controller Simulation

Simulates a quadrotor flight-controller stack the way it runs on real RTOS firmware
(FreeRTOS/PX4-style): IMU task @500Hz, GPS task @5Hz, cascaded PID task @250Hz,
complementary-filter attitude fusion, alpha-beta position fusion.

## Setup
```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run the core simulation (CLI)
```bash
python3 flight_controller.py
```

## Run the interactive dashboard
```bash
streamlit run streamlit_app.py
```
Then open the URL shown (usually http://localhost:8501).

## What you can do in the dashboard
- Set target roll/pitch/altitude and watch the PID loops converge
- Toggle wind gusts to see disturbance rejection
- Inspect the fused vs. true attitude and the GPS-corrected ground track

## Notes on scope
This is a software simulation of the control algorithms (PID, complementary filter,
alpha-beta filter) that would run under an RTOS scheduler. It does not include actual
RTOS task/mutex code (e.g. FreeRTOS C) or real IMU/GPS hardware drivers — those would
be the next step when porting this logic to an STM32/Pixhawk target.
