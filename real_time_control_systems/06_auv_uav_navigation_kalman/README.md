# Autonomous UAV/AUV Navigation — Kalman Filter Sensor Fusion

Waypoint-following vehicle with a linear Kalman Filter fusing noisy low-rate GPS/USBL
fixes with high-rate drifting IMU dead-reckoning.

## Setup
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## Run core simulation (CLI)
```bash
python3 kalman_nav.py
```

## Run dashboard
```bash
streamlit run streamlit_app.py
```
Lower the GPS fix rate or raise IMU noise to see dead-reckoning drift badly while the
Kalman-fused estimate stays close to truth.

## Scope note
Uses a linear KF with a constant-velocity model. A production AUV stack would use an
Extended/Unscented KF with a full 6-DOF motion model and additional sensors (DVL, depth,
compass); this project isolates the core fusion concept for clarity.
