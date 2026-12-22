# Design notes

These notes summarise how the rev A board is put together, the sizing formulas behind the component values,
the main design choices and where each stated number comes from. The block-by-block discussion, the BOM and
the pre-fabrication checklist are in the [README](../README.md).

## What it does

A 40 × 30 mm, 2-layer board that drives a 12 V brushed-DC motor at up to 2 A from two 3.3 V PWM inputs, using a
TI DRV8871 integrated H-bridge, and returns the bridge supply current to a microcontroller ADC as 1.0 V/A through a
50 mΩ high-side shunt and an INA180A1 amplifier. It is meant to pair with
[motor-controller-firmware](https://github.com/polagoni-m/motor-controller-firmware). The deliverable is a design
package: KiCad 10 schematic and layout, ERC/DRC reports, renders, Gerbers, BOM and pick-and-place files, all
regenerated from Python scripts. The board has **not been fabricated, assembled or measured**; every number below is
a datasheet value or a design calculation, not a measurement.

## How it works

```mermaid
flowchart LR
    subgraph Board["rev A circuit"]
        J1[J1 12 V in] --> D1[D1 SMBJ15A TVS]
        D1 --> R1[R1 50 mΩ shunt]
        R1 --> C12[C1 47 µF + C2 0.1 µF]
        C12 --> U1[U1 DRV8871<br/>H-bridge, ILIM via R2 30.1 kΩ]
        U1 --> J2[J2 motor]
        R1 -- Kelvin taps --> U2[U2 INA180A1<br/>20 V/V]
        U2 --> RC[R3 1 kΩ + C4 100 nF<br/>low-pass]
        RC --> J3[J3 MCU header<br/>+3V3 IN1 IN2 ISENSE GND]
        J3 -- IN1/IN2 PWM --> U1
    end
    subgraph Flow["generation flow"]
        DES[design.py<br/>parts + netlist] --> SCH[gen_schematic.py]
        DES --> PCB[gen_pcb.py]
        PRJ[gen_project.py<br/>rules, net classes] --> PCB
        SCH --> B[build.py]
        PCB --> B
        B --> OUT[ERC/DRC reports, PDFs,<br/>renders, Gerbers, BOM, CPL]
    end
```

Stages of the generation flow:

1. **One netlist.** [`hardware/scripts/design.py`](../hardware/scripts/design.py) holds every part (symbol,
   value, footprint, LCSC number where known, MPN) in `PARTS` and every pin-to-net assignment in `PINS`. Both the
   schematic and the board generators import it, so the two cannot drift apart.
2. **Project and rules.** [`hardware/scripts/gen_project.py`](../hardware/scripts/gen_project.py) writes the
   project file with JLCPCB-style minimums (0.127 mm track/space, 0.3 mm copper-to-edge) and two net classes:
   Default (0.25 mm track, 0.15 mm clearance) and Power (1.5 mm track, 0.2 mm clearance).
   [`hardware/dc-motor-driver.kicad_dru`](../hardware/dc-motor-driver.kicad_dru) adds a custom rule that keeps
   OUT1/OUT2 at 1.0 mm or wider and a 0.3 mm minimum drill.
3. **Schematic.** [`hardware/scripts/gen_schematic.py`](../hardware/scripts/gen_schematic.py) places the KiCad
   library symbols (plus a project symbol for the SMBJ15A), wires them with net labels and adds PWR_FLAGs; it
   uses the small S-expression helper in [`hardware/scripts/sexpr.py`](../hardware/scripts/sexpr.py).
4. **Board.** [`hardware/scripts/gen_pcb.py`](../hardware/scripts/gen_pcb.py) runs under KiCad's bundled Python
   (`pcbnew`) and places and routes every footprint and track explicitly from tables (`PLACE`, `ROUTES` and
   `VIAS`), including the Kelvin taps, the PowerPAD vias and the GND pours.
5. **Build and checks.** [`hardware/scripts/build.py`](../hardware/scripts/build.py) runs the generators, refills
   the zones, runs ERC and DRC with schematic parity (`check`), and exports the Gerber/drill zip (`gerbers`), BOM
   (`bom`), CPL (`cpl`) and the PDFs and renders (`docs`). `build.py --check` runs only ERC and DRC.
6. **CI.** [`.github/workflows/kicad.yml`](../.github/workflows/kicad.yml) repeats ERC, DRC and the Gerber export
   in the `kicad/kicad:10.0.8` container and fails on any error.

The overview drawing [`schematic.png`](../schematic.png) is separate and comes from
[`schematic.py`](../schematic.py) (schemdraw).

## Key equations

There is no circuit simulation in the repository. The formulas below are the sizing calculations from the README;
their results are fixed as component values in `PARTS` in [`design.py`](../hardware/scripts/design.py) and as track
widths in [`gen_project.py`](../hardware/scripts/gen_project.py) / [`gen_pcb.py`](../hardware/scripts/gen_pcb.py).
No script evaluates them.

**Current-sense transfer** (R1, U2 in `PARTS`):

$$V_{ISENSE} = G \, R_{sh} \, I_{supply} = 20 \times 0.05\ \Omega \times I_{supply} = 1.0\ \text{V/A} \cdot I_{supply}$$

$G$ is the INA180A1 gain (20 V/V), $R_{sh}$ the 50 mΩ shunt and $I_{supply}$ the current into the bridge (not the
motor current, see Limits). At the 2.1 A limit the output is 2.1 V, below the 3.3 V ADC range; one 12-bit count
($3.3/4096 \approx 0.8$ mV) is about 0.8 mA.

**Shunt dissipation** (R1, 1 W 2512): $P = I^2 R_{sh}$, which is 0.22 W at 2.1 A, about 4.5× below the rating.

**Output filter** (R3, C4):

$$f_c = \frac{1}{2\pi R_3 C_4} = \frac{1}{2\pi \cdot 1\ \text{k}\Omega \cdot 100\ \text{nF}} \approx 1.6\ \text{kHz}$$

about 12× below a 20 kHz PWM frequency, so a first-order roll-off attenuates the PWM ripple by about 22 dB.

**Bridge current limit** (R2 on the DRV8871 ILIM pin):

$$I_{TRIP} = \frac{V_{ILIM}}{R_{ILIM}} = \frac{64\ \text{kV}}{30.1\ \text{k}\Omega} \approx 2.13\ \text{A}$$

With the datasheet spread of $V_{ILIM}$ (59-69 kV) the trip is about 1.96-2.29 A.

**Bridge conduction loss**: $P \approx I^2 (R_{DS,HS} + R_{DS,LS})$ with roughly 0.57 Ω total, about 2.3 W at
2 A, which sets the thermal-via and copper-pour decisions.

**LED current** (R4): $I = (12 - 2\ \text{V}) / 2.2\ \text{k}\Omega \approx 4.5$ mA, 45 mW in the resistor.

## Design choices

- **High-side shunt in the supply line rather than a low-side shunt**, because a low-side shunt would lift the
  bridge ground; the cost is that it reads supply current, not armature current (see Limits).
- **INA180A1 (20 V/V) with a 50 mΩ shunt rather than a larger shunt and lower gain**, because 1.0 V/A puts the
  2.1 A limit at 2.1 V with headroom under 3.3 V while keeping shunt loss at 0.22 W.
- **DRV8871 with its own ILIM current regulation rather than discrete MOSFETs and a gate driver**, because it gives
  an on-chip current limit (≈ 2.13 A) independent of the firmware loop, plus built-in over-current, thermal and
  UVLO protection, in one HSOP-8 PowerPAD part.
- **SMBJ15A TVS at the connector**, because the 15 V stand-off sits above the 12 V rail while the 24.4 V maximum
  clamp stays below the INA180 common-mode limit (26 V) and the DRV8871 absolute maximum.
- **Board generated from scripts rather than drawn by hand**, so that schematic and layout share one netlist
  (`design.py`), every track is an explicit, reviewable decision, and CI can regenerate and check the outputs.
- **1.5 mm power tracks necked to 1.0 mm only at the DRV8871 pins**, because the pads are 0.5 mm on a 1.27 mm
  pitch; by IPC-2221 1.5 mm carries about 3.2 A and 1.0 mm about 2.4 A for a 10 °C rise.
- **Kelvin taps from the inner pad edges of R1**, so the amplifier sees the shunt voltage and not the drop in the
  power copper.
- **Solid PowerPAD connection with 8 vias into a near-solid bottom GND pour**, because 2 A continuous on a small
  2-layer board is the tightest thermal point of the design.
- **LCSC numbers filled only where the part is certain** (C14663, C21190, C17520, C2297), leaving the rest blank
  rather than guessing.

## Limits and assumptions

- **Not built.** No board has been fabricated or measured. ERC/DRC cleanliness says the layout matches the
  schematic and the fab rules, not that the circuit performs as calculated. The README lists a three-step test plan
  that has not been carried out.
- **Supply current, not motor current.** The shunt is upstream of the bridge and the INA180 is unidirectional:
  the average reading is roughly duty × motor current while driving and 0 A during slow-decay recirculation or
  regeneration. The firmware works around this with a model-based armature-current observer.
- **No supply-voltage sense** on rev A, so firmware under/over-voltage protection needs a divider added.
- **Thermal margin is an estimate.** TI quotes about 40 °C/W junction-to-ambient for a 4-layer JEDEC board; this
  2-layer 40 × 30 mm board will be worse. Case temperature at 1, 1.5 and 2 A is still an open checklist item.
- **Datasheet typicals.** $R_{DS(on)}$ (307 + 258 mΩ typical at 25 °C) rises with temperature, so the 2.3 W loss
  figure is a lower bound when hot.
- **Rev B plan** (not implemented): in-line bidirectional sensing on OUT1 (for example INA240A1) and a VM divider
  (100 kΩ / 10 kΩ, 1.09 V at 12 V).

## Where the numbers come from

| Number | Producing script / source | File |
|---|---|---|
| ERC: 0 errors, 0 warnings | `build.py` `check` | [`hardware/docs/erc.rpt`](../hardware/docs/erc.rpt) |
| DRC: 0 violations, 0 unconnected pads (with schematic parity) | `build.py` `check` | [`hardware/docs/drc.rpt`](../hardware/docs/drc.rpt) |
| Part values, footprints, LCSC numbers | `design.py` `PARTS` | [`hardware/fab/bom-jlcpcb.csv`](../hardware/fab/bom-jlcpcb.csv) |
| SMD placement for assembly | `build.py` `cpl` | [`hardware/fab/cpl-jlcpcb.csv`](../hardware/fab/cpl-jlcpcb.csv) |
| Gerbers and Excellon drill | `build.py` `gerbers` | [`hardware/fab/dc-motor-driver-gerbers.zip`](../hardware/fab/dc-motor-driver-gerbers.zip) |
| Net classes (1.5 mm Power, 0.25 mm Default), 0.127 mm minimum track | `gen_project.py` | [`hardware/dc-motor-driver.kicad_pro`](../hardware/dc-motor-driver.kicad_pro) |
| OUT1/OUT2 ≥ 1.0 mm, 0.3 mm minimum drill | hand-written rule file | [`hardware/dc-motor-driver.kicad_dru`](../hardware/dc-motor-driver.kicad_dru) |
| 40 × 30 mm outline, placement, 8 PowerPAD vias | `gen_pcb.py` | [`hardware/dc-motor-driver.kicad_pcb`](../hardware/dc-motor-driver.kicad_pcb) |
| 1.0 V/A, 1.6 kHz, 2.13 A, 0.22 W, 2.3 W, 4.5 mA | design calculations from datasheet values | [`README.md`](../README.md) |
| Plots and renders | `build.py` `docs` | [`hardware/docs/`](../hardware/docs/) |
