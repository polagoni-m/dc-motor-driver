"""Regenerate the KiCad project, run ERC/DRC and export every fabrication output.

    python hardware/scripts/build.py            # everything
    python hardware/scripts/build.py --check    # ERC + DRC only (no file changes)

Needs KiCad 10. Set KICAD_BIN to the folder holding kicad-cli (and, on Windows,
KiCad's python.exe) if it is not in the default install location.

Outputs:
  hardware/docs/erc.rpt, drc.rpt           ERC / DRC reports
  hardware/docs/schematic.pdf, board.pdf   schematic and board plots
  hardware/docs/render-top.png, -bottom.png, -iso.png   3D renders
  hardware/fab/dc-motor-driver-gerbers.zip Gerbers + Excellon drill (JLCPCB)
  hardware/fab/bom-jlcpcb.csv              BOM with LCSC numbers where known
  hardware/fab/cpl-jlcpcb.csv              pick-and-place (SMD parts)
"""
import csv
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
NAME = "dc-motor-driver"
SCH = os.path.join(HW, NAME + ".kicad_sch")
PCB = os.path.join(HW, NAME + ".kicad_pcb")
DOCS = os.path.join(HW, "docs")
FAB = os.path.join(HW, "fab")


def kicad_bin():
    if os.environ.get("KICAD_BIN"):
        return os.environ["KICAD_BIN"]
    for cand in (os.path.expandvars(r"%LOCALAPPDATA%\Programs\KiCad\10.0\bin"),
                 r"C:\Program Files\KiCad\10.0\bin", "/usr/bin"):
        if os.path.exists(os.path.join(cand, "kicad-cli.exe")) or os.path.exists(os.path.join(cand, "kicad-cli")):
            return cand
    raise SystemExit("kicad-cli not found; set KICAD_BIN")


BIN = kicad_bin()
CLI = os.path.join(BIN, "kicad-cli.exe" if os.name == "nt" else "kicad-cli")
KPY = os.path.join(BIN, "python.exe") if os.name == "nt" else sys.executable


def run(*args, ok=(0,)):
    print("+", " ".join(os.path.basename(a) if i == 0 else a for i, a in enumerate(args)))
    r = subprocess.run(args, cwd=HW)
    if r.returncode not in ok:
        raise SystemExit(f"command failed ({r.returncode})")
    return r.returncode


def cli(*args, ok=(0,)):
    return run(CLI, *args, ok=ok)


def generate():
    run(KPY, os.path.join(HERE, "gen_project.py"))
    run(KPY, os.path.join(HERE, "gen_schematic.py"))
    cli("sch", "upgrade", "--force", SCH)
    run(KPY, os.path.join(HERE, "gen_pcb.py"))
    # fill the GND pours with KiCad's own zone filler and save the board
    cli("pcb", "drc", "--refill-zones", "--save-board", "-o", os.path.join(tempfile.gettempdir(), "drc-fill.rpt"), PCB)


def check():
    os.makedirs(DOCS, exist_ok=True)
    erc = cli("sch", "erc", "--severity-all", "--exit-code-violations",
              "-o", os.path.join(DOCS, "erc.rpt"), SCH, ok=(0, 5))
    drc = cli("pcb", "drc", "--schematic-parity", "--severity-all", "--exit-code-violations",
              "-o", os.path.join(DOCS, "drc.rpt"), PCB, ok=(0, 5))
    for f in ("erc.rpt", "drc.rpt"):
        with open(os.path.join(DOCS, f), encoding="utf-8") as fh:
            print(f, "->", " | ".join(l.strip() for l in fh if "Found" in l or "ERC messages" in l))
    if erc or drc:
        raise SystemExit("ERC/DRC reported violations")


def gerbers():
    os.makedirs(FAB, exist_ok=True)
    tmp = tempfile.mkdtemp()
    layers = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
    cli("pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask",
        "--use-drill-file-origin", "-o", tmp + os.sep, PCB)
    cli("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm",
        "--drill-origin", "plot", "--excellon-separate-th", "-o", tmp + os.sep, PCB)
    zpath = os.path.join(FAB, NAME + "-gerbers.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(tmp)):
            info = zipfile.ZipInfo(f, date_time=(2026, 1, 1, 0, 0, 0))  # stable zip bytes
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(os.path.join(tmp, f), "rb") as fh:
                z.writestr(info, fh.read())
            print("  zip", f)
    shutil.rmtree(tmp)


def bom():
    out = os.path.join(FAB, "bom-jlcpcb.csv")
    cli("sch", "export", "bom", "-o", out,
        "--fields", "Value,Reference,Footprint,LCSC,MPN,Description,${QUANTITY}",
        "--labels", "Comment,Designator,Footprint,LCSC Part #,MPN,Description,Qty",
        "--group-by", "Value,Footprint,LCSC,MPN", "--ref-range-delimiter", "", SCH)


def cpl():
    tmp = os.path.join(tempfile.gettempdir(), NAME + "-pos.csv")
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
        "--smd-only", "--use-drill-file-origin", "-o", tmp, PCB)
    with open(tmp, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = os.path.join(FAB, "cpl-jlcpcb.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for r in rows:
            rot = float(r["Rot"]) % 360
            w.writerow([r["Ref"], r["Val"], r["Package"], "%.3fmm" % float(r["PosX"]),
                        "%.3fmm" % float(r["PosY"]), "%g" % rot,
                        "Top" if r["Side"] == "top" else "Bottom"])
    os.remove(tmp)
    print("  wrote", out, len(rows), "parts")


def docs():
    cli("sch", "export", "pdf", "-o", os.path.join(DOCS, "schematic.pdf"), SCH)
    tmp = tempfile.mkdtemp()
    cli("pcb", "export", "pdf", "--mode-multipage", "--include-border-title",
        "-l", "F.Cu,B.Cu,F.Silkscreen,F.Fab,B.Silkscreen",
        "--cl", "Edge.Cuts", "-o", os.path.join(tmp, "board.pdf"), PCB)
    shutil.move(os.path.join(tmp, "board.pdf"), os.path.join(DOCS, "board.pdf"))
    shutil.rmtree(tmp)
    for side, extra in (("top", []), ("bottom", [])):
        cli("pcb", "render", "--side", side, "--quality", "high", "--width", "1400", "--height", "1050",
            "--background", "opaque", *extra, "-o", os.path.join(DOCS, f"render-{side}.png"), PCB)
    cli("pcb", "render", "--side", "top", "--quality", "high", "--width", "1400", "--height", "1050",
        "--background", "opaque", "--rotate", "-40,0,-25", "--perspective", "--zoom", "0.9",
        "-o", os.path.join(DOCS, "render-iso.png"), PCB)


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        generate()
        check()
        gerbers()
        bom()
        cpl()
        docs()
        print("done")
