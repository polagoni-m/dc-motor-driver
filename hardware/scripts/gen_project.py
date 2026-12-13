"""Write the KiCad project files: .kicad_pro (JLCPCB 2-layer rules, net classes),
.kicad_dru (custom rules), sym-lib-table and fp-lib-table.

The library tables list only the stock libraries this design uses, through the
${KICAD10_*_DIR} variables, so ERC/DRC find them even on a machine (or CI
container) without global library tables.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import design  # noqa: E402

HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# JLCPCB standard 2-layer capabilities (1 oz outer copper, 1.6 mm FR-4).
RULES = {
    "allow_blind_buried_vias": False,
    "allow_microvias": False,
    "max_error": 0.005,
    "min_clearance": 0.127,           # 5 mil trace/space
    "min_connection": 0.0,
    "min_copper_edge_clearance": 0.3,
    "min_groove_width": 0.0,
    "min_hole_clearance": 0.25,       # hole edge to copper of another net
    "min_hole_to_hole": 0.25,
    "min_microvia_diameter": 0.2,
    "min_microvia_drill": 0.1,
    "min_resolved_spokes": 2,
    "min_silk_clearance": 0.0,
    "min_text_height": 0.8,
    "min_text_thickness": 0.15,
    "min_through_hole_diameter": 0.3,  # 0.3 mm minimum drill
    "min_track_width": 0.127,
    "min_via_annular_width": 0.13,
    "min_via_diameter": 0.56,
    "solder_mask_to_copper_clearance": 0.0,
    "use_height_for_length_calcs": True,
}

SEVERITIES = {
    "courtyards_overlap": "error", "silk_over_copper": "error", "silk_overlap": "warning",
    "unconnected_items": "error", "clearance": "error", "track_width": "error",
    "hole_clearance": "error", "copper_edge_clearance": "error", "annular_width": "error",
    "drill_out_of_range": "error", "starved_thermal": "error", "lib_footprint_issues": "warning",
    "lib_footprint_mismatch": "warning", "isolated_copper": "warning",
}

NETCLASS_BASE = {
    "bus_width": 12, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
    "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
    "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "wire_width": 6,
}

NETCLASSES = [
    dict(NETCLASS_BASE, name="Default", priority=2147483647, clearance=0.15, track_width=0.25,
         via_diameter=0.6, via_drill=0.3),
    # 2 A continuous: 1.5 mm on 1 oz outer copper is ~10 C rise (IPC-2221); 1.0 mm minimum.
    dict(NETCLASS_BASE, name="Power", priority=0, clearance=0.2, track_width=1.5,
         via_diameter=0.8, via_drill=0.4),
]
NET_PATTERNS = [
    {"netclass": "Power", "pattern": "/VIN"},
    {"netclass": "Power", "pattern": "/VM"},
    {"netclass": "Power", "pattern": "/OUT1"},
    {"netclass": "Power", "pattern": "/OUT2"},
    {"netclass": "Power", "pattern": "GND"},
]

DRU = """(version 1)

# Motor outputs carry the full 2 A motor current and have no thin sense taps,
# so enforce >= 1.0 mm everywhere on them (1.0 mm is the neck at the DRV8871 pins).
(rule "Motor outputs >= 1.0 mm"
  (condition "A.NetName == '/OUT1' || A.NetName == '/OUT2'")
  (constraint track_width (min 1.0mm)))

# JLCPCB: keep 0.3 mm drills as the floor for every plated hole.
(rule "JLCPCB minimum drill"
  (constraint hole_size (min 0.3mm)))
"""

SYMLIBS = sorted({p[0].split(":")[0] for p in design.PARTS.values()} | {"power"})
FPLIBS = sorted({p[2].split(":")[0] for p in design.PARTS.values()} | {"MountingHole"})


def write_tables():
    with open(os.path.join(HW, "sym-lib-table"), "w", newline="\n") as f:
        f.write("(sym_lib_table\n\t(version 7)\n")
        for lib in SYMLIBS:
            if lib == design.LOCAL_LIB:
                uri = "${KIPRJMOD}/%s.kicad_sym" % lib
            else:
                uri = "${KICAD10_SYMBOL_DIR}/%s.kicad_sym" % lib
            f.write('\t(lib (name "%s") (type "KiCad") (uri "%s") (options "") (descr ""))\n' % (lib, uri))
        f.write(")\n")
    with open(os.path.join(HW, "fp-lib-table"), "w", newline="\n") as f:
        f.write("(fp_lib_table\n\t(version 7)\n")
        for lib in FPLIBS:
            uri = "${KICAD10_FOOTPRINT_DIR}/%s.pretty" % lib
            f.write('\t(lib (name "%s") (type "KiCad") (uri "%s") (options "") (descr ""))\n' % (lib, uri))
        f.write(")\n")


def write_pro():
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1, "copper_line_width": 0.2,
                    "silk_line_width": 0.15, "silk_text_size_h": 1.0, "silk_text_size_v": 1.0,
                    "silk_text_thickness": 0.15,
                    "pads": {"drill": 1.0, "height": 1.7, "width": 1.7},
                    "zones": {"min_clearance": 0.3},
                },
                "diff_pair_dimensions": [],
                "drc_exclusions": [],
                "rule_severities": SEVERITIES,
                "rules": RULES,
                "track_widths": [0.25, 0.4, 1.0, 1.5],
                "via_dimensions": [{"diameter": 0.6, "drill": 0.3}, {"diameter": 0.8, "drill": 0.4}],
            },
        },
        "boards": [],
        "erc": {
            "erc_exclusions": [],
            "meta": {"version": 0},
            "pin_map": [],
            "rule_severities": {"lib_symbol_issues": "warning", "footprint_link_issues": "warning"},
        },
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": design.PROJECT + ".kicad_pro", "version": 3},
        "net_settings": {
            "classes": NETCLASSES,
            "meta": {"version": 4},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": NET_PATTERNS,
        },
        "pcbnew": {"page_layout_descr_file": ""},
        "schematic": {"page_layout_descr_file": ""},
        "sheets": [],
        "text_variables": {},
    }
    # pin_map left empty -> KiCad default ERC matrix
    del pro["erc"]["pin_map"]
    with open(os.path.join(HW, design.PROJECT + ".kicad_pro"), "w", newline="\n") as f:
        json.dump(pro, f, indent=2)
        f.write("\n")
    with open(os.path.join(HW, design.PROJECT + ".kicad_dru"), "w", newline="\n") as f:
        f.write(DRU)


if __name__ == "__main__":
    write_tables()
    write_pro()
    print("wrote project files in", HW)
