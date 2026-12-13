# 12 V Brushed-DC Motor Driver with Current Sensing

A small driver board for closed-loop DC motor control. A microcontroller sends two PWM signals and reads back the bridge supply current on an ADC pin, which feeds current limiting and a model-based motor-current estimate. Firmware: [motor-controller-firmware](https://github.com/polagoni-m/motor-controller-firmware). It extends the closed-loop DC motor work from my DRDL internship (state feedback and pole placement) to a board-level design.

**Status (Dec 2026):** schematic and component selection done. Next steps: PCB layout in KiCad (2-layer), then fabrication and bench test.

![schematic](schematic.png)

## Requirements
| Item | Target |
|---|---|
| Supply | 12 V nominal (DRV8871 range 6.5–45 V) |
| Motor current | 2 A continuous, hardware current limit ≈ 2.1 A |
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

## Layout plan (next step, KiCad, 2-layer)
- Keep the loop from C1/C2 to VM/PGND as short as possible, with the caps right at pin 5.
- Use Kelvin (4-wire) connections from R1's pads to U2's IN+ and IN−, routed as a pair, away from the OUT1/OUT2 switching nodes.
- Put a thermal-pad via array (about 3×3, 0.3 mm vias) into a solid ground pour on the bottom layer.
- Use wide motor traces: at least 1.5 mm for 2 A on 1 oz copper.
- Keep the analog ISENSE trace and the R3/C4 filter on the J3 side, away from the H-bridge outputs.

## Checklist before fabrication
- [ ] Confirm pinouts against the datasheets (DRV8871 HSOP-8; INA180 SOT-23-5 "A" pinout).
- [ ] Confirm the I_TRIP formula and on-resistance in the DRV8871 datasheet.
- [ ] Run ERC and DRC in KiCad.

## Bench-test plan
1. Power up with no motor: check VM, the 3.3 V rail, and that the LED is lit.
2. Use a resistive load: sweep PWM duty and compare ISENSE with a DMM in series with the 12 V supply. Expected 1.0 V/A ± 2% of supply current.
3. Use a motor: step the duty, log ISENSE against an inline motor-current probe, characterize the supply-vs-motor current relation, and confirm the I_TRIP chopping at about 2.1 A.

Schematic source: `schematic.py` (Python + schemdraw). Run `python schematic.py` to regenerate `schematic.svg` and `schematic.png`.
