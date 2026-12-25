# 12 V Brushed-DC Motor Driver with Current Sensing

![Rev A PCB layout drawn step by step from the KiCad file](docs/media/demo.gif)

*Rev A 2-layer board layout (12 V DRV8871 driver with INA180 current sense) drawn step by step from the committed `hardware/dc-motor-driver.kicad_pcb`: outline, footprints, routed tracks, vias, ground pours; design files only, not fabricated*

A small driver board for closed-loop DC motor control. A microcontroller sends two PWM signals and reads back the bridge supply current on an ADC pin, which feeds current limiting and a model-based motor-current estimate. Firmware: [motor-controller-firmware](https://github.com/polagoni-m/motor-controller-firmware). It extends the closed-loop DC motor work from my DRDL internship (state feedback and pole placement) to a board-level design.

**Status (Dec 2026):** Schematic, PCB layout (2-layer) and fabrication outputs done, ERC/DRC clean. Not yet fabricated, assembled or bench-tested.

![3D render of the rev A board](hardware/docs/render-iso.png)

![schematic](schematic.png)

## Requirements
| Item | Target |
|---|---|
| Supply | 12 V nominal (DRV8871 range 6.5–45 V) |
| Motor current | 2 A peak, hardware current limit ≈ 2.1 A; continuous rating to be set by the thermal test |
| Control interface | 2 × PWM at 3.3 V logic (forward / reverse / brake / coast) |
| Feedback | Bridge supply current as an analog voltage, 1 V/A, 0–3.3 V ADC range (see "Known limitations") |
| Protection | Input transient clamp, driver's built-in over-current/thermal/UVLO |

## Blocks and design decisions
**A. Power input.** J1 brings in 12 V.
- **D1 (SMBJ15A TVS):** clamps input transients. Its 15 V stand-off is above the 12 V rail, and its maximum clamp voltage (24.4 V) stays below both the INA180 common-mode limit (26 V) and the DRV8871 absolute maximum.
- **C1 + C2:** C1 (47 µF, 25 V, about 2× derating) supplies the motor's current surges; C2 (0.1 µF ceramic) handles high-frequency noise. Both sit close to the DRV8871 VM pin.
- **D2 / R4:** power LED. R4 = (12 − 2 V) / 2.2 kΩ ≈ 4.5 mA, 45 mW, so a 0805 part is fine.

**B. Current sensing.** High-side shunt in the 12 V supply line, ahead of the H-bridge, so the ground path is never lifted. Because it sits before the bridge, it measures **supply current**, not motor (armature) current: with PWM it carries roughly duty × motor current, and it reads zero during slow-decay recirculation and regeneration (see "Known limitations").
- **R1:** 50 mΩ shunt. At 2.1 A it drops 105 mV and dissipates 0.22 W, so a 1 W 2512 part has about 4.5× margin.
- **U2 (INA180A1, gain 20 V/V):** gives 50 mΩ × 20 = **1.0 V/A**. The 2.1 A limit then reads 2.1 V, leaving headroom below the 3.3 V ADC. A 12-bit ADC resolves 3.3 V / 4096 ≈ 0.8 mV, which is about 0.8 mA per count.
- **R3 + C4 low-pass:** fc = 1 / (2π · 1 kΩ · 100 nF) ≈ 1.6 kHz. That is about 12× below a 20 kHz PWM frequency, so PWM ripple is cut by about 22 dB (first order). Current-loop bandwidth up to a few hundred Hz is still available.
- **C3 (0.1 µF):** decouples U2's 3.3 V supply.

**C. H-bridge.**
- **U1 (DRV8871):** integrated H-bridge with internal current regulation. I_TRIP = 64 kV / R_ILIM, so R2 = 30.1 kΩ (1%) gives I_TRIP ≈ 2.13 A, a hardware backstop independent of the firmware loop.
- **Drive modes:** IN1 and IN2 take PWM directly. IN1 = PWM with IN2 = 0 drives forward; IN1 = 0 with IN2 = PWM drives reverse; both high brakes; both low coasts.
- **Thermal estimate:** the high-side plus low-side on-resistance is roughly 0.57 Ω, so P ≈ I²R ≈ 2.3 W at 2 A. The thermal pad needs a via array into a ground pour on both layers.

**D. MCU header J3:** +3V3, IN1, IN2, ISENSE, GND. (Rev B adds VSENSE.)

## Known limitations (rev A) and rev B plan
- **Senses supply current, not motor current.** The shunt is upstream of the DRV8871, and the INA180 measures one direction only. Average reading ≈ duty × motor current while driving; 0 A during slow-decay recirculation or when the motor regenerates. The firmware ([motor-controller-firmware](https://github.com/polagoni-m/motor-controller-firmware)) handles this with a model-based armature-current observer that the bus reading corrects, but direct sensing is better.
- **No supply-voltage sense.** Rev A has no VM divider to the ADC, so the firmware's under/over-voltage protection needs one added.
- **Rev B:**
  - Move sensing in-line with the motor (OUT1) using a bidirectional, PWM-rejecting amplifier (for example INA240A1, with a mid-supply reference) so the ADC sees signed armature current directly.
  - Add a VM divider (for example 100 kΩ / 10 kΩ, giving 1.09 V at 12 V) with an RC filter to a second ADC pin.

## Bill of materials
| Ref | Part | Value / rating | Package |
|---|---|---|---|
| U1 | TI DRV8871DDAR | brushed-DC H-bridge, 3.6 A peak | HSOP-8 (PowerPAD) |
| U2 | TI INA180A1IDBVR | current-sense amp, 20 V/V | SOT-23-5 |
| R1 | current-sense resistor | 50 mΩ, 1%, 1 W | 2512 |
| R2 | resistor | 30.1 kΩ, 1% | 0603 |
| R3 | resistor | 1 kΩ | 0603 |
| R4 | resistor | 2.2 kΩ | 0805 |
| C1 | aluminum electrolytic | 47 µF, 25 V | 6.3 mm SMD |
| C2, C3 | X7R ceramic | 0.1 µF, 50 V | 0603 |
| C4 | X7R ceramic | 100 nF | 0603 |
| D1 | TVS diode SMBJ15A | 15 V stand-off | SMB |
| D2 | LED | green | 0805 |
| J1, J2 | screw terminal | 2-pin, 5.08 mm | THT |
| J3 | pin header | 1×5, 2.54 mm | THT |

## Layout (KiCad 10, rev A)
The KiCad project is in [`hardware/`](hardware/): schematic (`dc-motor-driver.kicad_sch`), board (`dc-motor-driver.kicad_pcb`), ERC/DRC reports, plots and renders in [`hardware/docs/`](hardware/docs/), and JLCPCB files in [`hardware/fab/`](hardware/fab/). ERC: 0 errors, 0 warnings. DRC (with schematic parity): 0 violations, 0 unconnected items.

| Top | Bottom |
|---|---|
| ![top](hardware/docs/render-top.png) | ![bottom](hardware/docs/render-bottom.png) |

- **Stackup and rules:** 40 × 30 mm, 2 layers, 1.6 mm FR-4, 1 oz (35 µm) copper. JLCPCB standard rules: 0.127 mm minimum trace and space, 0.3 mm minimum drill, 0.3 mm copper-to-edge. Net classes: Default 0.25 mm / 0.15 mm clearance; Power (VIN, VM, OUT1, OUT2, GND) 1.5 mm / 0.2 mm. A custom rule keeps OUT1/OUT2 at 1.0 mm or wider everywhere.
- **Trace width for 2 A:** power traces are 1.5 mm. By IPC-2221 (outer layer, 1 oz) 1.5 mm carries about 3.2 A for a 10 °C rise, and its resistance is about 0.33 mΩ/mm, so the ~15 mm of trace between J1, R1 and U1 drops roughly 10 mV at 2 A. The VM, OUT1 and OUT2 traces neck to 1.0 mm (about 2.4 A for 10 °C) only for the last 2–4 mm into the DRV8871 pins, because those pads are 0.5 mm wide on a 1.27 mm pitch.
- **High-current loop:** J1 → D1 (TVS at the connector) → R1 → U1 VM → OUT1/OUT2 → J2 is one short run along the bottom half of the board. C2 sits 1.7 mm from VM (pin 5) with its ground end tied straight into the PowerPAD; C1 is about 10 mm of 1.5 mm trace away. Return current goes PGND/PowerPAD → thermal vias → bottom GND pour → J1-2, with a 1.5 mm top-side ground trace J1-2 → D1 → C1− in parallel.
- **Thermal vias:** the PowerPAD connects solidly (no thermal relief) to the top GND pour and through 8 vias (6 × 0.33 mm in the footprint plus 2 × 0.3 mm at the pad ends) to an almost solid GND pour on the bottom layer. The only bottom-layer track is ISENSE, routed away from the pad.
- **Thermal margin:** at 2 A the bridge dissipates about 2.3 W (more when hot, since R_DS(on) rises). TI quotes about 40 °C/W junction-to-ambient on a 4-layer JEDEC board; a 40 × 30 mm 2-layer board will be worse, so continuous current is the tightest point of rev A: with TI's figure, 2 A already gives about 118 °C at the junction in 25 °C air, before R_DS(on) rises with temperature. The DRV8871's thermal shutdown protects it, but bench tests should log case temperature, and a heatsink, airflow or a larger copper area may be needed for long runs at 2 A.
- **Kelvin shunt:** U2's IN+ and IN− are separate 0.25 mm traces taken from the inner edges of R1's pads and routed side by side to U2, on the side away from OUT1/OUT2. The 1.5 mm power traces enter and leave R1's pads from the outer side, so the amplifier sees the shunt voltage and not the drop in the power copper.
- **Analog side:** U2, R3/C4 and C3 sit on the J3 side, left of the H-bridge. IN1/IN2 run straight from J3 down to U1; ISENSE crosses under them on the bottom layer to J3 pin 4.
- **Regenerating:** the board and schematic are generated by scripts in [`hardware/scripts/`](hardware/scripts/) from one netlist (`design.py`). With KiCad 10 installed, run `"<KiCad>/bin/python.exe" hardware/scripts/build.py` to regenerate the project, refill the pours, run ERC/DRC and export every output (Gerbers + drill zip, BOM, CPL, PDFs, renders). `build.py --check` runs only ERC and DRC. CI ([`.github/workflows/kicad.yml`](.github/workflows/kicad.yml)) runs ERC, DRC and a Gerber export in the `kicad/kicad:10.0.8` image and fails on any error.
- **Fab files:** `hardware/fab/dc-motor-driver-gerbers.zip` (Gerbers + Excellon), `bom-jlcpcb.csv` and `cpl-jlcpcb.csv` (SMD parts only; the three connectors are through-hole). LCSC numbers are filled only where the part is certain (C14663, C21190, C17520, C2297); the rest are blank and need choosing. Check part rotations in JLCPCB's placement preview before ordering.
- **Additions that do not change the circuit:** three M2 mounting holes, silkscreen labels for the connectors, and PWR_FLAGs on VM, GND and +3V3 (these rails come from J1 through R1 or from the MCU board, which ERC cannot see as sources).

## Checklist before fabrication
- [x] Confirm pinouts against the datasheets (DRV8871 DDA, SLVSCY9B: 1 GND, 2 IN2, 3 IN1, 4 ILIM, 5 VM, 6 OUT1, 7 PGND, 8 OUT2, PAD; INA180 SOT-23-5 pinout A, SBOS741H: 1 OUT, 2 GND, 3 IN+, 4 IN−, 5 VS).
- [x] Confirm the I_TRIP formula and on-resistance in the DRV8871 datasheet (V_ILIM = 64 kV typ, 59–69 kV, so I_TRIP ≈ 1.96–2.29 A with 30.1 kΩ; R_DS(on) HS + LS = 307 + 258 mΩ typ at 25 °C; R_θJA 41.1 °C/W).
- [x] Run ERC and DRC in KiCad (reports in `hardware/docs/`).
- [ ] Measure the DRV8871 case temperature at 1, 1.5 and 2 A (see the thermal margin note in Layout).

## Bench-test plan
1. Power up with no motor: check VM, the 3.3 V rail, and that the LED is lit.
2. Use a resistive load: sweep PWM duty and compare ISENSE with a DMM in series with the 12 V supply. Expected 1.0 V/A ± 2% of supply current.
3. Use a motor: step the duty, log ISENSE against an inline motor-current probe, characterize the supply-vs-motor current relation, and confirm the I_TRIP chopping at about 2.1 A.

Schematic sources: the KiCad schematic in `hardware/` (generated by `hardware/scripts/gen_schematic.py`), and the overview drawing `schematic.py` (Python + schemdraw; run `python schematic.py` to regenerate `schematic.svg` and `schematic.png`).

## Docs

- [Design notes](docs/DESIGN_NOTES.md): board structure, sizing formulas, design choices and where each number comes from.
