"""Home Assistant integration for the VEVOR EM6200-48L inverter."""

from __future__ import annotations

import asyncio
import logging
import socket
import struct
from collections.abc import Callable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DEFAULT_POLL_INTERVAL, DOMAIN, PLATFORMS, TCP_PORT, UDP_PORT

_LOGGER = logging.getLogger(__name__)

OP_MODES = {
    0: "Power-on / Standby",
    1: "Standby",
    2: "Mains priority",
    3: "Off-grid / Battery",
    4: "Grid bypass",
    5: "Battery charging",
    6: "Alarm / Fault",
}


def _crc(data: bytes) -> bytes:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc.to_bytes(2, "little")


def _build_query(sequence: int) -> bytes:
    modbus = struct.pack(">BBHH", 1, 3, 201, 40)
    modbus += _crc(modbus)
    payload = b"\x01\x04" + modbus
    return struct.pack(">H2sH", sequence, b"\x01\x02", len(payload)) + payload


def _parse_response(frame: bytes) -> dict[str, Any] | None:
    if len(frame) < 11:
        return None
    modbus = frame[8:]
    if len(modbus) < 3:
        return None
    byte_count = modbus[2]
    payload = modbus[3 : 3 + byte_count]
    if byte_count < 60 or len(payload) < 60:
        return None
    regs = [struct.unpack(">h", payload[i : i + 2])[0] for i in range(0, len(payload) - 1, 2)]
    if len(regs) < 27:
        return None

    battery_voltage = round(regs[14] / 10, 1)
    battery_current = round(regs[15] / 10, 1)
    mode = regs[0]
    return {
        "state": OP_MODES.get(mode, f"Mode {mode}"),
        "pv_power": regs[22] if regs[22] > 0 else regs[23],
        "pv_voltage": round(regs[18] / 10, 1),
        "pv_current": round(regs[19] / 10, 1),
        "battery_voltage": battery_voltage,
        "battery_current": battery_current,
        "battery_power": int(battery_voltage * battery_current),
        "grid_voltage": round(regs[1] / 10, 1),
        "grid_frequency": round(regs[2] / 100, 2),
        "grid_power": regs[3],
        "load_power": regs[12],
        "load_percentage": regs[24],
        "output_voltage": round(regs[4] / 10, 1),
        "output_current": round(regs[5] / 10, 1),
        "apparent_power": regs[13],
        "dc_dc_temperature": regs[25],
        "inverter_temperature": regs[26],
    }


class VevorCoordinator:
    """Manage the inverter dongle TCP connection and publish parsed readings."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.data: dict[str, Any] | None = None
        self.listeners: list[Callable[[], None]] = []
        self.server: asyncio.AbstractServer | None = None
        self.client_task: asyncio.Task | None = None
        self.broadcast_task: asyncio.Task | None = None
        self.sequence = 0x0550
        self.poll_interval = entry.options.get("poll_interval", DEFAULT_POLL_INTERVAL)
        self.local_ip = self._get_local_ip()

    @staticmethod
    def _get_local_ip() -> str:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("192.0.2.1", 1))
            return str(sock.getsockname()[0])
        except OSError:
            return "127.0.0.1"
        finally:
            sock.close()

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self.listeners.append(listener)
        return lambda: self.listeners.remove(listener) if listener in self.listeners else None

    def _notify(self) -> None:
        for listener in tuple(self.listeners):
            listener()

    async def start(self) -> None:
        self.server = await asyncio.start_server(self._handle_client, "0.0.0.0", TCP_PORT)
        self.broadcast_task = asyncio.create_task(self._broadcast_loop())
        _LOGGER.info("VEVOR inverter listener started on port %s", TCP_PORT)

    async def stop(self) -> None:
        if self.broadcast_task:
            self.broadcast_task.cancel()
        if self.client_task:
            self.client_task.cancel()
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        for task in (self.broadcast_task, self.client_task):
            if task:
                try:
                    await task
                except asyncio.CancelledError:
                    pass

    async def _broadcast_loop(self) -> None:
        command = f"set>server={self.local_ip}:{TCP_PORT};".encode("ascii")
        while True:
            try:
                await asyncio.to_thread(self._send_broadcast, command)
            except OSError:
                _LOGGER.debug("Unable to send inverter dongle discovery broadcast", exc_info=True)
            await asyncio.sleep(10)

    @staticmethod
    def _send_broadcast(command: bytes) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.sendto(command, ("<broadcast>", UDP_PORT))
            sock.sendto(command, ("255.255.255.255", UDP_PORT))

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        peer = writer.get_extra_info("peername")
        _LOGGER.info("Inverter dongle connected from %s", peer)
        current = asyncio.current_task()
        self.client_task = current
        try:
            while True:
                self.sequence = (self.sequence + 1) & 0xFFFF
                writer.write(_build_query(self.sequence))
                await writer.drain()
                try:
                    header = await asyncio.wait_for(reader.readexactly(8), timeout=5)
                    frame_length = struct.unpack(">H", header[4:6])[0]
                    body = await asyncio.wait_for(reader.readexactly(frame_length), timeout=5)
                    values = _parse_response(header + body)
                    if values is not None:
                        self.data = values
                        self._notify()
                except asyncio.TimeoutError:
                    _LOGGER.debug("Timed out waiting for inverter response")
                await asyncio.sleep(self.poll_interval)
        except (asyncio.IncompleteReadError, ConnectionError, OSError):
            _LOGGER.info("Inverter dongle disconnected")
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass
            if self.client_task is current:
                self.client_task = None
                self.data = None
                self._notify()


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the integration."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a configured inverter."""
    coordinator = VevorCoordinator(hass, entry)
    await coordinator.start()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload an inverter entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        coordinator: VevorCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.stop()
    return unloaded


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
