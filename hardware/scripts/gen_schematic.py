"""Generate hardware/dc-motor-driver.kicad_sch from design.py.

Symbols are copied from the stock KiCad libraries into the schematic's
lib_symbols cache, so the file opens without any extra library setup. The one
part without a stock symbol (SMBJ15A, unidirectional TVS) lives in the project
library dc-motor-driver.kicad_sym, which this script also writes.

Every pin gets a short wire stub and a net label (or a GND / +3V3 power
symbol), the same "nets joined by name" style as the original schematic.py.

Run with any Python 3:  python hardware/scripts/gen_schematic.py
then  kicad-cli sch upgrade --force hardware/dc-motor-driver.kicad_sch
(build.py does both).
"""
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
import design  # noqa: E402
from sexpr import Str, dump, find, find_all, load_symbol  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
SCH = os.path.join(HW, design.PROJECT + ".kicad_sch")
SYMLIB = os.path.join(HW, design.PROJECT + ".kicad_sym")


def kicad_share():
    for env in ("KICAD10_SYMBOL_DIR", "KICAD9_SYMBOL_DIR", "KICAD_SYMBOL_DIR"):
        if os.environ.get(env):
            return os.environ[env]
    for cand in (
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\KiCad\10.0\share\kicad\symbols"),
        r"C:\Program Files\KiCad\10.0\share\kicad\symbols",
        "/usr/share/kicad/symbols",
    ):
        if os.path.isdir(cand):
            return cand
    raise SystemExit("KiCad symbol library folder not found; set KICAD10_SYMBOL_DIR")


SYMDIR = kicad_share()
NS = uuid.UUID("6f1c3d1e-2b7a-4c55-9a51-0d6f3c2b8e10")


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


ROOT_UUID = uid("root")


def fmt(v):
    v = round(v, 4)
    return ("%.4f" % v).rstrip("0").rstrip(".") if v != int(v) else str(int(v))


# --------------------------------------------------------------------------
# Library symbols
# --------------------------------------------------------------------------

def smbj15a_symbol():
    """Unidirectional TVS = Device:D_Zener graphics, renamed and re-described."""
    sym = load_symbol(os.path.join(SYMDIR, "Device.kicad_sym"), "D_Zener")
    sym[1] = Str("SMBJ15A")
    for node in sym:
        if isinstance(node, list) and node and node[0] == "symbol":
            node[1] = Str(node[1].replace("D_Zener", "SMBJ15A"))
        if isinstance(node, list) and node and node[0] == "property":
            name = node[1]
            if name == "Value":
                node[2] = Str("SMBJ15A")
            elif name == "Footprint":
                node[2] = Str("Diode_SMD:D_SMB")
            elif name == "Datasheet":
                node[2] = Str("https://www.littelfuse.com/products/tvs-diodes/surface-mount/smbj")
            elif name == "Description":
                node[2] = Str("TVS diode, unidirectional, 15 V stand-off, 24.4 V max clamp, 600 W, SMB (DO-214AA)")
            elif name == "ki_keywords":
                node[2] = Str("TVS transient suppressor unidirectional diode")
            elif name == "ki_fp_filters":
                node[2] = Str("D*SMB*")
    return sym


def write_project_symlib():
    lib = ["kicad_symbol_lib", ["version", "20251024"], ["generator", Str("kicad_symbol_editor")],
           ["generator_version", Str("10.0")], smbj15a_symbol()]
    with open(SYMLIB, "w", encoding="utf-8", newline="\n") as f:
        f.write(dump(lib) + "\n")


LIBFILES = {}


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib == design.LOCAL_LIB:
        sym = smbj15a_symbol()
    else:
        sym = load_symbol(os.path.join(SYMDIR, lib + ".kicad_sym"), name)
        if find(sym, "extends") is not None:
            raise SystemExit(f"{lib_id} uses 'extends'; pick a base symbol")
    return sym


def pins_of(sym):
    """[(number, x, y, angle_deg)] in library coordinates (Y up)."""
    out = []

    def walk(node):
        for x in node:
            if isinstance(x, list) and x:
                if x[0] == "pin":
                    at = find(x, "at")
                    num = find(x, "number")[1]
                    out.append((str(num), float(at[1]), float(at[2]), float(at[3])))
                elif x[0] == "symbol":
                    walk(x)

    walk(sym)
    return out


# --------------------------------------------------------------------------
# Geometry (schematic Y points down; rotation is CCW on screen)
# --------------------------------------------------------------------------

def rot(vx, vy, deg):
    a = math.radians(deg)
    c, s = round(math.cos(a)), round(math.sin(a))
    return vx * c + vy * s, -vx * s + vy * c


def pin_pos(sx, sy, srot, px, py, pang):
    dx, dy = rot(px, -py, srot)
    ox, oy = rot(-math.cos(math.radians(pang)), math.sin(math.radians(pang)), srot)
    return (sx + dx, sy + dy), (round(ox), round(oy))


# --------------------------------------------------------------------------
# Schematic items
# --------------------------------------------------------------------------

def effects(size=1.27, justify=None, hide=False, bold=False):
    font = ["font", ["size", fmt(size), fmt(size)]]
    if bold:
        font.append(["bold", "yes"])
    e = ["effects", font]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


def prop(name, value, x, y, ang=0, hide=False, justify=None, size=1.27):
    """A symbol field. `ang` is stored as-is; for a symbol rotated 90/270 pass 90
    so the text reads horizontally."""
    p = ["property", Str(name), Str(value), ["at", fmt(x), fmt(y), fmt(ang)]]
    if hide:
        p.append(["hide", "yes"])
    p.append(effects(size, justify))
    return p


def wire(x1, y1, x2, y2):
    return ["wire", ["pts", ["xy", fmt(x1), fmt(y1)], ["xy", fmt(x2), fmt(y2)]],
            ["stroke", ["width", "0"], ["type", "default"]],
            ["uuid", Str(uid("wire", fmt(x1), fmt(y1), fmt(x2), fmt(y2)))]]


def label(net, x, y, direction):
    ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[direction]
    just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[ang]
    return ["label", Str(net), ["at", fmt(x), fmt(y), str(ang)], effects(1.27, just),
            ["uuid", Str(uid("label", net, fmt(x), fmt(y)))]]


def text(s, x, y, size=1.27, bold=False):
    return ["text", Str(s), ["exclude_from_sim", "no"], ["at", fmt(x), fmt(y), "0"],
            effects(size, "left bottom", bold=bold), ["uuid", Str(uid("text", s))]]


PWR_COUNT = [0]


def symbol_instance(lib_id, ref, value, x, y, r, fields, pins, in_bom=True):
    node = ["symbol", ["lib_id", Str(lib_id)], ["at", fmt(x), fmt(y), str(r)], ["unit", "1"],
            ["exclude_from_sim", "no"], ["in_bom", "yes" if in_bom else "no"],
            ["on_board", "yes" if in_bom else "no"], ["dnp", "no"],
            ["uuid", Str(uid("sym", ref))]]
    node += fields
    for p in pins:
        node.append(["pin", Str(p), ["uuid", Str(uid("pin", ref, p))]])
    node.append(["instances", ["project", Str(design.PROJECT),
                               ["path", Str("/" + ROOT_UUID), ["reference", Str(ref)], ["unit", "1"]]]])
    return node


def power_symbol(name, x, y, direction):
    """Place power:GND / power:+3V3 so its body points along `direction`."""
    PWR_COUNT[0] += 1
    ref = "#PWR%02d" % PWR_COUNT[0]
    if name == "GND":
        r = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[direction]
        vx, vy = rot(0, 5.08, r)
    else:
        r = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}[direction]
        vx, vy = rot(0, -3.81, r)
    fields = [prop("Reference", ref, x, y, hide=True),
              prop("Value", name, x + vx, y + vy),
              prop("Footprint", "", x, y, hide=True),
              prop("Datasheet", "", x, y, hide=True),
              prop("Description", "", x, y, hide=True)]
    return symbol_instance("power:" + name, ref, name, x, y, r, fields, ["1"], in_bom=False)


def pwr_flag(net, x, y):
    """PWR_FLAG at (x, y) with a stub down to a label / power symbol."""
    PWR_COUNT[0] += 1
    ref = "#FLG%02d" % PWR_COUNT[0]
    fields = [prop("Reference", ref, x, y - 1.905, hide=True),
              prop("Value", "PWR_FLAG", x, y - 3.81),
              prop("Footprint", "", x, y, hide=True),
              prop("Datasheet", "", x, y, hide=True),
              prop("Description", "", x, y, hide=True)]
    items = [symbol_instance("power:PWR_FLAG", ref, "PWR_FLAG", x, y, 0, fields, ["1"], in_bom=False),
             wire(x, y, x, y + 2.54)]
    items += net_terminal(net, x, y + 2.54, (0, 1))
    return items


def net_terminal(net, x, y, direction):
    if net in design.POWER_NETS:
        return [power_symbol(net, x, y, direction)]
    return [label(net, x, y, direction)]


# Placement on an A4 sheet: ref -> (x, y, rotation). Grid 2.54 mm.
PLACE = {
    # A. power input
    "J1": (25.4, 55.88, 180),
    "D1": (48.26, 63.5, 270),
    "R1": (71.12, 50.8, 90),
    "C1": (96.52, 63.5, 0),
    "C2": (111.76, 63.5, 0),
    "R4": (129.54, 58.42, 0),
    "D2": (129.54, 69.85, 90),
    # B. current sense
    "U2": (50.8, 132.08, 0),
    "R3": (78.74, 127.0, 90),
    "C4": (96.52, 137.16, 0),
    "C3": (30.48, 160.02, 0),
    # C. H-bridge
    "U1": (195.58, 63.5, 0),
    "R2": (167.64, 83.82, 0),
    "J2": (241.3, 63.5, 0),
    # D. MCU header
    "J3": (205.74, 137.16, 0),
}

# Pins whose stub should be longer (to keep labels clear of symbol text).
STUB = 2.54

# Pins joined by a direct wire instead of labels: (ref, pin) pairs on one line.
DIRECT = [(("R4", "2"), ("D2", "2"))]


def build():
    lib_cache = {}
    items = []
    direct_pins = {p for pair in DIRECT for p in pair}
    pin_ends = {}
    for ref, (lib_id, value, fp, lcsc, mpn, desc) in design.PARTS.items():
        sym = lib_cache.setdefault(lib_id, lib_symbol(lib_id))
        x, y, r = PLACE[ref]
        pins = pins_of(sym)
        seen = {}
        for num, px, py, pang in pins:
            (ex, ey), (ox, oy) = pin_pos(x, y, r, px, py, pang)
            key = (round(ex, 3), round(ey, 3))
            if key in seen:  # stacked pins (DRV8871 GND/PGND/PAD) share one stub
                continue
            seen[key] = num
            pin_ends[(ref, num)] = (ex, ey)
            if (ref, num) in direct_pins:
                continue
            net = design.PINS[ref][num]
            tx, ty = ex + ox * STUB, ey + oy * STUB
            items.append(wire(ex, ey, tx, ty))
            items += net_terminal(net, tx, ty, (ox, oy))
        # fields
        two_pin = len(pins) == 2 and not ref.startswith("J")
        if two_pin:
            # body orientation from pin positions
            (ax, ay), _ = pin_pos(x, y, r, pins[0][1], pins[0][2], pins[0][3])
            if abs(ax - x) < 0.01:  # vertical part: text to the right
                dx = 3.81 if lib_id.endswith(":LED") else 2.54
                rpos, vpos, just = (x + dx, y - 1.27), (x + dx, y + 1.27), "left"
            else:  # horizontal part: text above
                rpos, vpos, just = (x, y - 3.81), (x, y - 2.0), None
        else:
            props = {p[1]: p for p in find_all(sym, "property")}
            def tf(name):
                at = find(props[name], "at")
                dx, dy = rot(float(at[1]), -float(at[2]), r)
                return x + dx, y + dy
            rpos, vpos, just = tf("Reference"), tf("Value"), None
        fa = 90 if r in (90, 270) else 0
        fields = [
            prop("Reference", ref, *rpos, ang=fa, justify=just),
            prop("Value", value, *vpos, ang=fa, justify=just),
            prop("Footprint", fp, x, y, hide=True),
            prop("Datasheet", next((p[2] for p in find_all(sym, "property") if p[1] == "Datasheet"), ""), x, y, hide=True),
            prop("Description", desc, x, y, hide=True),
            prop("LCSC", lcsc, x, y, hide=True),
            prop("MPN", mpn, x, y, hide=True),
        ]
        items.insert(0, symbol_instance(lib_id, ref, value, x, y, r, fields, [p[0] for p in pins]))

    for a, b in DIRECT:
        (x1, y1), (x2, y2) = pin_ends[a], pin_ends[b]
        items.append(wire(x1, y1, x2, y2))
        net = design.PINS[a[0]][a[1]]
        items.append(label(net, x1, round((y1 + y2) / 2 / 1.27) * 1.27, (1, 0)))

    # power flags: VM (fed through the shunt), GND and +3V3 (from the MCU via J3)
    items += pwr_flag("VM", 96.52, 40.64)
    items += pwr_flag("GND", 106.68, 167.64)
    items += pwr_flag("+3V3", 233.68, 129.54)

    notes = [
        ("A. POWER INPUT 12 V, TVS, SHUNT, BULK/BYPASS", 17.78, 33.02, 2.0, True),
        ("D1 SMBJ15A: 15 V stand-off, 24.4 V max clamp (< 26 V INA180 CM limit).", 17.78, 88.9, 1.27, False),
        ("C1/C2 at U1 pin 5 (VM). R4: (12 V - 2 V) / 2.2k = 4.5 mA.", 17.78, 92.71, 1.27, False),
        ("PWR_FLAG on VM: VM is supplied from J1 through R1, which ERC cannot see as a source.", 17.78, 96.52, 1.27, False),
        ("B. CURRENT SENSE (1 V/A)", 17.78, 109.22, 2.0, True),
        ("R1 50 mOhm x INA180A1 gain 20 = 1.0 V/A. Measures supply current (see README).", 17.78, 175.26, 1.27, False),
        ("R3/C4: fc = 1/(2 pi 1k 100n) = 1.6 kHz. C3 decouples U2 pin 5.", 17.78, 179.07, 1.27, False),
        ("Layout: U2 IN+/IN- are Kelvin taps from the inner edges of R1's pads.", 17.78, 182.88, 1.27, False),
        ("C. H-BRIDGE (I_TRIP = 64 kV / 30.1 k = 2.13 A)", 160.02, 33.02, 2.0, True),
        ("U1 pins 1, 7 and the PowerPAD (9) are GND; PAD has a thermal via array.", 160.02, 101.6, 1.27, False),
        ("D. MCU HEADER (3.3 V logic)", 160.02, 115.57, 2.0, True),
        ("PWR_FLAG on +3V3 and GND: both rails come from the MCU board / J1.", 160.02, 160.02, 1.27, False),
    ]
    for s, x, y, size, bold in notes:
        items.append(text(s, x, y, size, bold))

    lib_symbols = ["lib_symbols"]
    for lib_id, sym in sorted(lib_cache.items()):
        s = [x for x in sym]
        s[1] = Str(lib_id)
        lib_symbols.append(s)
    for name in ("GND", "+3V3", "PWR_FLAG"):
        s = load_symbol(os.path.join(SYMDIR, "power.kicad_sym"), name)
        s[1] = Str("power:" + name)
        lib_symbols.append(s)

    sch = ["kicad_sch", ["version", "20260306"], ["generator", Str("eeschema")],
           ["generator_version", Str("10.0")], ["uuid", Str(ROOT_UUID)], ["paper", Str("A4")],
           ["title_block", ["title", Str("12 V brushed-DC motor driver with current sensing")],
            ["rev", Str("A")], ["comment", "1", Str("DRV8871 H-bridge, INA180A1 high-side sense, 1.0 V/A")],
            ["comment", "2", Str("Generated by hardware/scripts/gen_schematic.py from design.py")]],
           lib_symbols]
    sch += items
    sch.append(["sheet_instances", ["path", Str("/"), ["page", Str("1")]]])
    sch.append(["embedded_fonts", "no"])
    with open(SCH, "w", encoding="utf-8", newline="\n") as f:
        f.write(dump(sch) + "\n")
    print("wrote", SCH)


if __name__ == "__main__":
    write_project_symlib()
    build()
