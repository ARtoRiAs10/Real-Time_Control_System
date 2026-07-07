# Robotic Arm Controller — Inverse Kinematics

3-DOF planar arm with analytic inverse kinematics and trapezoidal trajectory planning.

## Setup
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## Run core simulation (CLI)
```bash
python3 arm_ik.py
```

## Run dashboard
```bash
streamlit run streamlit_app.py
```
Use the "Animation step" slider to scrub through the planned motion, or set start/end
targets and link lengths in the sidebar.

## Scope note
This is a planar (2D) 3-DOF arm for clarity. A full 6-DOF spatial arm would use the
Denavit-Hartenberg convention and numerical IK (Jacobian pseudo-inverse or CCD) instead
of the closed-form law-of-cosines solution used here.
