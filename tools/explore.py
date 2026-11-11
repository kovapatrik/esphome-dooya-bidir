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

    async def send(
        self, payload: list[int], twoway: bool = True, retry: bool = False, address: str = MOTOR,
        groups: int = 1, counter: int = 0, src: str = "",
    ) -> None:
        """Sent once by default: unknown actions may toggle something, so a lost ACK mustn't resend them."""
        await self.client.execute_service(
            self.services["send_payload"],
            {"address": address, "payload": payload, "twoway": twoway, "retry": retry,
             "groups": groups, "counter": counter, "src": src},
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
        """Collect device log lines since the last drain() and for a while (motor reactions, reports, ...)."""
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
# --command: known commands (button, action, move) and the dangerous ones (02 07, 02 08: may erase pairing/limits)
SKIP_COMMANDS = {0x02, 0x03, 0x04, 0x07, 0x08}


def payload_hex(payload: list[int]) -> str:
    return " ".join(f"{b:02X}" for b in payload)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Scan 02 03 <action> <param> actions one by one")
    parser.add_argument("first", type=lambda v: int(v, 0), nargs="?", default=0, help="first action, e.g. 0x20")
    parser.add_argument("last", type=lambda v: int(v, 0), nargs="?", default=0, help="last action, e.g. 0xFF")
    parser.add_argument("--payload", type=bytes.fromhex, action="append",
                        help='send this payload instead of actions, e.g. "02 05 01"; repeat the option for a sequence')
    parser.add_argument("--repeat", type=int, default=1, help="send each payload N times, counter +1 each (like a remote)")
    parser.add_argument("--gap", type=float, default=0.084, help="seconds between repeated frames (remote: 84 ms)")
    parser.add_argument("--param", type=lambda v: [int(x, 0) for x in v.split(",")], default=[0x00],
                        help="param byte(s), comma-separated: every action is sent with each (default 0x00)")
    parser.add_argument("--param2", type=lambda v: int(v, 0), help="second param byte (5-byte form)")
    parser.add_argument("--command", action="store_true",
                        help="scan command bytes 02 <cmd> <param> [<param2>] instead of actions (skips 02-04, 07, 08)")
    parser.add_argument("--nothing", action="store_true", help="only the actions that did nothing with param 00")
    parser.add_argument("--no-dump", action="store_true", help="only send and watch the log, no register dumps")
    parser.add_argument("--wait", type=float, default=4.0, help="seconds to watch after each action")
    parser.add_argument("--dst", default=MOTOR, help="destination address (hex), e.g. the bridge's own for group frames")
    parser.add_argument("--groups", type=lambda v: int(v, 0), default=1, help="groups header field (default 0x0001)")
    parser.add_argument("--counter", type=lambda v: int(v, 0), default=0, help="counter header field (default 0)")
    parser.add_argument("--yes", action="store_true", help="never stop to ask, just log")
    parser.add_argument("--src", default="", help="send as this controller address (hex), default: the bridge")
    parser.add_argument("--oneway", action="store_true", help="send one-way instead of two-way")
    args = parser.parse_args()

    client = APIClient(os.environ["DOOYA_HOST"], 6053, None, noise_psk=os.environ.get("DOOYA_KEY"))
    await client.connect(login=True)
    _, services = await client.list_entities_services()
    log: asyncio.Queue[str] = asyncio.Queue()
    client.subscribe_logs(
        lambda msg: log.put_nowait(ANSI.sub("", msg.message.decode(errors="replace"))),
        log_level=LogLevel.LOG_LEVEL_VERBOSE,  # RX/TX lines are VERBOSE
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
            # Each step is a sequence of frames, sent back to back before watching
            if args.payload is not None:
                steps = [[list(p) for p in args.payload]]
            elif args.command:
                commands = [c for c in range(args.first, args.last + 1) if c not in SKIP_COMMANDS]
                steps = [[[0x02, c, p, *extra]] for c in commands for p in args.param]
            else:
                actions = [a for a in range(args.first, args.last + 1) if not args.nothing or a in NOTHING]
                steps = [[[0x02, 0x03, a, p, *extra]] for a in actions for p in args.param]
            for frames in steps:
                payload = frames[0]
                counter = args.counter
                ex.drain()  # from here on, keep everything (an ACK arrives ~25 ms after the send)
                for frame in frames:
                    for _ in range(args.repeat):
                        await ex.send(frame, twoway=not args.oneway, address=args.dst, groups=args.groups,
                                      counter=counter, src=args.src)
                        counter += 1
                        await asyncio.sleep(args.gap)
                lines = await ex.watch(args.wait)
                changes, unanswered = await dump_all()

                acks = sorted({l.split("RX ")[1][:8] for l in lines if "RX " in l and "[ack" in l})
                acked = MOTOR in acks
                programming = any("RX " in l and "-> FFFFFFFF" in l for l in lines)
                reports = [l for l in lines if f"RX {MOTOR}" in l and "[2way" in l]
                diff = " ".join(f"{r:02X}:{o:02X}->{n:02X}" for r, (o, n) in sorted(changes.items()))
                notes = []
                if not acked:
                    notes.append("NO ACK")
                if acks and acks != [MOTOR]:
                    notes.append("ACKs from " + " ".join(acks))
                if unanswered:
                    notes.append(f"{unanswered} READ(S) UNANSWERED")
                if programming:
                    notes.append("PROGRAMMING MODE (reports to FFFFFFFF)")
                if reports:
                    notes.append(f"{len(reports)} report(s)")
                if args.payload is not None:
                    label = "payload " + " + ".join(payload_hex(f) for f in frames)
                    if args.repeat > 1:
                        label += f" (x{args.repeat} each)"
                else:
                    kind = "command" if args.command else "action"
                    label = f"{kind} {payload[1 if args.command else 2]:02X} data " + payload_hex(payload[2 if args.command else 3:])
                summary = f"{label}: " + (
                    "; ".join(notes + ([diff] if diff else [])) or "nothing"
                )
                print(summary)
                out.write(summary + "\n")
                out.flush()

                if notes or changes:
                    for line in lines:
                        print("   ", line)
                    if args.yes or not sys.stdin.isatty():
                        continue
                    answer = input("continue / stop? [C/s] ").strip().lower()
                    if answer == "s":
                        break
    finally:
        await client.disconnect()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
