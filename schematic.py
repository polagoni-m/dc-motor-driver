"""Schematic for a 12 V brushed-DC motor driver with high-side current sensing.

Render:  python schematic.py   ->  schematic.svg / schematic.png
Nets are joined by name labels (VIN, VM, OUT1, ISENSE, ...), as on a KiCad sheet.
"""
import schemdraw
import schemdraw.elements as elm

schemdraw.config(fontsize=11)


def net(d, at, direction, text, length=0.8):
    line = elm.Line().at(at)
    line = getattr(line, direction)(length)
    d += line
    loc = {"left": "left", "right": "right", "up": "top", "down": "bottom"}[direction]
    d += elm.Label().at(line.end).label(text, loc=loc, ofst=0.15)


with schemdraw.Drawing(file=None, show=False) as d:
    d.config(unit=2.0)

    # ================= A. Power input, shunt, protection, bulk/bypass =================
    d += elm.Label().at((0, 10.2)).label("A. POWER INPUT 12 V", loc="right")
    d += elm.Dot(open=True).at((0, 9)).label("J1-1  +12 V", "left")
    d += elm.Line().right(1.5)
    d += (n_vin := elm.Dot().label("VIN", "top"))
    d += elm.Resistor().right(3).label("R1  50 mΩ 1% 1 W (2512)\ncurrent shunt", "top")
    d += (n_vm := elm.Dot().label("VM", "top"))
    d += elm.Line().right(1.5)
    d += (n_c1 := elm.Dot())
    d += elm.Line().right(2.0)
    d += (n_c2 := elm.Dot())
    d += elm.Line().right(2.0)
    d += (n_led := elm.Dot())

    d += elm.Diode().at(n_vin.center).down(2.2).reverse().label("D1\nSMBJ15A\nTVS", "top")
    d += elm.Ground()
    d += elm.Capacitor(polar=True).at(n_c1.center).down(2.2).label("C1\n47 µF\n25 V", "top")
    d += elm.Ground()
    d += elm.Capacitor().at(n_c2.center).down(2.2).label("C2\n0.1 µF", "top")
    d += elm.Ground()
    d += elm.Resistor().at(n_led.center).down(1.6).label("R4\n2.2 kΩ", "bottom")
    d += elm.LED().down(1.6).label("D2\nPWR", "bottom")
    d += elm.Ground()

    d += elm.Dot(open=True).at((0, 6.6)).label("J1-2  GND", "left")
    d += elm.Line().right(0.8)
    d += elm.Ground()

    # ================= B. Current-sense amplifier =================
    d += elm.Label().at((0, 3.0)).label("B. CURRENT SENSE  (1 V/A)", loc="right")
    u2 = elm.Ic(pins=[elm.IcPin(name="IN+", side="L", pin="3", anchorname="INP"),
                      elm.IcPin(name="IN−", side="L", pin="4", anchorname="INN"),
                      elm.IcPin(name="VS", side="T", pin="5"),
                      elm.IcPin(name="GND", side="B", pin="2"),
                      elm.IcPin(name="OUT", side="R", pin="1")],
                w=2.6, pinspacing=1.2, edgepadH=0.5, lblsize=10)
    d += u2.at((3.0, -2.0)).anchor("center").label("U2  INA180A1\nSOT-23-5, gain 20 V/V", "bottom", ofst=1.6)
    net(d, u2.INP, "left", "VIN  (R1 high side)")
    net(d, u2.INN, "left", "VM  (R1 low side)")
    net(d, u2.VS, "up", "+3V3")
    d += elm.Line().at(u2.GND).down(0.4)
    d += elm.Ground()
    d += elm.Line().at(u2.OUT).right(0.8)
    d += elm.Resistor().right(2.2).label("R3 1 kΩ", "top")
    d += (n_is := elm.Dot())
    d += elm.Capacitor().at(n_is.center).down(1.8).label("C4\n100 nF", "right")
    d += elm.Ground()
    net(d, n_is.center, "right", "ISENSE → J3-4", length=1.2)
    d += elm.Label().at((0.0, -6.6)).label("C3 0.1 µF:  +3V3 → GND, placed at U2 pin 5", loc="right")

    # ================= C. H-bridge =================
    d += elm.Label().at((15.5, 3.0)).label("C. H-BRIDGE  (6.5–45 V, I_TRIP ≈ 2.1 A)", loc="right")
    u1 = elm.Ic(pins=[elm.IcPin(name="IN1", side="L", pin="3"),
                      elm.IcPin(name="IN2", side="L", pin="2"),
                      elm.IcPin(name="ILIM", side="L", pin="4"),
                      elm.IcPin(name="VM", side="T", pin="5"),
                      elm.IcPin(name="GND", side="B", pin="1", slot="1/2"),
                      elm.IcPin(name="PGND", side="B", pin="7+PAD", slot="2/2"),
                      elm.IcPin(name="OUT1", side="R", pin="6"),
                      elm.IcPin(name="OUT2", side="R", pin="8")],
                w=3.4, pinspacing=1.3, edgepadH=0.5, lblsize=10)
    d += u1.at((20.5, -2.0)).anchor("center").label("U1  DRV8871 (HSOP-8 + thermal pad)", "bottom", ofst=1.7)
    net(d, u1.IN1, "left", "IN1 (PWM) ← J3-2", length=2.6)
    net(d, u1.IN2, "left", "IN2 (PWM) ← J3-3", length=2.6)
    d += elm.Resistor().at(u1.ILIM).left(2.4).label("R2 30.1 kΩ 1%", "top")
    d += elm.Ground().theta(0)
    net(d, u1.VM, "up", "VM")
    d += elm.Line().at(u1.GND).down(0.4)
    d += elm.Ground()
    d += elm.Line().at(u1.PGND).down(0.4)
    d += elm.Ground()
    d += elm.Line().at(u1.OUT1).right(1.2)
    d += elm.Dot(open=True).label("J2-1  MOTOR +", "right")
    d += elm.Line().at(u1.OUT2).right(1.2)
    d += elm.Dot(open=True).label("J2-2  MOTOR −", "right")

    # ================= D. MCU header =================
    d += elm.Label().at((17.5, 10.2)).label("D. MCU HEADER J3 (3.3 V logic)", loc="right")
    for i, n in enumerate(["J3-1  +3V3", "J3-2  IN1 (PWM)", "J3-3  IN2 (PWM)", "J3-4  ISENSE → ADC", "J3-5  GND"]):
        d += elm.Dot(open=True).at((17.8, 9.2 - 0.75 * i))
        d += elm.Line().right(0.6)
        d += elm.Label().label(n, loc="right", ofst=0.15)

    d.save("schematic.svg")
    d.save("schematic.png", dpi=150)
print("wrote schematic.svg / schematic.png")



