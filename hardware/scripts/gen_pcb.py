"""Generate hardware/dc-motor-driver.kicad_pcb: placement, routing, pours.

Run with KiCad's bundled Python (it has the pcbnew module):
    "<KiCad>/bin/python.exe" hardware/scripts/gen_pcb.py

Everything is placed and routed explicitly from the tables below, so the board
is reproducible and every trace is a deliberate decision:
  * power path J1 -> D1 -> R1 (shunt) -> U1 VM is a short 1.5 mm run,
    necked to 1.0 mm only at the DRV8871 pins (0.5 mm pads on a 1.27 mm pitch);
  * U2's IN+/IN- are Kelvin taps from the inner edges of R1's pads, routed as
    a pair away from OUT1/OUT2;
  * U1's PowerPAD has 8 thermal vias into GND pours on both layers;
  * bottom layer is a near-solid GND pour (one ISENSE run is the only track).
Coordinates are in mm from the board's top-left corner.
"""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
import design  # noqa: E402
import gen_schematic  # noqa: E402  (symbol UUIDs for schematic <-> board links)

HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(HW, design.PROJECT + ".kicad_pcb")

W, H = 40.0, 30.0          # board size
OX, OY = 100.0, 100.0      # board top-left in KiCad page coordinates
CORNER_R = 1.0


def fpdir():
    for env in ("KICAD10_FOOTPRINT_DIR", "KICAD9_FOOTPRINT_DIR"):
        if os.environ.get(env):
            return os.environ[env]
    here = os.path.dirname(sys.executable)
    for cand in (os.path.join(here, "..", "share", "kicad", "footprints"),
                 "/usr/share/kicad/footprints"):
        if os.path.isdir(cand):
            return os.path.abspath(cand)
    raise SystemExit("footprint library folder not found; set KICAD10_FOOTPRINT_DIR")


FPDIR = fpdir()


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


def mm(v):
    return pcbnew.FromMM(v)


# ---------------------------------------------------------------------------
# Placement: ref -> (x, y, rotation_deg) of the footprint origin
# ---------------------------------------------------------------------------
PLACE = {
    "J1": (5.6, 19.3, 270),     # pin 1 (VIN) at origin, pin 2 (GND) 5.08 mm below
    "D1": (13.8, 21.45, 270),   # cathode on the VIN line
    "R1": (20.1, 19.3, 0),      # shunt, VIN pad left, VM pad right
    "C1": (21.0, 25.7, 180),    # + pad on the right (VM)
    "U1": (25.0, 13.0, 270),    # pins 1-4 on top (logic), 5-8 bottom (VM, OUT1, PGND, OUT2)
    "C2": (21.4, 15.0, 90),     # VM bypass, 1.7 mm from pin 5, GND side into the PowerPAD
    "J2": (34.5, 19.2, 90),     # pin 1 OUT1, pin 2 OUT2 above it
    "J3": (22.16, 3.0, 90),     # header along the top edge, pin 1 (+3V3) on the left
    "U2": (17.8, 14.5, 0),      # IN+/IN- face down toward R1
    "C3": (20.6, 11.4, 0),
    "R2": (21.0, 9.0, 90),
    "R3": (14.1, 13.55, 180),
    "C4": (13.1, 11.2, 90),
    "R4": (11.2, 14.4, 90),
    "D2": (11.2, 10.9, 270),
}
HOLES = [(3.0, 3.0), (37.0, 3.0), (37.0, 27.0)]  # M2 mounting holes

# ---------------------------------------------------------------------------
# Routing. Each entry: (net, width, layer, [points]); a point is (x, y) or
# ("ref", "pad") for a pad centre. "F" = top, "B" = bottom.
# ---------------------------------------------------------------------------
PWR, NECK = 1.5, 1.0
ROUTES = [
    # --- VIN: J1 -> D1 (TVS) -> R1 high side --------------------------------
    ("/VIN", PWR, "F", [("J1", "1"), (11.2, 19.3), ("D1", "1"), ("R1", "1")]),
    ("/VIN", 0.4, "F", [(11.2, 19.3), ("R4", "1")]),                      # LED feed
    # Kelvin tap, high side: from the inner top corner of R1 pad 1
    ("/VIN", 0.25, "F", [(17.6, 17.85), (17.6, 16.387), ("U2", "3")]),
    # --- VM: R1 low side -> U1 pin 5, C1, C2 --------------------------------
    ("/VM", PWR, "F", [("R1", "2"), (23.062, 18.8)]),
    ("/VM", NECK, "F", [(23.062, 18.8), (23.062, 17.4), ("U1", "5")]),
    ("/VM", 0.8, "F", [("C2", "1"), (23.0, 15.825)]),
    ("/VM", PWR, "F", [("R1", "2"), (23.062, 21.6), (23.8, 22.338), ("C1", "1")]),
    # Kelvin tap, low side: inner top corner of R1 pad 2, runs beside the VIN tap
    ("/VM", 0.25, "F", [(22.6, 17.85), (21.8, 17.05), (19.9, 17.05), (18.937, 16.087), ("U2", "4")]),
    # --- Motor outputs -------------------------------------------------------
    ("/OUT1", NECK, "F", [("U1", "6"), (24.365, 17.2), (26.365, 19.2)]),
    ("/OUT1", PWR, "F", [(26.365, 19.2), ("J2", "1")]),
    ("/OUT2", NECK, "F", [("U1", "8"), (26.905, 16.6), (28.2, 16.6)]),
    ("/OUT2", PWR, "F", [(28.2, 16.6), (30.68, 14.12), ("J2", "2")]),
    # --- U1 grounds into the PowerPAD -----------------------------------------
    ("GND", 0.5, "F", [("U1", "7"), (25.635, 14.0)]),
    ("GND", 0.5, "F", [("U1", "1"), (26.905, 12.0)]),
    ("GND", 0.5, "F", [("C2", "2"), (23.0, 14.175)]),
    # --- Ground return J1 -> D1 -> C1 ----------------------------------------
    ("GND", PWR, "F", [("J1", "2"), (13.8, 24.38), (16.5, 24.38), (17.82, 25.7), ("C1", "2")]),
    ("GND", PWR, "F", [(13.8, 24.38), ("D1", "2")]),
    # --- Logic ----------------------------------------------------------------
    ("/IN1", 0.3, "F", [("J3", "2"), (24.7, 8.2), (24.365, 8.535), ("U1", "3")]),
    ("/IN2", 0.3, "F", [("J3", "3"), (27.24, 6.6), (25.635, 8.205), ("U1", "2")]),
    ("/ILIM", 0.3, "F", [("U1", "4"), (23.095, 9.825), ("R2", "1")]),
    ("+3V3", 0.4, "F", [("J3", "1"), (19.775, 5.385), ("C3", "1")]),
    ("+3V3", 0.4, "F", [("C3", "1"), (18.937, 12.238), ("U2", "5")]),
    ("/LED_A", 0.3, "F", [("R4", "2"), ("D2", "2")]),
    # --- Current-sense output and filter --------------------------------------
    ("/INA_OUT", 0.3, "F", [("U2", "1"), ("R3", "1")]),
    ("/ISENSE", 0.3, "F", [("R3", "2"), ("C4", "1")]),
    ("/ISENSE", 0.3, "F", [("C4", "1"), (14.3, 12.025)]),
    # ISENSE crosses under IN1/IN2 on the bottom layer, straight to J3 pin 4
    ("/ISENSE", 0.3, "B", [(14.3, 12.025), (14.3, 6.6), (15.5, 5.4), (28.4, 5.4), (29.78, 4.02), ("J3", "4")]),
    # --- local GND stubs to vias ----------------------------------------------
    ("GND", 0.4, "F", [("U2", "2"), (15.6, 14.6)]),
    ("GND", 0.4, "F", [("R2", "2"), (21.0, 7.1)]),
    ("GND", 0.4, "F", [("C3", "2"), (22.2, 11.6)]),
    ("GND", 0.4, "F", [("C4", "2"), (13.1, 9.2)]),
    ("GND", 0.4, "F", [("D2", "1"), (11.2, 8.4)]),
]

# (net, x, y, diameter, drill)
VIAS = [
    ("/ISENSE", 14.3, 12.025, 0.6, 0.3),
    # PowerPAD: 6 vias come with the footprint; two more at the pad ends
    ("GND", 22.95, 13.0, 0.6, 0.3),
    ("GND", 27.05, 13.0, 0.6, 0.3),
    # local ground vias
    ("GND", 15.6, 14.6, 0.6, 0.3),
    ("GND", 21.0, 7.1, 0.6, 0.3),
    ("GND", 13.1, 9.2, 0.6, 0.3),
    ("GND", 11.2, 8.4, 0.6, 0.3),
    # C1 / D1 return to the bottom pour
    ("GND", 16.6, 27.4, 0.8, 0.4),
    ("GND", 19.4, 27.4, 0.8, 0.4),
    ("GND", 15.4, 25.6, 0.8, 0.4),
    # around the PowerPAD / PGND
    ("GND", 28.6, 11.4, 0.6, 0.3),
    ("GND", 28.6, 9.6, 0.6, 0.3),
    ("GND", 22.2, 11.6, 0.6, 0.3),
]

# Silkscreen text: (text, x, y, size, layer)
SILK = [
    ("12V IN", 5.6, 15.2, 0.9, "F"),
    ("MOTOR", 34.8, 23.3, 0.9, "F"),
    ("3V3", 22.16, 5.0, 0.8, "F"),
    ("IN1", 24.7, 5.0, 0.8, "F"),
    ("IN2", 27.24, 5.0, 0.8, "F"),
    ("ISN", 29.78, 5.0, 0.8, "F"),
    ("GND", 32.32, 5.0, 0.8, "F"),
]

# Reference designator positions where the library default would sit on a
# neighbour's pad: ref -> (x, y, size, angle)
REF_POS = {
    "D1": (13.8, 25.9, 0.8, 0), "J1": (5.6, 28.6, 0.9, 0), "C1": (21.0, 25.7, 0.8, 0),
    "C2": (20.35, 15.0, 0.8, 90), "C3": (20.6, 12.55, 0.8, 0), "C4": (14.9, 10.6, 0.8, 0),
    "D2": (9.4, 10.9, 0.8, 0), "R4": (9.4, 14.4, 0.8, 0), "R3": (14.1, 14.9, 0.8, 0),
    "R2": (22.7, 7.8, 0.8, 0), "R1": (20.1, 21.7, 0.9, 0), "U2": (17.8, 12.1, 0.8, 0),
    "U1": (28.3, 7.8, 0.9, 0), "J2": (34.5, 10.0, 0.9, 0), "J3": (19.0, 2.4, 0.9, 0),
}


def build():
    board = pcbnew.NewBoard(PCB)
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    # drill/place origin at the bottom-left corner: fab files get positive X/Y
    ds.SetAuxOrigin(P(0, H))
    tb = board.GetTitleBlock()
    tb.SetTitle("12 V brushed-DC motor driver with current sensing")
    tb.SetRevision("A")
    tb.SetComment(0, "2-layer, 40 x 30 mm, 1.6 mm FR-4, 1 oz copper")
    tb.SetComment(1, "Generated by hardware/scripts/gen_pcb.py from design.py")

    # ---- outline (rounded rectangle) -------------------------------------
    r = CORNER_R
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a)); s.SetEnd(P(*b))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
        board.Add(s)
    def arc(a, m, b):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(P(*a), P(*m), P(*b))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
        board.Add(s)
    k = r * (1 - 0.70710678)
    seg((r, 0), (W - r, 0)); arc((W - r, 0), (W - k, k), (W, r))
    seg((W, r), (W, H - r)); arc((W, H - r), (W - k, H - k), (W - r, H))
    seg((W - r, H), (r, H)); arc((r, H), (k, H - k), (0, H - r))
    seg((0, H - r), (0, r)); arc((0, r), (k, k), (r, 0))

    # ---- nets --------------------------------------------------------------
    nets = {}
    for name in sorted(design.nets()):
        full = name if name in design.POWER_NETS else "/" + name
        ni = pcbnew.NETINFO_ITEM(board, full)
        board.Add(ni)
        nets[full] = ni

    # ---- footprints ----------------------------------------------------------
    fps = {}
    for ref, (lib_id, value, fpid, lcsc, mpn, desc) in design.PARTS.items():
        lib, name = fpid.split(":")
        fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPath(pcbnew.KIID_PATH("/" + gen_schematic.uid("sym", ref)))
        fp.SetSheetname("/")
        fp.SetSheetfile(design.PROJECT + ".kicad_sch")
        sym = gen_schematic.lib_symbol(lib_id)
        sheet = next((p[2] for p in sym if isinstance(p, list) and p[:2] == ["property", "Datasheet"]), "")
        fp.GetField("Datasheet").SetText(str(sheet))
        for fname, fval in (("LCSC", lcsc), ("MPN", mpn), ("Description", desc)):
            fp.SetField(fname, fval)
            f = fp.GetField(fname)
            f.SetVisible(False)
            f.SetLayer(pcbnew.F_Fab)
        x, y, rot = PLACE[ref]
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num in design.PINS[ref]:
                net = design.PINS[ref][num]
                pad.SetNet(nets[net if net in design.POWER_NETS else "/" + net])
        if ref == "U1":
            for pad in fp.Pads():
                if pad.GetNumber() == "9":
                    pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        if ref in REF_POS:
            rx, ry, rs, ra = REF_POS[ref]
            rf = fp.Reference()
            rf.SetPosition(P(rx, ry))
            rf.SetTextAngleDegrees(ra)
            rf.SetTextSize(pcbnew.VECTOR2I(mm(rs), mm(rs)))
            rf.SetTextThickness(mm(0.15))
        board.Add(fp)
        fps[ref] = fp

    for i, (x, y) in enumerate(HOLES, 1):
        fp = pcbnew.FootprintLoad(os.path.join(FPDIR, "MountingHole.pretty"), "MountingHole_2.2mm_M2")
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_2.2mm_M2"))
        fp.SetReference("H%d" % i)
        fp.SetValue("M2")
        fp.SetBoardOnly(True)
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
        fp.SetPosition(P(x, y))
        fp.Reference().SetVisible(False)
        board.Add(fp)

    def pad_pos(ref, num):
        pads = [p for p in fps[ref].Pads() if p.GetNumber() == num]
        # the SMD pad (largest) for multi-pad numbers such as U1's PowerPAD
        return pads[0].GetPosition()

    def point(p):
        if isinstance(p[0], str):
            return pad_pos(*p)
        return P(*p)

    layers = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}
    for net, width, layer, pts in ROUTES:
        pp = [point(p) for p in pts]
        for a, b in zip(pp, pp[1:]):
            if a == b:
                continue
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(a); t.SetEnd(b)
            t.SetWidth(mm(width)); t.SetLayer(layers[layer]); t.SetNet(nets[net])
            board.Add(t)

    for net, x, y, dia, drill in VIAS:
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(P(x, y))
        v.SetWidth(mm(dia)); v.SetDrill(mm(drill))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(nets[net])
        board.Add(v)

    # ---- GND pours on both layers -------------------------------------------
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(nets["GND"])
        z.SetZoneName("GND_" + ("TOP" if layer == pcbnew.F_Cu else "BOT"))
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((0.2, 0.2), (W - 0.2, 0.2), (W - 0.2, H - 0.2), (0.2, H - 0.2)):
            ol.Append(mm(OX + x), mm(OY + y))
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetAssignedPriority(0)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        board.Add(z)

    # ---- silkscreen -----------------------------------------------------------
    for s, x, y, size, side in SILK:
        if size <= 0:
            continue
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetPosition(P(x, y))
        t.SetLayer(pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.15))
        if side == "B":
            t.SetMirrored(True)
        board.Add(t)

    # Zones are filled by build.py (kicad-cli pcb drc --refill-zones --save-board),
    # the same filler the GUI uses, so the saved fill always matches the rules.
    pcbnew.SaveBoard(PCB, board)
    print("wrote", PCB)


if __name__ == "__main__":
    build()
