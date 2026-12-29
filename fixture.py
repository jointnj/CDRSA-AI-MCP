"""Read-only CH347F enumeration shared by the installer and the server."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Board:
    serial: str
    a: str
    b: str


def detect(items):
    groups = {}
    for p in items:
        if (p.vid, p.pid) == (0x1A86, 0x55DE) and p.serial_number:
            groups.setdefault(p.serial_number, []).append(p)
    boards = []
    for sn, ports in groups.items():
        if len(ports) != 2:
            continue
        pair = {}
        for p in ports:
            match = re.search(r"SERIAL[-_ ]([AB])\b", p.description or "", re.I)
            if match and re.fullmatch(r"COM[1-9]\d*", p.device, re.I):
                pair[match[1].upper()] = p.device.upper()
        if set(pair) == {"A", "B"} and pair["A"] != pair["B"]:
            boards.append(Board(sn, pair["A"], pair["B"]))
    return sorted(boards, key=lambda b: b.a)
