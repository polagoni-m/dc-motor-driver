"""Single source of truth for the rev A design: parts, footprints and nets.

Both gen_schematic.py and gen_pcb.py import this file, so the schematic and the
board always carry the same netlist. Values follow the README (rev A).
"""

PROJECT = "dc-motor-driver"
LOCAL_LIB = "dc-motor-driver"  # project symbol library (holds SMBJ15A)

# ref: (lib_id, value, footprint, LCSC, MPN, description)
# LCSC numbers are filled only where the part number is known with confidence;
# everything else is left blank and must be chosen before ordering.
PARTS = {
    "J1": ("Connector:Screw_Terminal_01x02", "12V_IN",
           "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
           "", "Phoenix MKDS 1,5/2-5,08", "Power input, 2-pin screw terminal, 5.08 mm"),
    "D1": (LOCAL_LIB + ":SMBJ15A", "SMBJ15A", "Diode_SMD:D_SMB",
           "", "SMBJ15A", "TVS diode, unidirectional, 15 V stand-off, 600 W, SMB"),
    "R1": ("Device:R", "50m 1% 1W", "Resistor_SMD:R_2512_6332Metric",
           "", "", "Current-sense shunt, 50 mOhm, 1 %, 1 W, 2512"),
    "C1": ("Device:C_Polarized", "47u 25V", "Capacitor_SMD:CP_Elec_6.3x5.4",
           "", "", "Aluminium electrolytic, 47 uF, 25 V, 6.3 mm SMD"),
    "C2": ("Device:C", "100n 50V", "Capacitor_SMD:C_0603_1608Metric",
           "C14663", "CL10B104KB8NNNC", "Ceramic, 100 nF (0.1 uF), 50 V, X7R, 0603"),
    "R4": ("Device:R", "2.2k", "Resistor_SMD:R_0805_2012Metric",
           "C17520", "0805W8F2201T5E", "Resistor, 2.2 kOhm, 1 %, 0805"),
    "D2": ("Device:LED", "green", "LED_SMD:LED_0805_2012Metric",
           "C2297", "KT-0805G", "LED, green, 0805"),
    "U2": ("Amplifier_Current:INA180A1", "INA180A1", "Package_TO_SOT_SMD:SOT-23-5",
           "", "INA180A1IDBVR", "Current-sense amplifier, gain 20 V/V, SOT-23-5"),
    "R3": ("Device:R", "1k", "Resistor_SMD:R_0603_1608Metric",
           "C21190", "0603WAF1001T5E", "Resistor, 1 kOhm, 1 %, 0603"),
    "C4": ("Device:C", "100n 50V", "Capacitor_SMD:C_0603_1608Metric",
           "C14663", "CL10B104KB8NNNC", "Ceramic, 100 nF (0.1 uF), 50 V, X7R, 0603"),
    "C3": ("Device:C", "100n 50V", "Capacitor_SMD:C_0603_1608Metric",
           "C14663", "CL10B104KB8NNNC", "Ceramic, 100 nF (0.1 uF), 50 V, X7R, 0603"),
    "U1": ("Driver_Motor:DRV8871DDA", "DRV8871DDA",
           "Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias",
           "", "DRV8871DDAR", "Brushed-DC H-bridge, 45 V, 3.6 A peak, HSOP-8 PowerPAD"),
    "R2": ("Device:R", "30.1k 1%", "Resistor_SMD:R_0603_1608Metric",
           "", "", "Resistor, 30.1 kOhm, 1 %, 0603 (ILIM, I_TRIP ~2.13 A)"),
    "J2": ("Connector:Screw_Terminal_01x02", "MOTOR",
           "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
           "", "Phoenix MKDS 1,5/2-5,08", "Motor output, 2-pin screw terminal, 5.08 mm"),
    "J3": ("Connector_Generic:Conn_01x05", "MCU",
           "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
           "", "", "MCU header 1x5, 2.54 mm: +3V3, IN1, IN2, ISENSE, GND"),
}

# ref -> {pin number: net}
PINS = {
    "J1": {"1": "VIN", "2": "GND"},
    "D1": {"1": "VIN", "2": "GND"},            # 1 = cathode
    "R1": {"1": "VIN", "2": "VM"},
    "C1": {"1": "VM", "2": "GND"},             # 1 = +
    "C2": {"1": "VM", "2": "GND"},
    "R4": {"1": "VIN", "2": "LED_A"},
    "D2": {"1": "GND", "2": "LED_A"},          # 1 = K, 2 = A
    "U2": {"1": "INA_OUT", "2": "GND", "3": "VIN", "4": "VM", "5": "+3V3"},
    "R3": {"1": "INA_OUT", "2": "ISENSE"},
    "C4": {"1": "ISENSE", "2": "GND"},
    "C3": {"1": "+3V3", "2": "GND"},
    "U1": {"1": "GND", "2": "IN2", "3": "IN1", "4": "ILIM", "5": "VM",
           "6": "OUT1", "7": "GND", "8": "OUT2", "9": "GND"},
    "R2": {"1": "ILIM", "2": "GND"},
    "J2": {"1": "OUT1", "2": "OUT2"},
    "J3": {"1": "+3V3", "2": "IN1", "3": "IN2", "4": "ISENSE", "5": "GND"},
}

POWER_NETS = {"GND", "+3V3"}  # drawn with power symbols in the schematic


def nets():
    out = {}
    for ref, pins in PINS.items():
        for pin, net in pins.items():
            out.setdefault(net, []).append((ref, pin))
    return out
