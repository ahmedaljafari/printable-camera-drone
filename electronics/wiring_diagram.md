# Wiring

**Status: a plan. Nothing here has been built or measured.** Follow the manuals of the boards you buy. Pin names and wire orders differ between makers.

```mermaid
flowchart LR
  BAT["6S LiPo 1100 mAh<br/>18 to 25.2 V"] -->|XT60, 12 AWG| PDB
  subgraph PDB["Power path (optional board)"]
    SH["0.2 mOhm shunt<br/>current sense"] --> BUS["Power bus<br/>low ESR capacitor + TVS"]
    BUS --> LC["Small LC filter<br/>camera branch only"]
  end
  BUS -->|short 12 AWG| ESC["4-in-1 ESC<br/>55 A per motor"]
  ESC -->|3 phases each| M["4 motors 2207"]
  ESC <-->|DShot x4, telemetry, GND| FC["F7 flight controller"]
  BUS -->|battery voltage| FC
  SH -.->|current signal| FC
  IMU["Gyro on the flight controller<br/>soft mount, proposed"] --- FC
  FC -->|5 V| RX["2.4 GHz receiver"]
  RX -->|serial, CRSF or SBUS| FC
  LC -->|filtered battery voltage| REG["Camera supply<br/>if the camera needs it"] --> CAM["Camera"]
  CAM -.->|video or control| FC
```

## Why the filter is only on the camera branch

An LC filter in the main path would have to carry over 100 A. The coil would be large and hot, and it would slow the supply to the motors. The main path uses a low ESR capacitor and a TVS diode instead. Only the small camera branch, under 1 A, gets a coil.

## Differences from the CAD model

| Item | In CAD | In this plan |
|---|---|---|
| Power board (PDB) | not modelled, and **no room in the stack** | optional, at the back. About 12 g, not counted in the 655 or 690 g |
| Gyro soft mount | hard 8 mm nylon spacers | rubber grommets of the same height. A proposed change, not checked for fit |
| Wires, plug, capacitor | not modelled | 35 g assumed in the mass budget |

**The simplest build has no extra board.** Many 4-in-1 speed controllers already have a current sensor and battery pads. In that case solder the battery lead and the capacitor straight to the ESC, and do not add a second current sensor.

## Wires

| Connection | Wire | Current | Note |
|---|---|---|---|
| Battery to bus and ESC | 12 AWG silicone, as short as possible | 34 A at the 50 % limit, up to 139 A without it | bursts only |
| ESC to motor | motor's own leads, or 18 to 20 AWG | up to 35 A in bursts | tie along the arm, away from blades |
| Bus to filter and camera | 24 to 26 AWG | under 1 A | fuse 2 A |
| Receiver, signals | 28 to 30 AWG | small | twist signal with ground |

Motor directions, from above: front left and rear right clockwise, front right and rear left counter-clockwise.

## First power-up, propellers off

1. Check with a multimeter that battery plus and minus are not connected.
2. Check polarity at the XT60, the bus and every regulator.
3. Connect through a current-limited smoke stopper.
4. Measure the 5 V supply before connecting the receiver and camera.
5. Test motor direction, one motor at a time.
