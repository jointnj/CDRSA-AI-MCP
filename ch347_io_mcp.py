"""CDRSA-AI MCP for CH347F bench control."""
import argparse
import json
import logging
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Literal
from threading import Lock, Timer, current_thread

import serial
from serial.tools.list_ports import comports
from mcp.server.fastmcp import FastMCP


def capture(port, duration_ms, max_bytes):
    if not 0 <= duration_ms <= 5000 or not 1 <= max_bytes <= 8192:
        raise ValueError("duration_ms must be 0..5000 and max_bytes 1..8192")
    deadline = time.monotonic() + duration_ms / 1000
    data = bytearray()
    while len(data) < max_bytes:
        available = min(port.in_waiting, max_bytes - len(data))
        if available:
            data.extend(port.read(available))
        remaining = deadline - time.monotonic()
        if remaining <= 0 or len(data) == max_bytes:
            break
        time.sleep(min(0.01, remaining))
    return {
        "hex": data.hex(),
        "text_utf8": data.decode("utf-8", errors="replace"),
        "bytes": len(data),
        "limit_reached": len(data) == max_bytes,
    }


mcp = FastMCP("CDRSA-AI")
lock = Lock()
uart1_lock = Lock()
ports = {}
authorized_serial = None
binding = None
timers = {}
Channel = Literal["uart0", "uart1"]
Output = Literal["drive_power", "rom_short", "both"]
Action = Literal["on", "off"]
LINES = {"drive_power": "dtr", "rom_short": "rts"}


def detected_boards():
    return [item for item in comports() if (item.vid, item.pid) == (0x1A86, 0x55DE)]


def require_control_device():
    expected = {port.port.upper() for port in ports.values()}
    present = {item.device.upper() for item in detected_boards()
               if authorized_serial and item.serial_number == authorized_serial}
    if len(expected) != 2 or present != expected:
        raise PermissionError("Power and ROM control require the registered CH347F")


@contextmanager
def use_port(channel, *, uart_transfer=False):
    if channel == "uart0" and uart_transfer and timers:
        raise RuntimeError("finish the timed bench hold before transferring UART data")
    if binding is not None:
        from fixture import detect
        if binding not in detect(detected_boards()):
            raise PermissionError("CH347F pairing changed. Reconnect the registered device.")
    port = ports[channel]
    if not port.is_open:
        port.open()
    try:
        yield port
    finally:
        if not (channel == "uart0" and (port.rts or port.dtr or timers)):
            port.close()


def release_outputs(port):
    try:
        port.dtr = False
    finally:
        port.rts = False


def apply_output(port, output, enabled):
    timer = timers.pop(output, None)
    if timer is not None:
        timer.cancel()
    setattr(port, LINES[output], enabled)


def expire_output(output, restore):
    with lock:
        if timers.get(output) is current_thread():
            try:
                require_control_device()
                with use_port("uart0") as port:
                    apply_output(port, output, restore)
            except OSError:
                timers.pop(output, None)
                logging.exception("Timed output transition failed for %s", output)


def control_output(output: Output, action: Action, duration_seconds: float | None = None) -> dict:
    """Control 硬盘电源 (drive_power/DTR), ROM 短接 (rom_short/RTS), or both.
    on/off without a duration stays in that state. With a duration (0.001–300 s),
    apply the action immediately, then apply the opposite action after the delay.
    A new command replaces the timer only for the selected outputs. Bench use only.
    """
    if output not in (*LINES, "both") or action not in ("on", "off"):
        raise ValueError("invalid output or action")
    if duration_seconds is not None and not 0.001 <= duration_seconds <= 300:
        raise ValueError("duration_seconds must be 0.001..300")
    enabled = action == "on"
    selected = tuple(LINES) if output == "both" else (output,)
    with lock:
        require_control_device()
        return change_outputs(selected, enabled, duration_seconds)


def change_outputs(selected, enabled, duration_seconds):
    with use_port("uart0") as port:
        try:
            for item in selected:
                apply_output(port, item, enabled)
            if duration_seconds is not None:
                for item in selected:
                    timer = Timer(duration_seconds, expire_output, args=(item, not enabled))
                    timer.daemon = True
                    timers[item] = timer
                    timer.start()
        except BaseException:
            try:
                for item in tuple(timers):
                    timer = timers.pop(item, None)
                    if timer is not None:
                        timer.cancel()
            finally:
                release_outputs(port)
            raise
        return {"drive_power": port.dtr, "rom_short": port.rts,
                "duration_seconds": duration_seconds}


def hold_outputs(duration_seconds: int = 300) -> dict:
    """Enable both outputs for 1 to 300 seconds, then release them."""
    if not 1 <= duration_seconds <= 300:
        raise ValueError("duration_seconds must be 1..300")
    control_output("both", "on", duration_seconds)
    return {"power_commanded": True, "relay_commanded": True,
            "duration_seconds": duration_seconds}


def outputs_off() -> dict:
    """Cancel both timers, deassert both outputs, and release UART0."""
    control_output("both", "off")
    return {"power_commanded": False, "relay_commanded": False}


def set_power(enabled: bool) -> dict:
    """Set the hard drive power (DTR) output."""
    control_output("drive_power", "on" if enabled else "off")
    return {"power_commanded": enabled}


def pulse_relay(duration_ms: int = 1000) -> dict:
    """Pulse ROM short (RTS), then release it before returning."""
    if not 1 <= duration_ms <= 2000:
        raise ValueError("duration_ms must be 1..2000")
    with lock:
        require_control_device()
        return pulse_rom(duration_ms)


def pulse_rom(duration_ms):
    with use_port("uart0") as port:
        try:
            apply_output(port, "rom_short", True)
            time.sleep(duration_ms / 1000)
        finally:
            apply_output(port, "rom_short", False)
    return {"relay_commanded": False, "pulse_ms": duration_ms}


@mcp.tool()
def uart_capture(channel: Channel, duration_ms: int = 1000, max_bytes: int = 4096) -> dict:
    """Open the selected UART on demand and capture bytes."""
    with (lock if channel == "uart0" else uart1_lock), use_port(channel, uart_transfer=True) as port:
        return capture(port, duration_ms, max_bytes)


@mcp.tool()
def uart_send(channel: Channel, data_hex: str, response_ms: int = 500) -> dict:
    """Send hexadecimal bytes on the selected UART and read its reply."""
    if len(data_hex) > 3072 or not 0 <= response_ms <= 5000:
        raise ValueError("UART arguments exceed limits")
    data = bytes.fromhex(data_hex)
    if not 1 <= len(data) <= 1024:
        raise ValueError("send 1..1024 bytes")
    with (lock if channel == "uart0" else uart1_lock), use_port(channel, uart_transfer=True) as port:
        written = port.write(data)
        return {"bytes_written": written, "received": capture(port, response_ms, 4096)}


async def desktop_stdio(instance=None):
    # Use one wrapper per Windows stdio handle. A second TextIOWrapper can
    # close stdout before the frozen Python launcher performs its final flush.
    import sys
    import anyio
    from mcp.server.stdio import stdio_server
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout.reconfigure(encoding="utf-8")
    async with stdio_server(anyio.wrap_file(sys.stdin), anyio.wrap_file(sys.stdout)) as streams:
        server = (instance if instance is not None else mcp)._mcp_server
        await server.run(*streams, server.create_initialization_options())


def main(bound=None):
    global authorized_serial, binding
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, type=str.upper)
    parser.add_argument("--uart1", type=str.upper)
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--led-test", required=True, action="store_true")
    parser.add_argument("--allowlist", type=Path,
                        default=Path(__file__).with_name("hardware.local.json"))
    args = parser.parse_args()
    if args.uart1 == args.port or args.baud <= 0:
        parser.error("use distinct COM ports and a positive baud rate")

    detected = detected_boards()
    primary = next((item for item in detected if item.device.upper() == args.port), None)
    if primary is None:
        parser.error("UART0 is not a detected CH347F (1A86:55DE)")
    siblings = [item for item in detected if item.device.upper() != args.port
                and primary.serial_number and item.serial_number == primary.serial_number]
    if args.uart1:
        siblings = [item for item in siblings if item.device.upper() == args.uart1]
    if len(siblings) != 1:
        parser.error("cannot identify UART1 on the same CH347F; check USB enumeration and --uart1")

    try:
        if bound is None:
            allowed = json.loads(args.allowlist.read_text(encoding="utf-8-sig"))
        else:
            from fixture import detect
            binding, control = bound
            if binding not in detect(detected) or primary.serial_number != binding.serial:
                parser.error("CH347F binding changed")
            allowed = [binding.serial] if control else []
        if not isinstance(allowed, list) or any(
                not isinstance(value, str) or not value.strip() for value in allowed):
            raise ValueError("expected a JSON array of nonempty USB serial numbers")
    except FileNotFoundError:
        allowed = []
    except (ValueError, OSError):
        logging.exception("Invalid hardware allowlist; starting in UART-only mode")
        allowed = []
    if primary.serial_number and primary.serial_number in allowed:
        authorized_serial = primary.serial_number
        for tool in (control_output, hold_outputs, outputs_off, set_power, pulse_relay):
            mcp.tool()(tool)

    for channel, name in (("uart0", args.port), ("uart1", siblings[0].device)):
        port = serial.Serial(baudrate=args.baud, timeout=0.05, write_timeout=1,
                             rtscts=False, dsrdtr=False)
        port.port = name
        port.rts = False
        port.dtr = False
        ports[channel] = port
    try:
        if bound is None:
            mcp.run(transport="stdio")
        else:
            import anyio
            anyio.run(desktop_stdio)
    finally:
        with lock, uart1_lock:
            for timer in timers.values():
                timer.cancel()
            timers.clear()
            for port in ports.values():
                if port.is_open:
                    try:
                        release_outputs(port)
                    finally:
                        port.close()


if __name__ == "__main__":
    main()
