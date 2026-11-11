# TODO

## Group control with a remote-style ID (optional, not planned)

The motors ignore group frames from the bridge (see ACTIONS.md, "Group frames"). They act on them only from controllers in their remote slots (2–11). For now, "all blinds" uses Home Assistant groups of the per-blind entities (bridge mode, one command per motor).

If one-frame group control is ever wanted, the ESP could pair a second, remote-style ID next to the bridge, as RFXCOM does for these motors ("DD27xx", [RFXtrx user guide v5.94, §11.2](http://www.rfxcom.com/WebRoot/StoreNL2/Shops/78165469/MediaGallery/Downloads/RFXtrx_User_Guide.pdf)):

- pairing: P2 twice on an existing remote, then a pair command from the new ID
- unit 1–16 = channel = `groups` bit; "group command" = all units (`FFFF`)
- commands: up, down, stop, pair, percent, angle, percent+angle (transmit only, no feedback)

Untested first step (living room): P2 twice on a remote, then

```
explore.py --no-dump --yes --oneway --src D51CDA79 --dst D51CDA79 --groups 0x0001 --repeat 3 --payload "02 02 0A 00"
```

and check the controller table (0x94–0xDF) for `D51CDA79 0001`. If that doesn't pair, capture a real remote pairing and copy its frame. Then test from the new ID: Down with `groups FFFF`, position `02 04 40 <pct> 00`, favourite 1.
