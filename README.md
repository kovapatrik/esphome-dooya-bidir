# ESPHome Dooya bidirectional

An ESPHome external component that controls Dooya bidirectional (433 MHz) blind motors through a CC1101 radio. The ESP pairs with each motor as a bridge, so it can move the blinds and also read their position and settings back.

Tested with a Dooya DM45EV/S motor, an ESP32-C3 and ESPHome 2026.10. Other Dooya bidirectional motors and rebrands (Brel, Motionblinds and others) probably use the same protocol, but haven't been tested.

## Hardware

- An ESP32 with a CC1101 module (433 MHz version) on SPI
- `GDO0` of the CC1101 connected to a GPIO

## Configuration

```yaml
external_components:
  - source: github://kovapatrik/esphome-dooya-bidir

spi:
  clk_pin: GPIO4
  miso_pin: GPIO5
  mosi_pin: GPIO6

cc1101:
  id: radio
  cs_pin: GPIO7
  gdo0_pin: GPIO2
  frequency: 433.925MHz
  modulation_type: GFSK
  symbol_rate: 40000
  fsk_deviation: 20kHz
  sync1: 0x2D
  sync0: 0xD4
  sync_mode: 30/32
  num_preamble: 7
  packet_mode: true
  packet_length: 0

dooya_bidir:
  cc1101_id: radio
  motors:
    - id: living_room
      name: Living Room
      address: 0x12345678

button:
  - platform: dooya_bidir
    name: Pair blind

cover:
  - platform: dooya_bidir
    motor_id: living_room
    name: Living Room Blind
```

The `cc1101` settings above (except the pins) must stay as they are, because they match the motors' radio. If one is wrong or missing, `esphome config` fails and lists the values to use.

[example.yaml](example.yaml) has a complete configuration with every entity.

### `dooya_bidir` options

| Option | Default | Description |
|---|---|---|
| `cc1101_id` | | The CC1101 to use |
| `address` | from the MAC address | The bridge's own address, which the motors store when pairing. Set it if you move the configuration to another board, or the motors have to be paired again |
| `motors` | | List of motors: `id`, `name`, `address` |
| `key` | `DOOYA 20141625` | Network key: text of up to 16 bytes, or 32 hex digits. See [Network key](#network-key) |
| `pair_codes` | `[0x03, 0x05, 0x09]` | Pairing reply codes to accept. They differ per motor model; the log tells you if a motor replies with an unknown code |
| `update_interval` | `5min` | How often motors that haven't reported recently are asked for their position |
| `on_pair` | | Automation run on every pairing reply, with `address`, `pair_code` and `already_configured` |

### Network key

The frames are encrypted with a 16-byte network key. The default is:

```
DOOYA 20141625
```

(14 characters, padded with two zero bytes.) If the component logs only `RX undecodable packet` and never decodes your remote or motors, try changing the **second `1`** of the number to `0` (or any other number).

```yaml
dooya_bidir:
  key: "DOOYA 20140625"
```

## Pairing a motor

1. Add a `Pair blind` button (`button` platform without `motor_id`) and flash.
2. Press P2 on a remote that already controls the motor. The motor jogs to show it's in pairing mode.
3. Press `Pair blind` within a few seconds. The motor jogs again, and the log shows its address: `Paired new motor 0CCB3466`.
4. Add the motor under `motors:` with that address and flash again.

## Entities

All of them take `motor_id`.

| Platform | Key | What it does |
|---|---|---|
| `cover` | | Open, close, stop and position. The motor reports its position after every move, also when you use the remote |
| `button` | `action:` | `favourite_1` to `favourite_4` (go to), `save_favourite_1` to `save_favourite_4` (save the current position), `delete_favourite_1` to `delete_favourite_4`, `step_up`, `step_down`, `dump_registers` (logs the motor's registers, for debugging) |
| `select` | `direction` | Motor direction: Normal or Reversed |
| `switch` | `repeater` | Signal repeater: the motor relays radio frames for motors further away |
| `sensor` | `rssi` | Signal strength of the motor's frames |
| `binary_sensor` | `connected` | Whether the motor answers |
| `binary_sensor` | `rewind` | Rewind at obstacle (change it with the remote: P2, Down, Down) |
| `text_sensor` | `model` | Model name stored in the motor, e.g. `DM45EV/S` |
| `text_sensor` | `sensitivity` | Obstacle sensitivity: High, Medium or Low (change it with the remote: P2, Stop, Down) |

To show each blind as its own device in Home Assistant, list the devices under `esphome: devices:` and set `device_id:` on each entity. For `select`, `sensor`, `text_sensor`, `binary_sensor` and `switch`, put it on the nested entity (`direction:`, `rssi:` and so on). Home Assistant puts the device name in front of the entity names, so keep those short; `name: None` on the cover makes it the device's main entity. [example.yaml](example.yaml) does this for all four blinds.

To move several blinds together, group their covers or buttons in Home Assistant. The motors ignore group commands from a bridge, so the component sends one command per motor; they start within about 0.1 s of each other.

## Protocol notes

[ACTIONS.md](ACTIONS.md) and [REGISTER_MAP.md](REGISTER_MAP.md) document the commands and registers found so far, including the ones the component doesn't use. `tools/explore.py` with [explore.yaml](explore.yaml) is the tool used to find them.

## Thanks

To [blindding](https://codeberg.org/abrasive/blindding), the reverse-engineering work on these motors that this component started from.
