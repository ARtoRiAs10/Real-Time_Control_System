"""
Hardware transport abstraction for the CAN diagnostics project (HIL path).

The core simulator (can_diagnostics.py) models the wire protocol. This
module is the seam where real hardware would plug in:

  - CanTransport: minimal send/receive interface (can_id, payload bytes).
  - DictTransport: in-memory loopback / mock-HIL backend — deterministic,
    no dependencies; this is what CI and tests run against.
  - PythonCanTransport: real-hardware backend via python-can (e.g.
    channel="virtual" for a virtual bus, or a PEAK/socketcan channel for
    physical hardware). Imported lazily — python-can is an optional
    dependency, only needed when talking to a real/virtual CAN bus.

Signal round-trip helpers (send_signal / read_signal) sit on top of any
transport and reuse can_diagnostics.encode_frame/decode_frame, so a frame
produced here decodes identically on the simulated bus.
"""

from collections import deque

from can_diagnostics import decode_frame, encode_frame


class DictTransport:
    """In-memory mock CAN bus: sent frames loop back to the receiver."""

    def __init__(self):
        self._queue: deque[tuple[int, bytes]] = deque()
        self.sent: list[tuple[int, bytes]] = []

    def send(self, can_id, data):
        frame = (can_id, bytes(data))
        self._queue.append(frame)
        self.sent.append(frame)

    def recv(self):
        return self._queue.popleft() if self._queue else None


class PythonCanTransport:
    """Real CAN bus transport via python-can (optional dependency).

    Example hardware use (PEAK PCAN-USB on Linux):
        bus = PythonCanTransport(channel="PCAN_USBBUS1", bustype="peak")
    Virtual-bus use (no hardware):
        bus = PythonCanTransport(channel="test", bustype="virtual")
    """

    def __init__(self, channel="test", bustype="virtual", bitrate=500_000):
        try:
            import can
        except ImportError as e:  # pragma: no cover - exercised only without python-can
            raise ImportError(
                "python-can is required for PythonCanTransport; install it with: pip install python-can"
            ) from e
        self._can = can
        self._bus = can.interface.Bus(channel=channel, bustype=bustype, bitrate=bitrate)

    def send(self, can_id, data):
        self._bus.send(self._can.Message(arbitration_id=can_id, data=bytes(data), is_extended_id=False))

    def recv(self, timeout=0.0):
        msg = self._bus.recv(timeout)
        return None if msg is None else (msg.arbitration_id, bytes(msg.data))

    def shutdown(self):
        self._bus.shutdown()


def send_signal(transport, can_id, physical_value, scale):
    """Encode a physical value (scaled to raw by the caller's scale) and send it."""
    transport.send(can_id, encode_frame(can_id, physical_value / scale))


def read_signal(transport, can_id):
    """Receive one frame from the transport and decode it if the ID matches."""
    frame = transport.recv()
    if frame is None or frame[0] != can_id:
        return None
    return decode_frame(can_id, frame[1])
