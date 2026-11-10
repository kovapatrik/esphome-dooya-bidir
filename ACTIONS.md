# Dooya bidirectional motor: actions

Tested motor: **Dooya DM45EV/S** (`0CCB3466`), bridge (this component) `D51CDA78`. Register numbers refer to [REGISTER_MAP.md](REGISTER_MAP.md).

Legend: ✅ confirmed · ⚠️ does something, meaning uncertain / risky · ✗ tried, no effect · — not tested

## Format

`02 03 <action> <param> [<param2>]`, two-way, sent to the motor's address (`groups 0001`).

- The motor **ACKs every action, known or not**, before acting on it. An ACK says nothing about whether the action was understood.
- A movement is followed by the unsolicited status report `04 04 02 …` (registers 0x02–05).
- While in programming mode, the motor sends its reports to `FFFFFFFF`.

## Action map

| Action | Name | Result on DM45EV/S | Status |
|---|---|---|---|
| `01` | open | moves up | ✅ |
| `02` | close | moves down | ✅ |
| `03` | stop | stops | ✅ |
| `04` | step up | small step **up** (about −1.1 %, occasionally tiny), param ignored | ✅ |
| `05` | step down | small step **down** (+1.00 %), param ignored; ignored on every second send | ✅ |
| `06` | favourite 1 | goes to favourite 1 (0x2D–30) | ✅ |
| `07` | — | nothing (4- and 5-byte forms, various params). Re-tested 2026-11-10 with register diffs (favourite 1 unset): no change | ✗ |
| `08` | — | nothing (4- and 5-byte forms, various params). Re-tested 2026-11-10 with register diffs (favourite 1 unset): no change | ✗ |
| `09` | jog up | small step **up**: 35.70 % → 34.63 % (encoder −15 counts). Param ignored: `0A` gave the same step. 2026-11-10 | ✅ |
| `0A` | jog down | small step **down**: 34.63 % → 35.70 % (encoder +18 counts). Param ignored: `0A` gave the same step. 2026-11-10 | ✅ |
| `0B` | favourite 2 | goes to favourite 2 (0x31–34) | ✅ |
| `0C` | favourite 3 | goes to favourite 3 (0x35–38). Did nothing while favourite 3 was unset. 2026-11-10 | ✅ |
| `0D` | favourite 4 | goes to favourite 4 (0x39–3C). Did nothing while favourite 4 was unset. 2026-11-10 | ✅ |
| `0E` | — | nothing | ✗ |
| `0F` | — | nothing: no ACK problems, no movement, no register changes (param 00, limits set). Blindding's "open limit?" guess not confirmed. 2026-11-10 | ✗ |
| `10`–`12` | — | nothing | ✗ |
| `13` | pair bridge | pairs the sender as bridge (motor must be in P2 mode). Reply: ACK `00 <code>`, code differs per model (`03`, `05`) | ✅ |
| `14` | — | jig + beeps; reports go to `FFFFFFFF`. Probably **enters favourite-programming mode** | ⚠️ |
| `15` | direction normal | sets 0x45 = `01`: jiggle, position scale flips (87 % → 12 %). Idempotent | ✅ |
| `16` | direction reversed | sets 0x45 = `02`: jiggle, position scale flips (9 % → 89 %). Idempotent | ✅ |
| `17` | direction toggle | toggles 0x45: jiggle, scale flips. Prefer `15` / `16` | ✅ |
| `18` | save favourite 2 | stores the current position as favourite 2 (0x31–34), 0x46 bit 1; double jig + beeps. 2026-11-10 | ✅ |
| `19` | delete favourite 2 | favourite 2 (0x31–34) → `4F FF FF FF` (unset), small move + report; 0x46 unchanged (favourite-2 bit was already clear) (param 00). 2026-11-10 | ✅ |
| `1A` | save favourite 3 | favourite 3 (0x35–38) = current encoder (`500001E7`), 0x46 bit 2 set, small move + report (param 00). 2026-11-10 | ✅ |
| `1B` | delete favourite 3 | favourite 3 → `4F FF FF FF`, 0x46 bit 2 cleared, report (param 00). 2026-11-10 | ✅ |
| `1C` | save favourite 4 | favourite 4 (0x39–3C) = current encoder (`500001EA`), 0x46 bit 3 set, small move + report (param 00). 2026-11-10 | ✅ |
| `1D` | delete favourite 4 | favourite 4 → `4F FF FF FF`, 0x46 bit 3 cleared, small move + report (param 00). 2026-11-10 | ✅ |
| `1E`, `1F` | — | nothing (param 00). 2026-11-10 | ✗ |
| `20` | — | nothing (param 00). 2026-11-10 | ✗ |
| `21` | — | tiny movement (encoder +8), report (param 00). 2026-11-10 | ⚠️ |
| `22` | — | tiny movement (encoder +8), report (param 00). 2026-11-10 | ⚠️ |
| `23`, `24` | — | nothing (param 00). 2026-11-10 | ✗ |
| `25` | save favourite 1? | favourite 1 (0x2D–30) overwritten with ≈ current position; 0x46 `03` → `01` (favourite-2 bit cleared); 0x0C changed (param 00). 2026-11-10 | ⚠️ |
| `26` | delete favourite 1 | favourite 1 → `4F FF FF FF`, 0x46 bit 0 cleared, 0x0C → `00`, 0x20 `E0` → `C0`; `06` does nothing afterwards. 2026-11-10 | ✅ |
| `27` | save favourite 1 | stores the current position as favourite 1 (0x2D–30), 0x46 bit 0, 0x20 → `E0`; go-to with `06` confirmed. Also clears the bits of favourites 2–4 in 0x46 (`0E` → `01`), but their positions stay in 0x31–3C and go-to (`0B`) still works. 2026-11-10 | ✅ |
| `28`, `29` | — | nothing (param 00). 2026-11-10 | ✗ |
| **`2A`** | **erase limits** | **DANGER: both end limits → `4F FF FF FF`**, position → 0 %, encoder reset to ≈ `50000000`, 0x02 `1C` → `10`, 0x40 `03` → `00`, 0x4A `00` → `01`, favourites cleared. Limits must be set again with the remote. 2026-11-10 | ⚠️ |
| `2B` | — | tiny movement, 0x06 `6C` → `FA` (param 00; motor had no limits at this point). 2026-11-10 | ⚠️ |
| `2C` | position reset? | **position lost**: 0x02 `1C` → `76`, reported position jumps to ≈ 0 % (blind didn't move, encoder unchanged, limits kept). HA then shows the wrong position. Fixed by running to the top limit with the remote (0x02 back to `1C`). The ACK came back garbled, so it was sent 3 times. 0xF0 `00` → `01` around this time (param 00). 2026-11-10 | ⚠️ |
| `2D` | position reset? | like `2C`: 0x02 `1C` → `78`, whole % (0x04) → `00`, encoder and limits unchanged (param 00). 2026-11-10 | ⚠️ |
| `2E`–`30` | — | nothing (param 00, motor in the `2D` state). 2026-11-10 | ✗ |
| `31` | enter limit-setting mode | 0x4A `00` → `01` **without erasing the limits**; tiny move + report. The remote then only jogs, bridge commands still work. Leave with `32` (param 00). 2026-11-10 | ✅ |
| `32` | leave limit-setting mode | 0x4A `01` → `00`, the remote works normally again; tiny move + report (param 00, re-tested). In the scan its ACK was lost, so it's unclear whether it also restored the position after `2D`. 2026-11-10 | ✅ |
| `33` | — | 0x02 `78` → `1C` (ends the `2C`/`2D` state), 0x3D/5B jump `32` → `CF`; tiny move + report (param 00). 2026-11-10 | ⚠️ |
| `34` | toggle 0x51 | **toggles 0x51** (`00` ↔ `01`, unknown setting next to rewind/sensitivity); tiny move + report (param 00). 2026-11-10 | ⚠️ |
| `35`–`3E` | — | nothing (param 00). 2026-11-10 | ✗ |
| `3F` | — | nothing (param 00; 2 reads of the dump unanswered). 2026-11-10 | ✗ |
| `40`–`46` | — | nothing (param 00). 2026-11-10 | ✗ |
| `47` | — | **0x06 `FA` → `04`**; tiny move + report (param 00). 2026-11-10 | ⚠️ |
| `48` | — | **0x06 `04` → `FA`**; tiny move + report (param 00). 2026-11-10 | ⚠️ |
| `49` | — | **0x4E → `FF`** (undoes `4A`); 2 jiggles + 3 beeps (param 00). 2026-11-10 | ✅ |
| `4A` | — | **0x4E `FF` → `55`**; tiny move + report (param 00). 2026-11-10 | ⚠️ |
| `4B`, `4C` | — | nothing (param 00). 2026-11-10 | ✗ |
| `4D` | — | **0x0B `07` → `08`**; tiny move + report (param 00). 2026-11-10 | ⚠️ |
| `4E` | — | **0x0B `08` → `07`** (`4D`/`4E` = up/down pair for 0x0B); tiny move + report (param 00). 2026-11-10 | ⚠️ |
| `4F`, `50` | — | nothing (param 00). 2026-11-10 | ✗ |
| `51` | — | **0x4F `FF` → `55`**; tiny move + report (param 00). 2026-11-10 | ⚠️ |
| `52` | — | **0x4F `55` → `FF`** (`51`/`52` = set/clear pair for 0x4F, confirmed twice; 0x4E's clear not found, `4B` did nothing) (param 00). 2026-11-10 | ⚠️ |
| `53`–`56` | — | nothing (param 00). 2026-11-10 | ✗ |
| `57` | set 0x87 bit 2 | 0x87 \|= `04`; 2 jiggles + 3 beeps (param 00). 2026-11-10 | ✅ |
| `58` | clear 0x87 bit 2 | 0x87 &= ~`04`; 1 jiggle + long beep (param 00). 2026-11-10 | ✅ |
| `59` | **signal repeater on** | 0x85 \|= `08` (same as the remote's P2, hold P2 5 s); 2 jiggles + 3 beeps (param 00). 2026-11-10 | ✅ |
| `5A` | **signal repeater off** | 0x85 &= ~`08`; 1 jiggle + long beep (param 00). 2026-11-10 | ✅ |
| `5B` | — | nothing (param 00). 2026-11-10 | ✗ |
| `5C` | — | **longer jiggle, no beep, no report**; moved back exactly to the position before `5A`. Possibly enters a mode (param 00). 2026-11-10 | ⚠️ |
| `5D`–`70` | — | nothing (param 00). 2026-11-10 | ✗ |
| `71` | set 0x87 bit 3 | 0x87 \|= `08`; 2 jiggles + 3 beeps ("on") (param 00). 2026-11-10 | ✅ |
| `72` | clear 0x87 bit 3 | 0x87 &= ~`08`; 1 jiggle + long beep ("off") (param 00). 2026-11-10 | ✅ |
| `73` | set 0x87 bit 4 | 0x87 \|= `10`; 2 jiggles + 3 beeps (param 00). 2026-11-10 | ✅ |
| `74` | clear 0x87 bit 4 | 0x87 &= ~`10` (from the scan); 1 jiggle + long beep (param 00). 2026-11-10 | ⚠️ |
| `75` | clear 0x87 bit 5 | 0x87 &= ~`20`; 1 jiggle + long beep (param 00). 2026-11-10 | ✅ |
| `76` | set 0x87 bit 5 | 0x87 \|= `20`; 2 jiggles + 3 beeps (param 00). 2026-11-10 | ✅ |
| `77`–`7E` | — | nothing (param 00). 2026-11-10 | ✗ |
| `7F` | — | nothing (param 00; 5 reads of the dump unanswered, as with `3F`) . 2026-11-10 | ✗ |
| `80`–`FF` | — | nothing (param 00). Some dumps had unanswered reads (`C9`, `D2`–`D4`, `D8`, `E5`, `FD`, `FE`), no changes in the answered ones; `FE` re-tested. 2026-11-10 | ✗ |

**Scan note (2026-11-10):** `20`–`2B` were scanned in one run, so each result after `25` started from the state the previous action left behind. Re-test the ⚠️ ones one at a time on a fully configured motor (limits + favourites set).

**Favourites** (all confirmed 2026-11-10, available as buttons): save/delete come in pairs: `18`/`19` favourite 2, `1A`/`1B` favourite 3, `1C`/`1D` favourite 4. Favourite 1: `27` save, `26` delete (`25` also saves, not re-tested). Favourite 1 is the remote's middle position: P2, Stop, Stop changes exactly the same registers as `27` (0x2D–30, 0x46 bit 0, 0x20 → `E0`, 0x0C), confirmed 2026-11-10. Saving stores the current encoder position. Each step is a small jiggle with a status report. Go-to is `06` / `0B` / `0C` / `0D`. Saving favourite 1 clears the 0x46 bits of favourites 2–4, but their go-to keeps working.

`04`/`05` and `09`/`0A` all step about 1 %. The difference between "step" and "jog" is unknown.

## Still missing from bridge mode

Settings that so far can only be changed with the remote:

| Setting | Register | Remote procedure |
|---|---|---|
| Obstacle sensitivity | 0x53 | P2, Stop, Down (next level) |
| Rewind at obstacle | 0x52 | P2, Down, Down (toggle) |
| End limits | 0x25–2C | limit programming (`0F`?) |
| Bridge group | controller table, 0x96… | pairing (`13` with another `groups` value?) |

## Other commands

| Payload | Meaning | Status |
|---|---|---|
| `02 02 <button> 00` | remote button press (one-way, from remotes): Up `01`/`0B`, Down `02`/`0C`, Stop `03`, P2 `0A`, Favourite `13` | ✅ from the remote |
| `02 04 <mode> <pos %> <tilt °>` | move: mode `40` position, `20` tilt, `60` both | ✅ (position) |
| `05 <len> <reg>` | read registers, reply `04 <len> <reg> <data…>` | ✅ |
| `01` / `03` / `06` / `07` `<len> <reg> <data…>` | attempted register writes | ✗ (ignored) |
| `01` / `03` / `06` / `07` / `08` `<reg> <len> <data…>`, `06 <reg> <data>` | register writes in the RS485 order (register first), tested on 0x53 | ✗ ignored (2026-11-10) |
| `02 05 02`, `02 06 03`, `02 0F` | Dooya RS485 control commands (set limit, run to limit, reverse) sent as `02 <cmd> <data>` | ✗ ignored (2026-11-10) |

### Group frames from the bridge (2026-11-10)

A remote's "all blinds" mode sends `dst` = itself with `groups FFFF`. From the bridge, the same layout was **ignored** (no movement, no ACK):

- one-way `02 02 02 00` (Down), `groups FFFF`, counter 0 and `0x0100`+
- two-way `02 03 02 00` (close), `groups FFFF`

Not yet tried: `groups 0001` (the bridge slot's mask), high counters (`0x2000`+).
