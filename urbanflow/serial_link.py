from __future__ import annotations

from dataclasses import dataclass

from urbanflow.models import SignalDecision


def build_signal_command(decision: SignalDecision) -> str:
    return f"SIGNAL,{decision.lane_id},{decision.green_seconds}\n"


@dataclass
class SerialConfig:
    port: str
    baudrate: int = 115200
    timeout: float = 1.0


class Esp32SerialClient:
    def __init__(self, config: SerialConfig) -> None:
        self.config = config
        self._serial = None

    def connect(self) -> None:
        import serial

        self._serial = serial.Serial(
            self.config.port,
            self.config.baudrate,
            timeout=self.config.timeout,
        )

    def close(self) -> None:
        if self._serial and self._serial.is_open:
            self._serial.close()

    def send_signal(self, decision: SignalDecision) -> str:
        if self._serial is None or not self._serial.is_open:
            self.connect()

        command = build_signal_command(decision)
        self._serial.write(command.encode("utf-8"))
        response = self._serial.readline().decode("utf-8", errors="replace").strip()
        return response

