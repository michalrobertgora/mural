# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = [
#   "cadquery-ocp==7.7.2",
#   "numpy<2",
#   "matplotlib",
# ]
# ///
"""Generate Mural enclosure parts that fit the Makerbase MKS DLC32 MAX controller.

Reads the printed parts straight from the upstream STEP (exact B-rep), then:
  * STRETCHES the bottom and the cover along the wall-vertical axis (+z) by STRETCH_DZ at a
    featureless plane STRETCH_Z0. Everything above the plane (top corner posts, top wall) moves up;
    the gap is filled by extruding the cut cross-section. All upstream features are preserved.
  * Removes the original controller's 4 standoffs, trims the old port-panel block and fills its
    USB-C / slot openings (the DLC32 MAX has no ports on that side).
  * No USB-C PD trigger: a 12-24 V supply plugs straight into the board's DC jack. The cover's
    top-wall slot that held the PD clamp (with the USB-C hole) is filled with the plain wall profile.
  * Adds 4 heat-set-insert bosses (same dimensions as upstream's) on the DLC32 MAX 92 x 62 mm
    hole pattern, and cuts +x-wall openings for the DC barrel plug + USB-B and the microSD slot.
  * Builds an envelope model of the DLC32 MAX (PCB, stepstick drivers + heatsinks, connectors,
    cable keep-outs) and checks it for interference against the new parts and every other
    component of the upstream assembly (servo, OLED, screen holder, ...), including the OLED's
    wire run from the board's J17 header.
  * Exports STLs + preview renders + a text report into cad/out/.

Run:  uv run cad/enclosure.py            (first run parses the 40 MB STEP, ~2 min; then cached)

Coordinates (upstream STEP frame): x = across the bot (pen centre at x=45), y = height away from the
wall (bottom plate top at y=-3), z = vertical on the wall (+z = up, towards the belt pins).
Seen from the front (facing the bot on the wall, looking along -y), +x points to the viewer's LEFT.

Board placement: the DLC32 MAX lies flat, component side up (towards +y), 100 mm side along z.
Board coords (u, v) are the Makerbase KiCad top-side plot ("MKS DLC32 MAX V1.0_002 TOP.pdf" in
hardware.rar of github.com/makerbase-mks/MKS-DLC32): u to the right along the 100 mm edge from the
spindle/laser-terminal edge, v downwards from the motor-connector edge to the DC/USB/SD/RJ11 edge.
Mapping (a proper rotation, NOT a mirror -- check: u x (-v) must equal +y):
    x = BOARD_X0 + v,   z = BOARD_Z0 + BOARD_L - u
-> motor-connector edge at the -x side (viewer's right), DC/USB-B/SD/RJ11 edge at the +x wall
   (viewer's left), spindle/laser terminals at the top, ESP32 module at the bottom.
-> drivers go in the Y and Z sockets (the firmware's choice; A would use the ESP32-S3 native-USB
   pins GPIO19/20).
-> OLED: 4-wire lead from J17 (5V, GND, TX=GPIO17=SDA, RX=GPIO18=SCL; same UART1 lines as the RJ11
   port) to the OLED's pin header, under the screen holder.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

import numpy as np
from OCP.BRep import BRep_Builder
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.BRepTools import BRepTools
from OCP.Bnd import Bnd_Box
from OCP.GeomAbs import GeomAbs_Plane
from OCP.GProp import GProp_GProps
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.StlAPI import StlAPI_Writer
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Shape
from OCP.TopTools import TopTools_ListOfShape
from OCP.BRep import BRep_Tool
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
STEP_PATH = os.path.join(REPO, "STLs", "fluidnc", "Mural v2 fluidnc.step")
CACHE = os.path.join(HERE, ".cache")
OUT = os.path.join(HERE, "out")

# ----------------------------------------------------------------------------------------------
# Parameters (all mm). Change here, re-run.
# ----------------------------------------------------------------------------------------------
STRETCH_Z0 = -25.0     # cut plane: prismatic region of both parts (between PD clamp and port panel)
STRETCH_DZ = 30.0      # how much longer the bay gets; top corner posts clear the board corners

# Upstream USB-C PD trigger parts, not used (identified by bbox min corner, +-0.3 mm): PD clamp,
# its plate, the PD board. The clamp sat in a slot through the cover's top wall (x33-57.5) and a
# pocket in the front wall's inside; both are filled by extruding the cover's plain wall profile
# at x=PD_FILL_X[0] across to PD_FILL_X[1], for z above the stretch region.
UNUSED_UPSTREAM = [(27.8, 20.3, -22.3), (35.0, 25.7, -20.1), (27.8, 19.4, 2.5)]
PD_FILL_X = (26.5, 63.5)   # just outside the clamp's x27.8-62.2

BOARD_L, BOARD_W, BOARD_T = 100.0, 70.0, 1.6   # MKS DLC32 MAX (manual: 100 x 70, holes 92 x 62)
HOLE_INSET = 4.0
BOARD_X0 = 10.0        # v=0 (motor-connector) edge; centred on the pen axis x=45, between corner posts
BOARD_Z0 = -67.5       # bottom (u=100, ESP32) edge; 1.8 mm above the servo body (top at z=-69.3)
PLATE_TOP_Y = -3.0     # bottom plate top surface
BOSS_TOP_Y = 0.0       # upstream boss height (3 mm); PCB underside sits here
BOSS_D, INSERT_D, INSERT_BOTTOM_Y = 7.0, 4.2, -5.4   # identical to upstream bosses (M3 heat-set)

OLD_STANDOFFS = [(13.0, -65.5), (13.0, -1.5), (67.0, -65.5), (67.0, -1.5)]  # upstream controller
# Upstream port panel of the bottom part (recessed into the -x side): x6.71-9.71, z-63.5..-30.4,
# up to y9.84, with the old controller's USB-C slot (z-42..-34) and a second slot (z-60..-45).
# Filled solid: nothing on the DLC32 MAX's motor-connector edge needs an opening.
OLD_PORT_PANEL_FILL = (6.72, PLATE_TOP_Y, -62.5, 9.83, -31.5)   # x0, y0, z0, y1, z1 (x1 = footprint)

WALL_X = (88.5, 93.0)              # cut range through the +x wall (inner face x=89, outer 92)
COVER_TOP_OUTER_Y = 30.3           # upstream cover top: inner face y=27.3, outer y=30.3 (3 mm)
# Openings in the +x wall, as (u0, u1, top y). Open at the cover's bottom edge: they print cleanly and
# let the cover drop over plugged cables. Plug bodies are bigger than the receptacles: a barrel plug
# is ~11 mm round, a USB-B overmold ~16 x 14 mm.
WALL_OPENINGS = {
    "DC jack + USB-B": (13.0, 45.0, 17.0),   # J1 u15.2-25.2, J8 u29.8-41.8; plugs <= 15.6 above PCB
    "microSD": (53.6, 70.4, 6.5),            # SD1 u54.6-69.4, card face ~1.6-3.6 above PCB
}

CLEARANCE_MIN = 0.5    # required gap between envelope and any part
FOOTPRINT_MARGIN = 0.8  # cleared space around the PCB outline

# Envelope model of the board, in board coords: (u0, u1, v0, v1, h0, h1) with h measured from the
# PCB top surface. u/v are the silkscreen outlines from the Makerbase KiCad top plot (exact, from
# the vector PDF); heights are datasheet values or calipers where noted.
DRIVER_SOCKETS_U = {"X": 16.21, "Y": 32.30, "Z": 48.39, "A": 64.60}   # module centres along u
USED_SOCKETS = ("Y", "Z")
HEATSINK_TOP_ABOVE_PCB_BOTTOM = 28.0   # caliper: PCB underside -> top of installed driver heatsink
STEPSTICK = dict(w=15.24, v0=8.51, v1=28.83, socket_h=8.5, pcb_t=1.6,
                 heatsink_w=15.5)       # finned heatsink covers the whole module (photo)
STEPSTICK["heatsink_h"] = (HEATSINK_TOP_ABOVE_PCB_BOTTOM - BOARD_T
                           - STEPSTICK["socket_h"] - STEPSTICK["pcb_t"])
# Pocket in the cover's underside above the used drivers (the cover top is 3 mm thick; the heatsinks
# reach 0.7 mm into it). Keeps CLEARANCE_MIN + this margin above the heatsinks.
HEATSINK_POCKET_MARGIN = 0.3
COVER_MIN_TOP_WALL = 1.2

ENVELOPE_BLOCKS = {
    "low components (blanket)": (1, 99, 1, 69, 0, 5.5),
    "electrolytic caps C5/C13/C21 + L2": (8, 46, 33, 52, 0, 11.0),
    # DC/USB/SD/RJ11 edge (v=70)
    "F1 blade fuse (caliper: 20 mm tall)": (8.7, 14.7, 54.2, 70.2, 0, 20.0),
    "DC jack J1": (15.24, 25.23, 58.59, 71.59, 0, 11.0),
    "USB-B J8": (29.80, 41.83, 56.13, 72.47, 0, 11.0),
    "microSD SD1": (54.61, 69.43, 58.72, 72.01, 0, 3.0),
    "J17 header beside RJ11": (72.39, 78.44, 57.15, 69.85, 0, 10.0),   # height est.
    "RJ11 screen J19": (80.01, 90.21, 58.97, 71.97, 0, 16.0),
    "J2 reset button": (92.33, 99.95, 57.40, 62.19, 0, 6.0),
    # External WiFi antenna (ESP32-S3-WROOM-1U, u.FL at the far end of U1, about u99 v51). Rough,
    # from the photo: ~42 mm coax pigtail + ~60 x 5 mm stick, taped flat to the cover ceiling along u
    # on the DC/USB/SD side, clear of the OLED window frame; 0.6 mm gap = the tape.
    "WiFi antenna stick (taped under cover top)": (32.0, 95.0, 59.0, 65.5, 19.6, 25.1),
    # spindle/laser edge (u=0)
    "J13 VIN": (1.99, 8.25, 11.13, 19.01, 0, 10.0),
    "J4 laser TTL XH2.54-3P": (1.99, 8.25, 19.13, 29.29, 0, 8.0),
    "J5 laser 2 MR30": (2.67, 7.96, 32.26, 39.71, 0, 10.0),
    "J7 spindle screw terminal": (2.71, 11.18, 42.21, 53.21, 0, 12.0),
    "J3 switch": (0.17, 7.11, 53.47, 61.55, 0, 8.0),
    # motor-connector edge (v=0)
    "motor/air/beeper XH headers J27-J18": (8.13, 92.12, 1.65, 7.70, 0, 8.0),
    # endstop/door/flame/probe headers J9-J12, J20-J22 and the Q5 MOSFET
    "endstop/door/probe headers": (72.73, 99.91, 9.99, 32.64, 0, 8.0),
    "ESP32-S3 module U1": (80.48, 99.70, 36.45, 54.44, 0, 4.0),
    # cable keep-outs (plugs + bend room)
    "Y1 motor cable (J29)": (21.12, 33.82, 1.65, 7.70, 8.0, 17.0),
    "Z motor cable (J30)": (47.03, 59.73, 1.65, 7.70, 8.0, 17.0),
    "servo signal plug (laser TTL, J4)": (1.99, 8.25, 19.13, 29.29, 8.0, 18.0),
    "servo 5V plug (A- endstop header J12)": (93.56, 99.91, 22.48, 32.64, 8.0, 17.0),
    # OLED lead: XH2.54-4P plug on J17, wires up to y~19.6, then across under the screen holder to
    # the OLED's pin header (x27.4-29.9, z-56.9..-46.8); the last bit is the "OLED wiring" part.
    "OLED plug on J17": (72.39, 78.44, 57.15, 69.85, 10.0, 18.0),
    # plugs that pass through the +x wall openings (must clear the cover)
    "barrel plug from 12-24 V supply": (14.7, 25.7, 71.59, 82.0, 0.5, 11.5),
    "USB-B plug (flashing)": (27.8, 43.8, 72.47, 82.0, -1.0, 13.0),
}

# OLED lead's run from the J17 plug to the OLED header, in enclosure coords (x0, y0, z0, x1, y1, z1):
# 4 thin wires between the board's tallest parts there (endstop headers, y<=9.6) and the screen
# holder (y>=21.8).
OLED_LEAD_RUN = (31.1, 14.0, -48.0, 70.0, 19.0, -44.0)

# Anything inside the original controller's volume is dropped (replaced by the DLC32 MAX).
ORIGINAL_CONTROLLER_BOX = (8.0, -2.0, -75.0, 81.0, 12.5, 2.0)


# ----------------------------------------------------------------------------------------------
# OCP helpers
# ----------------------------------------------------------------------------------------------
def box(x0, y0, z0, x1, y1, z1) -> TopoDS_Shape:
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def ycyl(x, z, r, y0, y1) -> TopoDS_Shape:
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y0, z), gp_Dir(0, 1, 0)), r, y1 - y0).Shape()


def translate(s, dx=0.0, dy=0.0, dz=0.0) -> TopoDS_Shape:
    t = gp_Trsf()
    t.SetTranslation(gp_Vec(dx, dy, dz))
    return BRepBuilderAPI_Transform(s, t, True).Shape()


def _bool(op, a, b):
    o = op(a, b)
    o.SetFuzzyValue(1e-5)
    o.Build()
    if not o.IsDone():
        raise RuntimeError(f"{op.__name__} failed")
    return o.Shape()


def common(a, b):
    return _bool(BRepAlgoAPI_Common, a, b)


def cut(a, b):
    return _bool(BRepAlgoAPI_Cut, a, b)


def fuse_many(shapes):
    args, tools = TopTools_ListOfShape(), TopTools_ListOfShape()
    args.Append(shapes[0])
    for s in shapes[1:]:
        tools.Append(s)
    f = BRepAlgoAPI_Fuse()
    f.SetArguments(args)
    f.SetTools(tools)
    f.SetFuzzyValue(1e-5)
    f.Build()
    if not f.IsDone():
        raise RuntimeError("fuse failed")
    return unify(f.Shape())


def unify(s):
    u = ShapeUpgrade_UnifySameDomain(s, True, True, False)
    u.Build()
    return u.Shape()


def compound(shapes):
    c = TopoDS_Compound()
    b = BRep_Builder()
    b.MakeCompound(c)
    for s in shapes:
        b.Add(c, s)
    return c


def bbox(s):
    b = Bnd_Box()
    BRepBndLib.Add_s(s, b)
    return b.Get()


def volume(s):
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, p)
    return p.Mass()


def solids(s):
    ex = TopExp_Explorer(s, TopAbs_SOLID)
    while ex.More():
        yield ex.Current()
        ex.Next()


def write_stl(s, path, deflection=0.05):
    BRepMesh_IncrementalMesh(s, deflection, False, 0.3, True)
    w = StlAPI_Writer()
    w.ASCIIMode = False
    if not w.Write(s, path):
        raise RuntimeError(f"STL write failed: {path}")


def mesh_triangles(s, deflection=0.2):
    """Return (n,3,3) triangle array of a shape."""
    BRepMesh_IncrementalMesh(s, deflection, False, 0.5, True)
    tris = []
    ex = TopExp_Explorer(s, TopAbs_FACE)
    while ex.More():
        face = TopoDS.Face_s(ex.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is not None:
            trsf = loc.Transformation()
            nodes = [tri.Node(i).Transformed(trsf) for i in range(1, tri.NbNodes() + 1)]
            pts = np.array([[p.X(), p.Y(), p.Z()] for p in nodes])
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                tris.append(pts[[a - 1, b - 1, c - 1]])
        ex.Next()
    return np.array(tris) if tris else np.zeros((0, 3, 3))


# ----------------------------------------------------------------------------------------------
# Source geometry
# ----------------------------------------------------------------------------------------------
def _matches(bb, size, tol=0.5):
    x0, y0, z0, x1, y1, z1 = bb
    return all(abs(a - b) < tol for a, b in zip((x1 - x0, y1 - y0, z1 - z0), size))


def load_sources():
    os.makedirs(CACHE, exist_ok=True)
    paths = {k: os.path.join(CACHE, f"{k}.brep") for k in ("bottom", "cover", "others")}
    if not all(os.path.exists(p) for p in paths.values()):
        print("Parsing upstream STEP (one-off, ~2 min)...")
        r = STEPControl_Reader()
        if r.ReadFile(STEP_PATH) != 1:
            raise SystemExit(f"cannot read {STEP_PATH}")
        r.TransferRoots()
        bottom = cover = None
        others = []
        for s in solids(r.OneShape()):
            bb = bbox(s)
            if bottom is None and _matches(bb, (170.0, 36.3, 145.7)):
                bottom = s
            elif cover is None and _matches(bb, (103.8, 33.3, 112.2)):
                cover = s
            else:
                others.append(s)
        if bottom is None or cover is None:
            raise SystemExit("could not identify bottom/cover solids in STEP")
        BRepTools.Write_s(bottom, paths["bottom"])
        BRepTools.Write_s(cover, paths["cover"])
        BRepTools.Write_s(compound(others), paths["others"])
    out = {}
    for k, p in paths.items():
        s = TopoDS_Shape()
        BRepTools.Read_s(s, p, BRep_Builder())
        out[k] = s
    return out["bottom"], out["cover"], list(solids(out["others"]))


# ----------------------------------------------------------------------------------------------
# Operations
# ----------------------------------------------------------------------------------------------
BIG = 1000.0


def stretch_z(shape, z0, dz):
    """Split at plane z=z0, move the upper part by dz, fill the gap with the extruded section."""
    lower = common(shape, box(-BIG, -BIG, -BIG, BIG, BIG, z0))
    upper = common(shape, box(-BIG, -BIG, z0, BIG, BIG, BIG))
    prisms = []
    ex = TopExp_Explorer(lower, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        a = BRepAdaptor_Surface(f)
        if a.GetType() == GeomAbs_Plane:
            n = a.Plane().Axis().Direction()
            fb = bbox(f)
            if abs(abs(n.Z()) - 1) < 1e-6 and abs(fb[2] - z0) < 1e-4 and abs(fb[5] - z0) < 1e-4:
                prisms.append(BRepPrimAPI_MakePrism(f, gp_Vec(0, 0, dz)).Shape())
        ex.Next()
    if not prisms:
        raise RuntimeError("stretch: no section faces found at z0")
    return fuse_many([lower, translate(upper, dz=dz)] + prisms)


def extrude_profile_x(shape, x0, x1, z_min):
    """Solid made by sweeping shape's cross-section at plane x=x0 (only z >= z_min) to x=x1."""
    part = common(shape, box(x0, -BIG, z_min, x0 + 1.0, BIG, BIG))
    prisms = []
    ex = TopExp_Explorer(part, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        a = BRepAdaptor_Surface(f)
        if a.GetType() == GeomAbs_Plane:
            n = a.Plane().Axis().Direction()
            fb = bbox(f)
            if abs(abs(n.X()) - 1) < 1e-6 and abs(fb[0] - x0) < 1e-4 and abs(fb[3] - x0) < 1e-4:
                prisms.append(BRepPrimAPI_MakePrism(f, gp_Vec(x1 - x0, 0, 0)).Shape())
        ex.Next()
    if not prisms:
        raise RuntimeError("extrude_profile_x: no section faces found")
    return prisms


def board_to_xyz(u, v):
    """Board (u, v) -> enclosure (x, z). A rotation, not a reflection: see the module docstring."""
    return BOARD_X0 + v, BOARD_Z0 + BOARD_L - u


def _handedness_ok():
    # board +u and -v (the plot's "right" and "up") seen from +y must form a right-handed pair
    x0, z0 = board_to_xyz(0, 0)
    xu, zu = board_to_xyz(1, 0)
    xv, zv = board_to_xyz(0, -1)
    du = np.array([xu - x0, 0, zu - z0])
    dv = np.array([xv - x0, 0, zv - z0])
    return np.cross(du, dv)[1] > 0


assert _handedness_ok(), "board_to_xyz mirrors the board"


def board_holes():
    return [board_to_xyz(u, v) for u in (HOLE_INSET, BOARD_L - HOLE_INSET)
            for v in (HOLE_INSET, BOARD_W - HOLE_INSET)]


PCB_TOP_Y = BOSS_TOP_Y + BOARD_T


def block_uvh(u0, u1, v0, v1, h0, h1):
    x0, z0 = board_to_xyz(u0, v0)
    x1, z1 = board_to_xyz(u1, v1)
    return box(min(x0, x1), PCB_TOP_Y + h0, min(z0, z1), max(x0, x1), PCB_TOP_Y + h1, max(z0, z1))


def make_envelope():
    parts = {}
    pcb = block_uvh(0, BOARD_L, 0, BOARD_W, -BOARD_T, 0)
    under = box(BOARD_X0, PLATE_TOP_Y + 0.5, BOARD_Z0, BOARD_X0 + BOARD_W, BOSS_TOP_Y, BOARD_Z0 + BOARD_L)
    for x, z in board_holes():   # bosses live here
        # PCBs keep a component-free ring around mounting holes (~8 mm dia); boss is 7 mm
        hole = ycyl(x, z, BOSS_D / 2 + CLEARANCE_MIN + 0.1, -BIG, BIG)
        pcb = cut(pcb, ycyl(x, z, 1.6, -BIG, BIG))
        under = cut(under, hole)
    parts["PCB"] = pcb
    parts["through-hole pins under PCB"] = under
    parts["OLED lead run (J17 -> OLED header)"] = box(*OLED_LEAD_RUN)
    for name, (u0, u1, v0, v1, h0, h1) in ENVELOPE_BLOCKS.items():
        parts[name] = block_uvh(u0, u1, v0, v1, h0, h1)
    st = STEPSTICK
    for sock, uc in DRIVER_SOCKETS_U.items():
        top = st["socket_h"] + st["pcb_t"] if sock in USED_SOCKETS else st["socket_h"]
        parts[f"{sock} socket{' + TMC2209' if sock in USED_SOCKETS else ' (empty)'}"] = block_uvh(
            uc - st["w"] / 2, uc + st["w"] / 2, st["v0"], st["v1"], 0, top)
        if sock in USED_SOCKETS:
            parts[f"{sock} heatsink"] = block_uvh(uc - st["heatsink_w"] / 2, uc + st["heatsink_w"] / 2,
                                                  st["v0"], st["v1"], top, top + st["heatsink_h"])
    return parts


def modify_bottom(bottom):
    b = stretch_z(bottom, STRETCH_Z0, STRETCH_DZ)
    # 1) clear everything above the plate within the new board footprint (+margin): the original
    #    controller's standoffs and edge supports, and the inner end of the old left port block
    m = FOOTPRINT_MARGIN
    b = cut(b, box(BOARD_X0 - m, PLATE_TOP_Y, BOARD_Z0 - m, BOARD_X0 + BOARD_W + m, 25,
                   BOARD_Z0 + BOARD_L + m))
    # 2) fill the old standoffs' insert holes back up to the plate surface
    for x, z in OLD_STANDOFFS:
        zz = z + (STRETCH_DZ if z > STRETCH_Z0 else 0)
        b = fuse_many([b, ycyl(x, zz, INSERT_D / 2 + 0.3, INSERT_BOTTOM_Y - 0.5, PLATE_TOP_Y)])
    # 2b) fill the old port panel's USB-C and slot openings (what's left of the panel after step 1)
    px0, py0, pz0, py1, pz1 = OLD_PORT_PANEL_FILL
    b = fuse_many([b, box(px0, py0, pz0, BOARD_X0 - m, py1, pz1)])
    # 3) new bosses with heat-set insert holes (upstream dimensions)
    for x, z in board_holes():
        b = fuse_many([b, ycyl(x, z, BOSS_D / 2, PLATE_TOP_Y - 0.5, BOSS_TOP_Y)])
        b = cut(b, ycyl(x, z, INSERT_D / 2, INSERT_BOTTOM_Y, BOSS_TOP_Y + 1))
    return b


def modify_cover(cover):
    c = stretch_z(cover, STRETCH_Z0, STRETCH_DZ)
    # no PD trigger: fill the clamp's slot in the top wall and its pocket in the front wall with the
    # plain wall profile next to it (keeps the outer chamfers; before any cut below)
    c = fuse_many([c] + extrude_profile_x(c, PD_FILL_X[0], PD_FILL_X[1], STRETCH_Z0 + STRETCH_DZ))
    # trim the inner face of the ledge above the old left port panel (beside the motor connectors)
    m = FOOTPRINT_MARGIN
    c = cut(c, box(BOARD_X0 - m, PLATE_TOP_Y, -64.5, BOARD_X0 + 2, 25, -29.5))
    # +x-wall openings (open at the bottom edge: print cleanly, cover drops over plugged cables)
    for u0, u1, top in WALL_OPENINGS.values():
        _, z0 = board_to_xyz(u0, 0)
        _, z1 = board_to_xyz(u1, 0)
        c = cut(c, box(WALL_X[0], PLATE_TOP_Y - 1, min(z0, z1), WALL_X[1], top, max(z0, z1)))
    # pocket in the top's underside over the used drivers' heatsinks (invisible from outside)
    st = STEPSTICK
    pocket_top = (BOSS_TOP_Y + HEATSINK_TOP_ABOVE_PCB_BOTTOM + CLEARANCE_MIN + HEATSINK_POCKET_MARGIN)
    if pocket_top > COVER_TOP_OUTER_Y - COVER_MIN_TOP_WALL:
        sys.exit(f"heatsinks too tall: pocket would leave < {COVER_MIN_TOP_WALL} mm of cover top")
    for sock in USED_SOCKETS:
        uc = DRIVER_SOCKETS_U[sock]
        m = CLEARANCE_MIN + HEATSINK_POCKET_MARGIN
        x0, z0 = board_to_xyz(uc - st["heatsink_w"] / 2 - m, st["v0"] - m)
        x1, z1 = board_to_xyz(uc + st["heatsink_w"] / 2 + m, st["v1"] + m)
        c = cut(c, box(min(x0, x1), PCB_TOP_Y + 20.0, min(z0, z1), max(x0, x1), pocket_top, max(z0, z1)))
    return c


def place_others(others):
    """Upstream components to clear, moved like the part they're mounted on."""
    keep = []
    X0, Y0, Z0, X1, Y1, Z1 = ORIGINAL_CONTROLLER_BOX
    for s in others:
        x0, y0, z0, x1, y1, z1 = bbox(s)
        if x0 >= X0 and y0 >= Y0 and z0 >= Z0 and x1 <= X1 and y1 <= Y1 and z1 <= Z1:
            continue  # original controller board: replaced
        if any(all(abs(a - b) < 0.3 for a, b in zip((x0, y0, z0), m)) for m in UNUSED_UPSTREAM):
            continue  # PD trigger parts: not used
        if x1 < -5 or x0 > 95 or y0 > 32 or z1 < -80 or z0 > 13:
            continue  # not near the board bay
        if z0 > STRETCH_Z0:
            s = translate(s, dz=STRETCH_DZ)
        keep.append(s)
    # OLED wiring: soldered or right-angle leads off the OLED's downward pin header
    # (header at x27.4-29.9, z-56.9..-46.8, bottom y15.8). Straight dupont housings don't fit.
    keep.append(box(27.0, 12.0, -57.5, 30.5, 16.0, -46.3))
    return keep


# ----------------------------------------------------------------------------------------------
# Checks + renders
# ----------------------------------------------------------------------------------------------
@dataclass
class Clash:
    env: str
    other: str
    overlap_mm3: float
    gap_mm: float
    where: str


# Intentional contacts (e.g. the PCB resting on its bosses): (envelope name, target name).
ALLOWED_CONTACT = {("PCB", "bottom (new)")}


def check(envelope, targets):
    clashes = []
    for ename, eshape in envelope.items():
        eb = bbox(eshape)
        for tname, tshape in targets.items():
            tb = bbox(tshape)
            if any(eb[i] > tb[i + 3] + CLEARANCE_MIN or tb[i] > eb[i + 3] + CLEARANCE_MIN for i in range(3)):
                continue
            inter = common(eshape, tshape)
            ov = volume(inter)
            d = BRepExtrema_DistShapeShape(eshape, tshape)
            gap = d.Value() if d.IsDone() else float("nan")
            if (ename, tname) in ALLOWED_CONTACT and ov < 1e-3:
                continue
            if ov > 1e-3 or gap < CLEARANCE_MIN:
                if ov > 1e-3:
                    ib = bbox(inter)
                    where = "overlap x[%.1f,%.1f] y[%.1f,%.1f] z[%.1f,%.1f]" % (
                        ib[0], ib[3], ib[1], ib[4], ib[2], ib[5])
                else:
                    p1, p2 = d.PointOnShape1(1), d.PointOnShape2(1)
                    where = "closest env(%.1f,%.1f,%.1f) part(%.1f,%.1f,%.1f)" % (
                        p1.X(), p1.Y(), p1.Z(), p2.X(), p2.Y(), p2.Z())
                clashes.append(Clash(ename, tname, ov, gap, where))
    return clashes


_X, _Y, _Z = np.eye(3)
# Views as (screen right, screen up, towards the viewer). All are right-handed (right x up = towards
# viewer), so nothing is shown mirrored: what you see is what you'd see standing there.
VIEWS = {
    "front": (-_X, _Z, _Y),        # facing the bot on the wall
    "side_+x": (_Y, _Z, _X),       # looking at the +x wall (DC/USB/SD side, viewer's left)
    "side_-x": (-_Y, _Z, -_X),     # looking at the -x wall (motor-connector side, viewer's right)
}


def _iso(towards_viewer, up=(0, 0, 1.0)):
    d = np.asarray(towards_viewer, float); d /= np.linalg.norm(d)
    r = np.cross(np.asarray(up, float), d); r /= np.linalg.norm(r)
    return r, np.cross(d, r), d


VIEWS["iso_+x"] = _iso((0.6, 0.75, 0.45))     # from front, +x side, above
VIEWS["iso_-x"] = _iso((-0.6, 0.75, 0.45))    # from front, -x side, above


def render(shapes_colors, path, view, title, labels=()):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection

    ax_r, ax_u, ax_d = VIEWS[view]
    light = ax_d * 0.6 + ax_u * 0.5 + ax_r * 0.3
    light /= np.linalg.norm(light)
    polys, cols, depth = [], [], []
    for shape, rgb, alpha in shapes_colors:
        t = mesh_triangles(shape)
        if not len(t):
            continue
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.35 + 0.65 * np.abs(n @ light)
        polys.append(np.stack([t @ ax_r, t @ ax_u], axis=-1))
        c = np.clip(np.outer(shade, rgb), 0, 1)
        cols.append(np.c_[c, np.full(len(c), alpha)])
        depth.append((t @ ax_d).mean(1))
    P, C, D = np.concatenate(polys), np.concatenate(cols), np.concatenate(depth)
    o = np.argsort(D)
    fig, ax = plt.subplots(figsize=(11, 10), dpi=100)
    ax.add_collection(PolyCollection(P[o], facecolors=C[o], edgecolors="none"))
    for p, text in labels:
        p = np.asarray(p, float)
        ax.annotate(text, (p @ ax_r, p @ ax_u), fontsize=6.5, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    ax.autoscale()
    ax.set_aspect("equal")
    ax.set_title(title)
    ax.axis("off")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ----------------------------------------------------------------------------------------------
def main():
    os.makedirs(OUT, exist_ok=True)
    bottom, cover, others = load_sources()
    print("Stretching + modifying bottom...")
    new_bottom = modify_bottom(bottom)
    print("Stretching + modifying cover...")
    new_cover = modify_cover(cover)
    print("Placing upstream components + building board envelope...")
    comps = place_others(others)
    env = make_envelope()

    targets = {"bottom (new)": new_bottom, "cover (new)": new_cover}
    for i, s in enumerate(comps):
        x0, y0, z0, x1, y1, z1 = bbox(s)
        targets[f"component#{i} x[{x0:.0f},{x1:.0f}] y[{y0:.0f},{y1:.0f}] z[{z0:.0f},{z1:.0f}]"] = s
    print(f"Checking {len(env)} envelope blocks against {len(targets)} parts...")
    clashes = check(env, targets)

    write_stl(new_bottom, os.path.join(OUT, "bottom_dlc32max.stl"))
    write_stl(new_cover, os.path.join(OUT, "cover_dlc32max.stl"))
    env_all = compound(list(env.values()))
    write_stl(env_all, os.path.join(OUT, "dlc32max_envelope.stl"), 0.2)

    grey, blue, green, orange = (0.85, 0.85, 0.85), (0.45, 0.6, 0.95), (0.3, 0.75, 0.35), (0.95, 0.6, 0.25)
    comp_all = compound(comps)
    labels = []
    for name, (u0, u1, v0, v1, h0, h1) in ENVELOPE_BLOCKS.items():
        if "blanket" in name or "cable" in name or "plug" in name or "antenna" in name:
            continue
        x, z = board_to_xyz((u0 + u1) / 2, (v0 + v1) / 2)
        labels.append(((x, PCB_TOP_Y + h1, z), name.split(" (")[0]))
    for sock, uc in DRIVER_SOCKETS_U.items():
        x, z = board_to_xyz(uc, (STEPSTICK["v0"] + STEPSTICK["v1"]) / 2)
        labels.append(((x, PCB_TOP_Y + 30, z), f"{sock} driver" if sock in USED_SOCKETS else f"{sock} (empty)"))
    render([(new_bottom, grey, 1), (env_all, green, 1), (comp_all, orange, 1)],
           os.path.join(OUT, "preview_front_no_cover.png"), "front",
           "Front view, no cover: bottom + DLC32 MAX envelope (green) + upstream parts (orange)", labels)
    render([(new_bottom, grey, 1), (env_all, green, 1), (comp_all, orange, 1)],
           os.path.join(OUT, "preview_iso_no_cover.png"), "iso_+x", "Bottom + DLC32 MAX envelope, iso")
    render([(new_bottom, grey, 1), (new_cover, blue, 0.55), (env_all, green, 1)],
           os.path.join(OUT, "preview_iso_with_cover.png"), "iso_+x", "With cover (translucent)")
    render([(new_cover, blue, 1), (new_bottom, grey, 1), (env_all, green, 1)],
           os.path.join(OUT, "preview_side_dc_usb_sd.png"), "side_+x",
           "+x wall (viewer's left): DC + USB-B and microSD openings")
    render([(new_cover, blue, 1), (new_bottom, grey, 1)],
           os.path.join(OUT, "preview_side_motor.png"), "side_-x",
           "-x wall (viewer's right): old port panel filled")

    eb = bbox(new_bottom); cb = bbox(new_cover)
    lines = [
        "MKS DLC32 MAX enclosure report",
        f"stretch: +{STRETCH_DZ} mm at z={STRETCH_Z0}",
        f"bottom bbox size: {eb[3]-eb[0]:.1f} x {eb[4]-eb[1]:.1f} x {eb[5]-eb[2]:.1f} mm, volume {volume(new_bottom)/1000:.1f} cm3 (upstream {volume(bottom)/1000:.1f})",
        f"cover  bbox size: {cb[3]-cb[0]:.1f} x {cb[4]-cb[1]:.1f} x {cb[5]-cb[2]:.1f} mm, volume {volume(new_cover)/1000:.1f} cm3 (upstream {volume(cover)/1000:.1f})",
        f"board holes (x,z): {[(round(x,1), round(z,1)) for x, z in board_holes()]}",
        f"drivers in sockets: {', '.join(USED_SOCKETS)}",
    ]
    for name, (u0, u1, top) in WALL_OPENINGS.items():
        _, z0 = board_to_xyz(u0, 0)
        _, z1 = board_to_xyz(u1, 0)
        lines.append(f"+x wall opening '{name}': z {min(z0, z1):.1f}..{max(z0, z1):.1f}, "
                     f"y {PLATE_TOP_Y:.1f}..{top:.1f} (open at the cover's bottom edge)")
    for sock in USED_SOCKETS:
        uc = DRIVER_SOCKETS_U[sock]
        x0, z0 = board_to_xyz(uc - STEPSTICK["w"] / 2, STEPSTICK["v0"])
        x1, z1 = board_to_xyz(uc + STEPSTICK["w"] / 2, STEPSTICK["v1"])
        lines.append(f"{sock} driver module: x {min(x0, x1):.1f}..{max(x0, x1):.1f}, "
                     f"z {min(z0, z1):.1f}..{max(z0, z1):.1f}")
    lines += [f"clearance required: {CLEARANCE_MIN} mm", ""]
    if clashes:
        lines.append(f"FAIL: {len(clashes)} clash(es)")
        for c in clashes:
            lines.append(f"  {c.env:38s} vs {c.other:55s} overlap={c.overlap_mm3:8.2f} mm3 "
                         f"gap={c.gap_mm:.2f} mm  {c.where}")
    else:
        lines.append("PASS: no interference, all clearances >= %.1f mm" % CLEARANCE_MIN)
    report = "\n".join(lines)
    with open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print(report)
    return 1 if clashes else 0


if __name__ == "__main__":
    sys.exit(main())
