"""Protocol exploration from the PC, over the ESPHome native API.

Flash explore.yaml, then scan actions, e.g.:
    DOOYA_HOST=dooya-test.local DOOYA_KEY=<api encryption key> \
        .venv/bin/python tools/explore.py 0x20 0xFF

For every action: send `02 03 <action> <param>`, watch the log, dump the key registers. Runs unattended
and only stops (asks) when something happened: movement/reports, register changes, programming mode,
or no ACK. Every result is appended to explore_results.txt.
"""

import argparse
import asyncio
import os
import re
import sys

from aioesphomeapi import APIClient, LogLevel

MOTOR = os.environ.get("DOOYA_MOTOR", "0CCB3466")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
CHANGED = re.compile(r"changed ([0-9A-F]{2}): ([0-9A-F]{2}) -> ([0-9A-F]{2})")
DUMP_DONE = re.compile(r"register\(s\) changed since|nothing to compare|dump .* aborted")


class Explorer:
    def __init__(self, client: APIClient, services: dict, log: asyncio.Queue):
        self.client = client
        self.services = services
        self.log = log
        self.unanswered = 0  # reads of the last dump that got no reply

    def drain(self) -> list[str]:
        lines = []
        while not self.log.empty():
            lines.append(self.log.get_nowait())
        return lines

    async def send(self, payload: list[int], twoway: bool = True, retry: bool = False, address: str = MOTOR) -> None:
        """Sent once by default: unknown actions may toggle something, so a lost ACK mustn't resend them."""
        await self.client.execute_service(
            self.services["send_payload"],
            {"address": address, "payload": payload, "twoway": twoway, "retry": retry},
        )

    async def dump(self, first: int = 0x00, last: int = 0xFF, address: str = MOTOR, timeout: float = 60) -> dict:
        """Dump registers on the device; returns {reg: (old, new)} for changed registers."""
        self.drain()
        await self.client.execute_service(
            self.services["dump_registers"], {"address": address, "first": first, "last": last}
        )
        changes = {}
        self.unanswered = 0
        async with asyncio.timeout(timeout):
            while True:
                line = await self.log.get()
                if "giving up" in line:
                    self.unanswered += 1
                if m := CHANGED.search(line):
                    changes[int(m[1], 16)] = (int(m[2], 16), int(m[3], 16))
                if DUMP_DONE.search(line):
                    return changes

    async def watch(self, seconds: float) -> list[str]:
        """Collect device log lines for a while (motor reactions, reports, ...)."""
        self.drain()
        await asyncio.sleep(seconds)
        return [line for line in self.drain() if "dooya_bidir" in line]


# Registers dumped after every action: state, limits, favourites, settings, 0x87 flags, controller table, 0xF0
DUMP_RANGES = ((0x00, 0x5F), (0x80, 0x87), (0x94, 0xA7), (0xF0, 0xF7))
RESULTS = "explore_results.txt"
# Actions that did nothing with param 00 (ACTIONS.md, 2026-11-10), for --nothing
NOTHING = {
    0x07, 0x08, 0x0E, 0x0F, 0x10, 0x11, 0x12, 0x1E, 0x1F, 0x20, 0x23, 0x24, 0x28, 0x29, 0x2E, 0x2F, 0x30,
    *range(0x35, 0x47), 0x4B, 0x4C, 0x4F, 0x50, *range(0x53, 0x57), 0x5B, *range(0x5D, 0x71), *range(0x77, 0x100),
}


def payload_hex(payload: list[int]) -> str:
    return " ".join(f"{b:02X}" for b in payload)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Scan 02 03 <action> <param> actions one by one")
    parser.add_argument("first", type=lambda v: int(v, 0), nargs="?", default=0, help="first action, e.g. 0x20")
    parser.add_argument("last", type=lambda v: int(v, 0), nargs="?", default=0, help="last action, e.g. 0xFF")
    parser.add_argument("--payload", type=bytes.fromhex, help='send this payload once instead of actions, e.g. "02 05 01"')
    parser.add_argument("--param", type=lambda v: int(v, 0), default=0x00, help="param byte (default 0x00)")
    parser.add_argument("--param2", type=lambda v: int(v, 0), help="second param byte (5-byte form)")
    parser.add_argument("--nothing", action="store_true", help="only the actions that did nothing with param 00")
    parser.add_argument("--no-dump", action="store_true", help="only send and watch the log, no register dumps")
    parser.add_argument("--wait", type=float, default=4.0, help="seconds to watch after each action")
    args = parser.parse_args()

    client = APIClient(os.environ["DOOYA_HOST"], 6053, None, noise_psk=os.environ.get("DOOYA_KEY"))
    await client.connect(login=True)
    _, services = await client.list_entities_services()
    log: asyncio.Queue[str] = asyncio.Queue()
    client.subscribe_logs(
        lambda msg: log.put_nowait(ANSI.sub("", msg.message.decode(errors="replace"))),
        log_level=LogLevel.LOG_LEVEL_DEBUG,
    )
    ex = Explorer(client, {s.name: s for s in services}, log)

    async def dump_all() -> tuple[dict, int]:
        changes, unanswered = {}, 0
        if args.no_dump:
            return changes, unanswered
        for first, last in DUMP_RANGES:
            changes |= await ex.dump(first, last)
            unanswered += ex.unanswered
        return changes, unanswered

    try:
        if not args.no_dump:
            print("baseline dump...")
            await dump_all()
        with open(RESULTS, "a") as out:
            extra = [] if args.param2 is None else [args.param2]
            if args.payload is not None:
                payloads = [list(args.payload)]
            else:
                actions = [a for a in range(args.first, args.last + 1) if not args.nothing or a in NOTHING]
                payloads = [[0x02, 0x03, a, args.param, *extra] for a in actions]
            for payload in payloads:
                await ex.send(payload)
                lines = await ex.watch(args.wait)
                changes, unanswered = await dump_all()

                acked = any(f"RX {MOTOR}" in l and "[ack" in l for l in lines)
                programming = any("-> FFFFFFFF" in l for l in lines)
                reports = [l for l in lines if f"RX {MOTOR}" in l and "[2way" in l]
                diff = " ".join(f"{r:02X}:{o:02X}->{n:02X}" for r, (o, n) in sorted(changes.items()))
                notes = []
                if not acked:
                    notes.append("NO ACK")
                if unanswered:
                    notes.append(f"{unanswered} READ(S) UNANSWERED")
                if programming:
                    notes.append("PROGRAMMING MODE (reports to FFFFFFFF)")
                if reports:
                    notes.append(f"{len(reports)} report(s)")
                if args.payload is not None:
                    label = "payload " + payload_hex(payload)
                else:
                    label = f"action {payload[2]:02X} param " + payload_hex(payload[3:])
                summary = f"{label}: " + (
                    "; ".join(notes + ([diff] if diff else [])) or "nothing"
                )
                print(summary)
                out.write(summary + "\n")
                out.flush()

                if notes or changes:
                    for line in lines:
                        print("   ", line)
                    answer = input("continue / stop? [C/s] ").strip().lower()
                    if answer == "s":
                        break
    finally:
        await client.disconnect()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
