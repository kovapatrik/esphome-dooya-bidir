# Dooya bidirectional motor: register map

Tested motor: **Dooya DM45EV/S** (address `0CCB3466`), remote `126CBB5E`, bridge (this component) `D51CDA78`.
Earlier notes were taken with a blindding bridge at `78DA1CD5`.

Legend: ✅ confirmed · ❓ observed, meaning uncertain · — nothing seen

## Reading

- Request: `05 <len> <reg>` (two-way). `len` 1–8 works.
- Reply: `04 <len> <reg> <data…>`, about 500 ms after the motor's ACK.
- The whole range 0x00–0xFF answers. Reading `0xF8` returned **16 bytes** (`04 10 F8 …`), although 8 were requested (see 0xF8).
- After every movement the motor sends 0x02–0x05 unsolicited (`04 04 02 …`) to its paired bridge. Before pairing, and while in programming mode, it sends them to `FFFFFFFF`.
- Writing registers (opcodes `01`, `03`, `06`, `07`) is ignored. Settings change only through actions or remote procedures.

Values below come from full dumps on 2026-11-08 and a 0x00–0xFF dump on 2026-11-10 ("then → now" where they differ).
Two full dumps at rest are identical: nothing changes on its own. Movement changes 0x04–05, the encoder (0x21–24, mirrored at 0x5C–5F) and 0x3D/0x5B.

## 0x00–0x7F: state and settings

| Addr | Example | Meaning | Status |
|---|---|---|---|
| 0x00–01 | `00 00` | ? | ❓ |
| 0x02 | `1C` | status/config bits: `10` without limits, `1C` with limits set (`0x0C` = limits set?), `76` after action `2C` (position lost, cleared by a run to the end limit), `6C` after a power cycle | ❓ |
| **0x03** | `00` | **Where the motor last stopped**: `00` between the limits, `60` at the top limit, `70` at the bottom limit. It changes only when the motor stops, so during a move it keeps the old value (2026-11-11: `00` while closing from the middle, `70` while opening from the bottom). `10` ("moving") was seen early on but not again. No obstacle value: the motor didn't stop when held, even at sensitivity mode II (going down, a fabric blind just goes slack) | ✅ |
| **0x04** | `23` | **Position, whole %**: 0 = open, 100 = closed. Reversing the direction flips the scale together with open/close | ✅ |
| **0x05** | `B4` | **Position, fraction in 1/256 %** (0x04–05 = 8.8 fixed point) | ✅ |
| 0x06 | `6C` → `FA` | ? Changed to `FA` by action `2B` (run while the motor had no limits) and stayed | ❓ |
| 0x07–0A | `00 …` | ? | ❓ |
| 0x0B–0C | `07 C5` | 0x0B constant `07`; **0x0C changes with favourite 1** (`C5` → `A3` save → `00` delete → `A4` save; `00` while unset) | ❓ |
| 0x0D–0F | `00 00 00` | ? | ❓ |
| 0x10 | `03` | ? (string length/type?) | ❓ |
| **0x11–18** | `44 4D 34 35 45 56 2F 53` | **Model, ASCII**: `DM45EV/S` | ✅ |
| 0x19–1A | `02 19` | firmware/hardware version? Also at the start of the 0xF8 block | ❓ |
| 0x1B–1E | `00 00 00 00` | ? | ❓ |
| 0x1F | `00` | ? | ❓ |
| **0x20** | `E0` | **flags** (read as "battery" by blindding): `E0` limits + favourite 1, `C0` limits only, `00` no limits. So `0x80`/`0x40` = limits?, **`0x20` = favourite 1 set**. Also follows the model in the 0xF8 block | ✅ |
| **0x21–24** | `4F FF F8 54` | **Encoder position** (big-endian, centred on `0x50000000`) | ✅ |
| **0x25–28** | `4F FF F4 10` | **Top limit** (0 %, encoder). `4F FF FF FF` = not set (after action `2A`) | ✅ |
| **0x29–2C** | `50 00 00 2F` | **Bottom limit** (100 %, encoder). `4F FF FF FF` = not set | ✅ |
| **0x2D–30** | `4F FF FC 85` | **Favourite 1** (encoder) = the remote's middle position (P2, Stop, Stop). `4F FF FF FF` = not set | ✅ |
| **0x31–34** | `4F FF F9 99` | **Favourite 2** (encoder) | ✅ |
| **0x35–38** | `00 00 00 00` | **Favourite 3** (encoder). Saved with action `1A`, deleted with `1B` (then `4F FF FF FF`) | ✅ |
| **0x39–3C** | `00 00 00 00` | **Favourite 4** (encoder). Saved with action `1C`, deleted with `1D` | ✅ |
| 0x3D | `1C` | **moves with the encoder**: encoder low byte (0x24) − a constant (jog tests 2026-11-10: `1C`→`0D`→`1F` with 0x24 `54`→`45`→`57`, offset `0x38`). After the limits were set again the offset is `0x2F`, so it's relative to something limit-related. Mirrored at 0x5B (0x87 too?) | ❓ |
| 0x3E–3F | `00 00` | ? | ❓ |
| 0x40 | `03` | **limits set**: `00` without limits, `03` with both (bit 0 top, bit 1 bottom?) | ❓ |
| 0x41–44 | `00 …` | ? | ❓ |
| **0x45** | `01` | **Direction**: `01` normal, `02` reversed. Set with actions `15` / `16`, toggle `17` | ✅ |
| **0x46** | `03` | **Favourites set**, bitmask: bit 0–3 = favourite 1–4 (bit 2/3 confirmed with `1A`–`1D`) | ✅ |
| 0x47 | `02` → `03` → `01` | not the number of used slots: dropped to `01` after a power cycle with 3 slots still used, back to `03` later. Maybe the slot of the last controller heard? | ❓ |
| 0x48 | `01` | ? (constant) | ❓ |
| 0x49 | `00` | ? | ❓ |
| **0x4A** | `00` | **limit-setting mode**: `01` after the limits were erased (the motor only jogs), `00` once both limits are set. Also entered with action `31` and left with `32` (limits kept) | ✅ |
| 0x4B–4C | `00 00` | ? | ❓ |
| 0x4D | `01` | ? (constant) | ❓ |
| 0x4E | `FF` | ? `55` with action `4A`, `FF` with `49` | ❓ |
| 0x4F | `FF` | ? `55` with action `51`, `FF` with `52` | ❓ |
| 0x50 | `00` → `01` | ? (changed between the dumps) | ❓ |
| 0x51 | `00` | ? | ❓ |
| **0x52** | `01` | **Rewind at obstacle** (DM45EAF/S manual: "sensitive stall detection" / "resistance and rebound"): `01` on, `00` off. Remote: P2, Down, Down (toggle) | ✅ |
| **0x53** | `00` → `02` | **Obstacle sensitivity**: `00` mode I = medium, factory default (1 beep), `01` mode II = high (2), `02` mode III = low (3), per the Aluprof EV/Y manual. Remote: P2, Stop, Down (next level) | ✅ |
| 0x54–5A | `00 …` | ? | ❓ |
| 0x5B | `1C` | mirrors 0x3D | ✅ |
| 0x5C–5F | `4F FF F8 54` | mirrors the encoder (0x21–24) | ❓ |
| 0x60–7F | `00 …` | all zero | — |

### Encoder → percent

```
pct = (encoder − top_limit) / (bottom_limit − top_limit) × 100
```

Example (limits before 2026-11-10): top `0x4FFFF410` (−3056), bottom `0x5000002F` (+47), range 3103 counts. Encoder `0x4FFFF636` (−2506) gives 17.7 %, matching 0x04–05 = `11 B4` = 17.70 %.

## 0x80–0xFF: controllers and info

| Addr | Example | Meaning | Status |
|---|---|---|---|
| 0x80–81 | `00 00` | ? | ❓ |
| 0x82 | `31` | ? | ❓ |
| 0x83–84 | `00 00` | ? | ❓ |
| **0x85** | `00` | **signal repeater**: bit 3 (`08`); on/off with actions `59`/`5A`, or the remote: P2, then hold P2 5 s (2026-11-10). Other bits unknown | ✅ |
| 0x86 | `00` | ? | ❓ |
| **0x87** | `1C` | **on/off settings, bitfield**: bit 3 (`08`) set/clear with actions `71`/`72`, bit 4 (`10`) `73`/`74`, bit 5 (`20`) `76`/`75`. Bit 2 (`04`) set/clear with `57`/`58`. Meaning of the bits unknown (not signal repeater, rewind or limit mode; flipping any single bit didn't change the power-on behaviour: 1 beep at power-off, one jiggle at power-on. Remaining candidates: jog mode, wall-switch mode). Original value `1C`, now `38` | ✅ |
| 0x88–93 | `00 …` | ? | ❓ |
| **0x94** | `02` | **number of remote slots** (slots 2–11); the bridge slot (1) isn't counted. Living room: 2 remotes → `02`, bedrooms: 3 → `03` (2026-11-11) | ✅ |
| 0x95 | `00` | ? | ❓ |
| **0x96–D7** | see below | **Controller table**: 11 slots of 6 bytes | ✅ |
| 0xD8–DB | `00 00 00 00` | ? | ❓ |
| 0xDC–DF | `FF FF FF FF` | ? (an extra empty slot without the group bytes?) | ❓ |
| 0xE0–E5 | `01 F1 00 81 01 15` | changes on a power cycle: → `02 01 00 8B 02 16` (E0, E4, E5 +1). **0xE5 counts power cycles too** (`16` → `1A` after 4 more, like 0xF6). Maybe 0xE4–E5 is a 16-bit counter | ❓ |
| 0xE6–EF | `00 …` | ? | ❓ |
| **0xF0** | `05` | **counts "adjust upper limit"**: +1 each time action `2C` acts or the remote's Up+Stop is held to start adjusting the upper limit (`00` → `01` on 2026-11-10, `01` → `02` → `03` → `04` with `2C` on 2026-11-11, `04` → `05` with Up+Stop on 2026-11-13) | ✅ |
| 0xF1–F5 | `00 …` | ? | ❓ |
| **0xF6** | `1A` | **power-on counter**: +1 per power cycle (`1A` → `1B` → `1F` after 4 more) | ✅ |
| 0xF7 | `00` | ? | ❓ |
| 0xF8 | 16-byte block | reading 0xF8 returns `02 19 "DM45EV/S" E0 00 00 00 00 00`: version (0x19–1A), model, `E0` (0x20). Device info block? | ❓ |

### Controller table (0x96–0xD7)

Each slot is `address (4, big-endian)` + `group mask (2, big-endian)`. Empty slots are `FF FF FF FF 00 00`. There is no type byte, but **slot 1 is reserved for the bridge** and remotes use slots 2–11 (counted in 0x94). A remote's group mask is the channel the motor was paired on, one bit per channel (channel 1 = `0001`, 2 = `0002`, 3 = `0004`, …); a remote frame acts when its `groups` overlaps the mask (the "all channels" button sends `FFFF`). The bridge's mask is whatever its pair request sent (`0001`).

| Slot | Addr | Address | Groups | Controller |
|---|---|---|---|---|
| 1 | 0x96–9B | `D51CDA78` | `0001` | this component (paired with action `13`, `groups 0001`) |
| 2 | 0x9C–A1 | `126CBB5E` | `0001` | the remote, channel 1 |
| 3 | 0xA2–A7 | `70925B00` | `0001` | another remote, channel 1 |
| 4–11 | 0xA8–D7 | `FFFFFFFF` | `0000` | empty |

All four motors (2026-11-11):

| Motor | 0x94 | Slot 1 (bridge) | Remote slots |
|---|---|---|---|
| Living Room `0CCB3466` | `02` | `D51CDA78` `0001` | `126CBB5E` `0001`, `70925B00` `0001` |
| Bed Room 1 `47C95E5E` | `03` | `D51CDA78` `0001` | `268F59B3` `0002`, `126CBB5E` `0002`, `70925B00` `0002` |
| Bed Room 2 `37B89A16` | `03` | `D51CDA78` `0001` | `268F59B3` `0004`, `126CBB5E` `0004`, `70925B00` `0004` |
| Bed Room 3 `A36DAAC7` | `03` | `D51CDA78` `0001` | `268F59B3` `0008`, `126CBB5E` `0008`, `70925B00` `0008` |

`126CBB5E`, `70925B00` and `268F59B3` are all remotes, with the blinds on channels 1–4 (`268F59B3` has no living room).

Open questions:
- **Does pairing with another `groups` value change slot 1's mask?** The pair request always used `groups 0001` so far.
- **One bridge slot only?** The motor was paired to blindding (`78DA1CD5`) before this component (`D51CDA78`), but `78DA1CD5` is no longer in the table. Pairing a new bridge may replace the old one, while remotes get their own slots. Re-pairing the same bridge several times left a single `D51CDA78` entry.
- **Group frames from the bridge are ignored** (`groups FFFF`/`0001`, one-way bursts copied from the remote, two-way, broadcast `dst`), although the slot looks like the remote's. See ACTIONS.md, "Group frames". Untested: pairing the bridge with another `groups` value.
