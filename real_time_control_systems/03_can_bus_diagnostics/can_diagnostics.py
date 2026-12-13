"""
CAN Bus Automotive Diagnostics & Telematics Simulation
----------------------------------------------------------
Simulates a virtual CAN bus (as python-can's virtual backend would) carrying
standard OBD-II / vehicle CAN frames: engine RPM, speed, coolant temperature,
throttle position, fuel level, and injected Diagnostic Trouble Codes (DTCs).
Includes a decoder (DBC-style signal extraction from raw CAN payload bytes)
and a simple rule-based diagnostics engine.
"""

import numpy as np
import pandas as pd

# --- Simplified "DBC-style" signal map ---
# CAN ID -> (name, byte_offset, scale, offset, unit, n_bytes)
# Engine RPM is a 16-bit little-endian signal in real OBD-II (PID 0x0C,
# scale 0.25 rpm/bit over 2 bytes); the other signals here fit in one byte.
SIGNAL_MAP = {
    0x0C: ("Engine_RPM", 0, 0.25, 0, "rpm", 2),  # PID 0x0C standard OBD-II
    0x0D: ("Vehicle_Speed", 0, 1.0, 0, "km/h", 1),  # PID 0x0D
    0x05: ("Coolant_Temp", 0, 1.0, -40, "C", 1),  # PID 0x05
    0x11: ("Throttle_Pos", 0, 100 / 255, 0, "%", 1),  # PID 0x11
    0x2F: ("Fuel_Level", 0, 100 / 255, 0, "%", 1),  # PID 0x2F
}

DTC_LIBRARY = {
    "P0128": "Coolant Thermostat (below regulating temperature)",
    "P0171": "System Too Lean (Bank 1)",
    "P0300": "Random/Multiple Cylinder Misfire Detected",
    "P0420": "Catalyst System Efficiency Below Threshold",
    "P0562": "System Voltage Low",
}


def encode_frame(can_id, raw_value):
    """Pack a raw (unscaled) value into a CAN frame, mimicking an ECU transmitter.

    honours the signal width in SIGNAL_MAP: 1-byte signals clip to 0..255,
    the 2-byte RPM signal clips to 0..65535 little-endian.
    """
    _, _, _, _, _, n_bytes = SIGNAL_MAP[can_id]
    max_raw = (1 << (8 * n_bytes)) - 1
    val = int(np.clip(round(raw_value), 0, max_raw))
    payload = bytearray(8)
    payload[0:n_bytes] = val.to_bytes(n_bytes, "little")
    return bytes(payload)


def decode_frame(can_id, data: bytes):
    name, offset, scale, add, unit, n_bytes = SIGNAL_MAP[can_id]
    raw = int.from_bytes(data[offset : offset + n_bytes], "little")
    value = raw * scale + add
    return name, value, unit


def simulate_drive_cycle(duration_s=120, hz=10, seed=3, inject_faults=True):
    rng = np.random.default_rng(seed)
    n = duration_s * hz
    t = np.linspace(0, duration_s, n)

    # simple drive-cycle profile: idle -> accelerate -> cruise -> decel -> idle
    speed = np.clip(60 * np.sin(t / 30) + 40, 0, 140)
    speed[t < 5] = 0
    rpm = 800 + speed * 35 + rng.normal(0, 40, n)
    throttle = np.clip((np.gradient(speed) * 5) + 15, 0, 100)
    coolant = np.clip(20 + t * 0.6, 20, 92) + rng.normal(0, 0.3, n)
    fuel = np.clip(70 - t * 0.05, 5, 100)

    frames = []
    active_dtcs = set()

    fault_start = duration_s * 0.6 if inject_faults else None

    for i in range(n):
        ti = t[i]
        # inject a misfire + coolant fault partway through the cycle
        if inject_faults and ti > fault_start:
            rpm[i] += rng.normal(0, 250)  # misfire causes RPM instability
            coolant[i] = max(coolant[i], 96 + rng.normal(0, 1))  # overheating
            if "P0300" not in active_dtcs:
                active_dtcs.add("P0300")
            if coolant[i] > 100 and "P0128" not in active_dtcs:
                pass  # thermostat fault is for LOW temp, not used here

        frame_rpm = encode_frame(0x0C, rpm[i] / 0.25)  # 16-bit RPM, no wrap
        frame_speed = encode_frame(0x0D, speed[i])
        frame_coolant = encode_frame(0x05, coolant[i] + 40)
        frame_throttle = encode_frame(0x11, throttle[i] / (100 / 255))
        frame_fuel = encode_frame(0x2F, fuel[i] / (100 / 255))

        for can_id, frame in [
            (0x0C, frame_rpm),
            (0x0D, frame_speed),
            (0x05, frame_coolant),
            (0x11, frame_throttle),
            (0x2F, frame_fuel),
        ]:
            name, value, unit = decode_frame(can_id, frame)
            frames.append({"t": ti, "can_id": hex(can_id), "signal": name, "value": value, "unit": unit})

    df = pd.DataFrame(frames)
    wide = df.pivot_table(index="t", columns="signal", values="value", aggfunc="first").reset_index()
    return wide, sorted(active_dtcs)


def run_diagnostics(wide_df, active_dtcs):
    """Rule-based diagnostics engine (mirrors what an OBD-II scan tool + ECU logic does)."""
    findings = []
    rpm_std = wide_df["Engine_RPM"].tail(50).std()
    if rpm_std > 100:
        findings.append(("WARNING", "Engine RPM instability detected — possible misfire (consistent with P0300)."))
    max_coolant = wide_df["Coolant_Temp"].max()
    if max_coolant > 95:
        findings.append(("CRITICAL", f"Coolant temperature reached {max_coolant:.1f}°C — overheating risk."))
    min_fuel = wide_df["Fuel_Level"].min()
    if min_fuel < 15:
        findings.append(("INFO", f"Fuel level low ({min_fuel:.1f}%)."))

    for code in active_dtcs:
        findings.append(("DTC", f"{code}: {DTC_LIBRARY.get(code, 'Unknown code')}"))

    return findings


if __name__ == "__main__":
    wide, dtcs = simulate_drive_cycle()
    print(wide.tail())
    print("Active DTCs:", dtcs)
    for level, msg in run_diagnostics(wide, dtcs):
        print(f"[{level}] {msg}")
