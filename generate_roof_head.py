#!/usr/bin/env python3
"""Roof-cleaning head for the end of a long PVC pole: draft 2 (Bambu H2S target).

Run inside FreeCAD via the runner:
    /home/uge/.local/bin/freecadcmd /home/uge/Development/roof-cleaner-claude/build.py

Frame: the roof surface is Z = 0, +Y points UP the slope, X runs across the
roof.  The pole lies roughly parallel to the roof and arrives from -Y.

Printed parts (quantity)
  Tray (1)            plenum floor/walls, jet bar, axle lugs, rake rails
  Lid (1)             plenum top + swept elbow + PVC socket + gusset
  Wheel (4)           rounded tread, runs on a printed axle
  Axle (4)            hex shank keyed into a lug, journal, retainer groove
  WheelRetainer (4)   snap-on clip in the axle groove (removable)
  AxleLockPin (4)     vertical pin through lug + axle shank (removable)
  RakeSegment (3)     TPU tine comb, slides down a dovetail rail
  RakeLockPin (3)     push-in pin through segment into rail (3 height holes)

All dimensions are millimetres.  Geometry is native FreeCAD primitives driven
by the 'Params' spreadsheet.  Counts (jets, tines, segments) need a re-run.
"""
from pathlib import Path
import json
import math

import FreeCAD as App
import Part
import MeshPart

ROOT = Path(__file__).resolve().parent if '__file__' in globals() else Path('/home/uge/Development/roof-cleaner-claude')
DOC_NAME = 'RoofCleanerHead'
DEVICE_NAME = 'Roof Rat'
NAME_FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
V = App.Vector
R = App.Rotation

PARAMETERS = [
    # --- printer ---------------------------------------------------------
    ('CornerRadius', '3 mm', 'External corner radius: tray, lid plate, lugs, gusset (re-run after changing)'),
    ('EdgeRadius', '1.2 mm', 'Edge radius on rake backbone and tines (re-run after changing)'),
    ('EmbossHeight', '0.8 mm', 'Raised name/logo height on the lid top (re-run after changing)'),
    ('NameHeight', '14 mm', 'Font size of the device name'),
    ('NameMaxWidth', '80 mm', 'Name is scaled down if wider than this'),
    ('LogoWidth', '72 mm', 'Rat logo width'),
    ('BrandOffsetX', '85 mm', 'Name (left) / logo (right) centre distance from the elbow'),
    ('BedX', '320 mm', 'Bambu H2S usable bed X (as specified)'),
    ('BedY', '320 mm', 'Bambu H2S usable bed Y'),
    ('MaxZ', '320 mm', 'Conservative build height'),
    # --- pole / socket / elbow --------------------------------------------
    ('PipeOD', '48.26 mm', '1-1/2 in Sch 40 PVC OD (2 in: 60.33)'),
    ('PipeID', '40.9 mm', '1-1/2 in Sch 40 PVC ID (2 in: 52.5)'),
    ('SocketClearance', '0.5 mm', 'Diametral slip clearance over the pipe'),
    ('SocketWall', '4.5 mm', 'Socket / elbow wall thickness'),
    ('SocketDepth', '55 mm', 'Pipe insertion depth'),
    ('NeckPassage', '10 mm', 'Straight bore from elbow exit to pipe stop shoulder'),
    ('PipeAngle', '0 deg', 'Pole angle to roof (0 = parallel, + = lifts away downhill)'),
    ('BendRadius', '60 mm', 'Elbow centreline radius (~1.5 x pipe ID)'),
    ('BendInletY', '10 mm', 'Elbow vertical tangent point Y (inside plenum)'),
    ('BendInletZ', '51 mm', 'Elbow vertical tangent point Z (inside plenum)'),
    ('PinDiameter', '5.5 mm', 'Cross-bolt hole locking the pipe in the socket'),
    ('PinPosition', '30 mm', 'Cross-bolt distance from the pipe stop shoulder'),
    ('GussetThickness', '8 mm', 'Rib under the socket'),
    ('GussetLength', '45 mm', 'Rib reach behind the rear wall'),
    ('PipeStubLength', '300 mm', 'Visual pipe stub length'),
    # --- plenum ------------------------------------------------------------
    ('BodyWidth', '280 mm', 'Plenum width across the roof'),
    ('BodyDepth', '140 mm', 'Plenum depth along the slope (sized so the lugs fit the wheel spacing)'),
    ('BodyHeight', '48 mm', 'Plenum outside height (tray + lid)'),
    ('RideHeight', '30 mm', 'Plenum underside above roof'),
    ('Wall', '3 mm', 'Floor and rear wall thickness'),
    ('LidThickness', '6 mm', 'Lid plate thickness'),
    ('ElbowFilletRadius', '4 mm', 'Fillet where the elbow meets the lid top (Part::Fillet fails above ~4 mm on this seam; re-run after changing)'),
    ('SideWall', '10 mm', 'Side wall thickness (screw pilots)'),
    ('FrontWall', '8 mm', 'Uphill wall thickness (screw pilots, rails)'),
    ('ScrewClearance', '4.5 mm', 'Lid hole for M4 screw'),
    ('ScrewPilot', '3.3 mm', 'Tray pilot for M4 self-tapping screw'),
    ('ScrewDepth', '14 mm', 'Pilot depth'),
    ('RearBossDiameter', '8 mm', 'Rear screw bosses standing on the jet bar'),
    # --- jets --------------------------------------------------------------
    ('NozzleCount', '14', 'Number of jets (re-run after changing)'),
    ('NozzleDiameter', '10 mm', 'Jet bore diameter'),
    ('NozzleAngle', '30 deg', 'Jet angle below horizontal, aimed downhill'),
    ('NozzleSpan', '240 mm', 'Centre distance between outermost jets'),
    ('JetBarDepth', '16 mm', 'Solid jet bar depth from rear face'),
    ('JetBarHeight', '26 mm', 'Jet bar top above plenum underside'),
    ('JetExitZ', '42 mm', 'Jet axis height at the rear face'),
    # --- optional nozzle inserts (press into a counterbore at each jet exit) --
    ('NozzleSocketDiameter', '14 mm', 'Counterbore at each jet exit'),
    ('NozzleSocketDepth', '10 mm', 'Counterbore depth along the jet axis (seat = shoulder)'),
    ('InsertClearance', '0.3 mm', 'Diametral clearance of the insert shank'),
    ('CrushRibInterference', '0.1 mm', 'Radial interference of the 3 crush ribs'),
    ('NoseLength', '8 mm', 'Insert nose beyond the shank'),
    ('RestrictorBore', '6 mm', 'Restrictor orifice'),
    ('DirectionalBore', '8 mm', 'Deflector bore'),
    ('DeflectAngle', '25 deg', 'Deflector turn (twist insert to aim)'),
    ('DeflectRadius', '16 mm', 'Deflector bend radius'),
    ('DirectionalStraight', '5 mm', 'Straight run before the bend (clears the socket)'),
    ('FanSlotWidth', '2.2 mm', 'Flat-fan slot width'),
    ('FanSlotLength', '11 mm', 'Flat-fan slot length'),
    # --- wheels / axles ----------------------------------------------------
    ('WheelDiameter', '80 mm', 'Wheel outside diameter'),
    ('WheelWidth', '18 mm', 'Wheel width'),
    ('WheelEdgeRadius', '6 mm', 'Tread edge rounding radius'),
    ('WheelBore', '12.4 mm', 'Wheel bore running on the 12 mm journal'),
    ('WheelHubDiameter', '24 mm', 'Hub boss diameter'),
    ('WheelWeb', '6 mm', 'Web thickness between hub and rim'),
    ('WheelRim', '8 mm', 'Radial rim thickness'),
    ('WheelCoverPlate', '1.2 mm', 'Wheel cover face plate thickness'),
    ('WheelCoverSkirt', '1.2 mm', 'Wheel cover skirt wall (bears on the web)'),
    ('WheelCoverClearance', '0.3 mm', 'Diametral clearance of the skirt in the rim recess'),
    ('WheelCoverRibInterference', '0.15 mm', 'Radial interference of the cover crush ribs'),
    ('WheelCoverHubClearance', '0.8 mm', 'Diametral clearance of the cover over the hub boss'),
    ('WheelCoverSetback', '0.2 mm', 'Cover face sits this far inside the wheel face'),
    ('WheelSpacingGap', '25.4 mm', 'Clear gap between front and rear wheels (1 in)'),
    ('LugLength', '16 mm', 'Axle lug projection beyond side wall'),
    ('LugWidth', '28 mm', 'Axle lug width along slope'),
    ('LugTop', '58 mm', 'Axle lug top height'),
    ('AxleDiameter', '12 mm', 'Journal diameter'),
    ('AxleHex', '12 mm', 'Hex shank across flats (keys rotation)'),
    ('HexClearance', '0.3 mm', 'Pocket clearance across flats'),
    ('AxleShank', '13 mm', 'Hex shank length'),
    ('PocketDepth', '14 mm', 'Hex pocket depth in lug'),
    ('AxleCollarDiameter', '20 mm', 'Thrust collar diameter'),
    ('AxleCollarLength', '2.5 mm', 'Thrust collar length'),
    ('WheelGap', '0.5 mm', 'Collar-to-wheel running gap'),
    ('WheelEndPlay', '1 mm', 'Axial play before the retainer groove'),
    ('GrooveDiameter', '9 mm', 'Retainer groove core diameter'),
    ('GrooveWidth', '3.3 mm', 'Retainer groove width'),
    ('AxleLip', '3 mm', 'Axle end lip beyond groove (incl. 1 mm chamfer)'),
    ('AxlePrintFlat', '5.8 mm', 'Flat trimmed under the axle for printing (flat faces down)'),
    # --- lock pins ---------------------------------------------------------
    ('LockPinDiameter', '5 mm', 'Lock pin shaft diameter'),
    ('LockPinClearance', '0.2 mm', 'Diametral hole clearance over LockPinDiameter (sets the holes)'),
    ('AxlePinClearance', '0.6 mm', 'Diametral clearance of the axle lock pin in its 5.2 mm hole'),
    ('PinTipChamfer', '0.6 mm', 'Lead-in chamfer on the lock pin tip'),
    ('LockPinInset', '7 mm', 'Axle lock pin distance in from lug face'),
    ('AxlePinLength', '34 mm', 'Axle lock pin shaft length (tip clears the lug underside by ~4 mm)'),
    ('PinBarbHeight', '3.5 mm', 'Axle lock pin expanding barb: lead-in cone length'),
    ('PinBarbDiameter', '6.4 mm', 'Axle lock pin barb max diameter (hole is 5.2 mm; slot closes it to ~5.0 mm)'),
    ('PinBarbTipDiameter', '3.8 mm', 'Axle lock pin barb diameter at the tip'),
    ('PinSlotWidth', '1.4 mm', 'Axle lock pin split-tip slot width'),
    ('PinSlotLength', '15 mm', 'Axle lock pin split-tip slot length from the tip'),
    ('RakePinLength', '13 mm', 'Rake lock pin shaft length'),
    ('LockPinHeadDiameter', '9 mm', 'Pin head diameter'),
    ('LockPinHeadHeight', '3 mm', 'Pin head height'),
    ('LockPinFlat', '2.1 mm', 'Print flat distance from pin axis'),
    # --- wheel retainer clip ----------------------------------------------
    ('ClipThickness', '3 mm', 'Clip thickness (sits in groove)'),
    ('ClipOuterDiameter', '20 mm', 'Clip body diameter'),
    ('ClipBore', '9.2 mm', 'Clip bore on groove core'),
    ('ClipThroat', '7.6 mm', 'Snap throat width (< groove core)'),
    ('ClipTabLength', '10 mm', 'Pull tab length beyond body'),
    ('ClipTabWidth', '8 mm', 'Pull tab width'),
    # --- rake --------------------------------------------------------------
    ('RakeSegments', '3', 'Number of slide-on rake segments (re-run)'),
    ('TinesPerSegment', '6', 'Tines per segment (re-run)'),
    ('TinePitch', '14.4 mm', 'Tine spacing'),
    ('SegmentGap', '0.6 mm', 'Gap between neighbouring segments'),
    ('RailDepth', '7 mm', 'Dovetail rail projection from front face'),
    ('RailBase', '14 mm', 'Dovetail rail width at the front face'),
    ('DovetailAngle', '60 deg', 'Dovetail flank angle to the face'),
    ('RailClearance', '0.3 mm', 'Groove clearance on the rail'),
    ('RakeBackWall', '9 mm', 'Segment material in front of the rail'),
    ('RakeBottom', '34 mm', 'Segment backbone underside (nominal position)'),
    ('RakeHeight', '34 mm', 'Segment backbone height'),
    ('RakeMountZ', '50 mm', 'Rake pin height (nominal)'),
    ('RakeAdjustStep', '7 mm', 'Rail holes above/below nominal (3 positions)'),
    ('TineWidth', '6 mm', 'Tine width across the roof'),
    ('TineThickness', '4 mm', 'Tine thickness in the flex direction'),
    ('TineLean', '15 deg', 'Tine tips lean downhill (hook when pulled)'),
    ('TineRootZ', '40 mm', 'Tine root height inside backbone'),
    ('TipGap', '4 mm', 'Tine tip clearance above roof at nominal position'),
]

DERIVED = [
    ('SocketBore', 'PipeOD + SocketClearance', 'Socket bore diameter'),
    ('NeckOD', 'SocketBore + 2 * SocketWall', 'Neck outside diameter'),
    ('NeckLength', 'NeckPassage + SocketDepth', 'Neck length along axis'),
    ('BendSweep', '90 deg - PipeAngle', 'Elbow sweep; rotation of +Z onto the pole axis'),
    ('BendCentreY', 'BendInletY - BendRadius', 'Elbow centre of curvature Y'),
    ('BendExitY', 'BendCentreY + BendRadius * cos(BendSweep)', 'Elbow exit Y'),
    ('BendExitZ', 'BendInletZ + BendRadius * sin(BendSweep)', 'Pole axis height at elbow exit'),
    ('TrayTop', 'RideHeight + BodyHeight - LidThickness', 'Tray / lid split plane'),
    ('BodyTop', 'RideHeight + BodyHeight', 'Lid top'),
    ('JetTilt', 'NozzleAngle - 90 deg', 'Rotation of +Z onto the reversed jet axis'),
    ('NozzlePitch', 'NozzleSpan / (NozzleCount - 1)', 'Jet spacing'),
    ('AxleY', '(WheelDiameter + WheelSpacingGap) / 2', 'Axle distance from body centre along slope (+/-)'),
    ('AxleZ', 'WheelDiameter / 2', 'Axle height (wheels touch Z=0)'),
    ('AxleBaseX', 'BodyWidth / 2 + LugLength', 'Lug outer face X'),
    ('JournalEnd', 'AxleCollarLength + WheelGap + WheelWidth + WheelEndPlay', 'Groove start from lug face'),
    ('WheelCentreX', 'AxleBaseX + AxleCollarLength + WheelGap + WheelWidth / 2', 'Wheel centre X'),
    ('LockPinHole', 'LockPinDiameter + LockPinClearance', 'Lock pin hole diameter'),
    ('AxlePinDiameter', 'LockPinHole - AxlePinClearance', 'Axle lock pin shaft diameter'),
    ('WheelCoverOD', 'WheelDiameter - 2 * WheelRim - WheelCoverClearance', 'Wheel cover skirt OD'),
    ('WheelCoverID', 'WheelHubDiameter + WheelCoverHubClearance', 'Wheel cover hole over the hub'),
    ('WheelCoverHeight', '(WheelWidth - WheelWeb) / 2 - WheelCoverSetback', 'Cover face to skirt end'),
    ('SegmentPitch', 'TinesPerSegment * TinePitch', 'Rail / segment spacing'),
    ('SegmentWidth', 'SegmentPitch - SegmentGap', 'Segment width'),
    ('RailBottom', 'RakeBottom + RakeAdjustStep - 5 mm', 'Rail starts above the tines at the highest setting'),
    ('RakeRearY', 'BodyDepth / 2 + RailClearance', 'Segment rear face'),
    ('RakeOuterY', 'BodyDepth / 2 + RailDepth + RailClearance + RakeBackWall', 'Segment front face'),
    ('TineRootY', 'RakeOuterY - TineThickness / 2 - 1 mm', 'Tine root centre Y'),
    ('TineLength', '(TineRootZ - TipGap) / cos(TineLean)', 'Tine length along its axis'),
    ('TineTilt', '180 deg - TineLean', 'Rotation of +Z onto tine axis'),
    ('InsertDiameter', 'NozzleSocketDiameter - InsertClearance', 'Insert shank diameter'),
    ('InsertTilt', '90 deg + NozzleAngle', 'Rotation of +Z onto the outward jet axis'),
    ('InsertSeatY', '-BodyDepth / 2 + NozzleSocketDepth * cos(NozzleAngle)', 'Socket shoulder centre Y (first jet row)'),
    ('InsertSeatZ', 'JetExitZ + NozzleSocketDepth * sin(NozzleAngle)', 'Socket shoulder centre Z'),
    ('PipeArea', 'pi * PipeID ^ 2 / 4', 'Pipe flow area'),
    ('NozzleArea', 'NozzleCount * pi * NozzleDiameter ^ 2 / 4', 'Total jet area'),
    ('JetToPipeAreaRatio', 'NozzleArea / PipeArea', 'Target ~0.7-1.0'),
]

P = 'Params.'


# ---------------------------------------------------------------- helpers
def _set(obj, **props):
    for prop, value in props.items():
        obj.setExpression(prop.replace('__', '.'), value)
    return obj


def _placement(obj, x='0 mm', y='0 mm', z='0 mm', axis=None, angle=None, rot=None):
    if rot is not None:
        obj.Placement = App.Placement(V(), rot)
    elif axis is not None:
        obj.Placement = App.Placement(V(), R(V(*axis), 0))
        obj.setExpression('Placement.Rotation.Angle', angle)
    _set(obj, Placement__Base__x=x, Placement__Base__y=y, Placement__Base__z=z)
    return obj


def _cyl(doc, name, radius, height, **place):
    obj = doc.addObject('Part::Cylinder', name)
    _set(obj, Radius=radius, Height=height)
    return _placement(obj, **place)


def _box(doc, name, length, width, height, **place):
    obj = doc.addObject('Part::Box', name)
    _set(obj, Length=length, Width=width, Height=height)
    return _placement(obj, **place)


def _hex(doc, name, across_flats, height, **place):
    obj = doc.addObject('Part::Prism', name)
    obj.Polygon = 6
    _set(obj, Circumradius=f'({across_flats}) / sqrt(3)', Height=height)
    return _placement(obj, **place)


def _fuse(doc, name, shapes, refine=True):
    obj = doc.addObject('Part::MultiFuse', name)
    obj.Shapes = shapes
    obj.Refine = refine
    return obj


def _cut(doc, name, base, tool):
    obj = doc.addObject('Part::Cut', name)
    obj.Base, obj.Tool = base, tool
    obj.Refine = True
    return obj


def _common(doc, name, a, b):
    obj = doc.addObject('Part::MultiCommon', name)
    obj.Shapes = [a, b]
    obj.Refine = True
    return obj


def _round(doc, box, radius_alias, pick):
    """Round selected edges of a primitive box.  A Part::Box always has the same
    edge numbering, so the selection survives parameter changes; the radius is a
    plain number in Part::Fillet, so changing it needs a re-run."""
    doc.recompute()
    bb = box.Shape.BoundBox
    edges = [i + 1 for i, e in enumerate(box.Shape.Edges) if pick(e.BoundBox, bb)]
    assert edges, f'no edges picked on {box.Name}'
    r = float(doc.Params.get(radius_alias).Value)
    fil = doc.addObject('Part::Fillet', box.Name + 'Rounded')
    fil.Base = box
    fil.Edges = [(i, r, r) for i in edges]
    box.Visibility = False
    return fil


_T = 1e-6
def _vertical(e, bb): return e.XLength < _T and e.YLength < _T
def _on_top(e, bb): return abs(e.ZMin - bb.ZMax) < _T and abs(e.ZMax - bb.ZMax) < _T
def _on_bottom(e, bb): return abs(e.ZMin - bb.ZMin) < _T and abs(e.ZMax - bb.ZMin) < _T
def _any(e, bb): return True


def _curve_type(e):
    try:
        return e.Curve.TypeId
    except TypeError:          # degenerate edges have no curve
        return None


def _hide(*objs):
    for o in objs:
        o.Visibility = False


def _along(base_y, base_z, tilt, dist):
    """Y/Z of a point `dist` along a +Z axis rotated `tilt` about X."""
    return (f'{base_y} - ({dist}) * sin({tilt})', f'{base_z} + ({dist}) * cos({tilt})')


def _elbow(doc, name, minor_radius):
    """Torus segment in the YZ plane rising from (BendInletY, BendInletZ) and turning
    downhill through BendSweep.  Rotation (1,1,1)/120 deg maps local X->Y, Y->Z, Z->X."""
    obj = doc.addObject('Part::Torus', name)
    _set(obj, Radius1=f'{P}BendRadius', Radius2=minor_radius, Angle3=f'{P}BendSweep')
    return _placement(obj, y=f'{P}BendCentreY', z=f'{P}BendInletZ', rot=R(V(1, 1, 1), 120))


def _wedge_rail(doc, name, x, half_base, depth, ymin, z0, z1, y0):
    """Vertical dovetail prism: narrow (half_base at Y=0) at the body face, widening
    with depth; local Y=0 sits at world y0.  ymin < 0 overlaps into the wall."""
    w = doc.addObject('Part::Wedge', name)
    t = f'tan({P}DovetailAngle)'
    _set(w, Ymin=ymin, Ymax=depth,
         Xmin=f'-({half_base} + ({ymin}) / {t})', Xmax=f'{half_base} + ({ymin}) / {t}',
         X2min=f'-({half_base} + ({depth}) / {t})', X2max=f'{half_base} + ({depth}) / {t}',
         Zmin=z0, Zmax=z1, Z2min=z0, Z2max=z1)
    return _placement(w, x=x, y=y0)


ROT_X_POS = R(V(0, 1, 0), 90)            # +Z -> +X
ROT_X_NEG = R(V(0, 1, 0), -90)           # +Z -> -X
HEX_X_POS = ROT_X_POS.multiply(R(V(0, 0, 1), 30))   # flats horizontal
HEX_X_NEG = ROT_X_NEG.multiply(R(V(0, 0, 1), 30))


# ---------------------------------------------------------------- sheet
def build_sheet(doc):
    sheet = doc.addObject('Spreadsheet::Sheet', 'Params')
    sheet.set('A1', 'Alias'); sheet.set('B1', 'Value'); sheet.set('C1', 'Description')
    row = 2
    for alias, value, desc in PARAMETERS:
        sheet.set(f'A{row}', alias); sheet.set(f'B{row}', '=' + value)
        sheet.setAlias(f'B{row}', alias); sheet.set(f'C{row}', desc)
        row += 1
    row += 1
    sheet.set(f'A{row}', 'Derived'); row += 1
    for alias, expr, desc in DERIVED:
        sheet.set(f'A{row}', alias); sheet.set(f'B{row}', '= ' + expr)
        sheet.setAlias(f'B{row}', alias); sheet.set(f'C{row}', desc)
        row += 1
    doc.recompute()
    return sheet


# ---------------------------------------------------------------- air path pieces
def _air_pieces(doc, n_jets, prefix):
    """Cavity, elbow/neck/socket bores and jet bores (shared by tray, lid, checks)."""
    p = P
    tilt = f'{p}BendSweep'
    cav = _box(doc, f'{prefix}Cavity', f'{p}BodyWidth - 2 * {p}SideWall',
               f'{p}BodyDepth - {p}Wall - {p}FrontWall', f'{p}TrayTop - {p}RideHeight - {p}Wall',
               x=f'-{p}BodyWidth / 2 + {p}SideWall', y=f'-{p}BodyDepth / 2 + {p}Wall',
               z=f'{p}RideHeight + {p}Wall')
    bores = [_elbow(doc, f'{prefix}ElbowBore', f'{p}PipeID / 2'),
             _cyl(doc, f'{prefix}NeckBore', f'{p}PipeID / 2', f'{p}NeckPassage + 0.01 mm',
                  y=f'{p}BendExitY', z=f'{p}BendExitZ', axis=(1, 0, 0), angle=tilt)]
    sy, sz = _along(f'{p}BendExitY', f'{p}BendExitZ', tilt, f'{p}NeckPassage')
    bores.append(_cyl(doc, f'{prefix}SocketBore', f'{p}SocketBore / 2', f'{p}SocketDepth + 1 mm',
                      y=sy, z=sz, axis=(1, 0, 0), angle=tilt))
    jets = []
    for i in range(n_jets):
        x = f'{p}NozzlePitch * ({i} - ({p}NozzleCount - 1) / 2)'
        # start 3 mm outside the rear face, run back up into the plenum
        y = f'-{p}BodyDepth / 2 - 3 mm * cos({p}NozzleAngle)'
        z = f'{p}JetExitZ - 3 mm * sin({p}NozzleAngle)'
        jets.append(_cyl(doc, f'{prefix}JetBore{i:02d}', f'{p}NozzleDiameter / 2',
                         f'3 mm + {p}JetBarDepth / cos({p}NozzleAngle) + 8 mm',
                         x=x, y=y, z=z, axis=(1, 0, 0), angle=f'{p}JetTilt'))
    return cav, bores, jets


def _screw_points():
    p = P
    pts = []
    for sx in (1, -1):
        for sy in (1, -1):
            pts.append((f'{sx} * ({p}BodyWidth - {p}SideWall) / 2', f'{sy} * ({p}BodyDepth / 2 - 10 mm)'))
        pts.append((f'{sx} * {p}SegmentPitch / 2', f'{p}BodyDepth / 2 - {p}FrontWall / 2'))
        pts.append((f'{sx} * 4 * {p}NozzlePitch', f'-{p}BodyDepth / 2 + {p}Wall + 1 mm'))
    return pts


# ---------------------------------------------------------------- tray
def build_tray(doc, n_jets, n_seg):
    p = P
    block = _box(doc, 'TrayBlock', f'{p}BodyWidth', f'{p}BodyDepth', f'{p}TrayTop - {p}RideHeight',
                 x=f'-{p}BodyWidth / 2', y=f'-{p}BodyDepth / 2', z=f'{p}RideHeight')
    # round vertical corners and the bottom perimeter; the lid seam stays sharp
    outer = [_round(doc, block, 'CornerRadius', lambda e, bb: _vertical(e, bb) or _on_bottom(e, bb))]
    for sx, sname in ((1, 'R'), (-1, 'L')):
        for sy, yname in ((1, 'Up'), (-1, 'Down')):
            x0 = f'{p}BodyWidth / 2 - 1 mm' if sx > 0 else f'-{p}AxleBaseX'
            lug = _box(doc, f'Lug{sname}{yname}', f'{p}LugLength + 1 mm', f'{p}LugWidth',
                       f'{p}LugTop - {p}RideHeight', x=x0,
                       y=f'{sy} * {p}AxleY - {p}LugWidth / 2', z=f'{p}RideHeight')
            # round every lug edge except those buried in the side wall
            inner = (lambda e, bb: e.XMax < bb.XMin + _T) if sx > 0 else (lambda e, bb: e.XMin > bb.XMax - _T)
            outer.append(_round(doc, lug, 'CornerRadius', lambda e, bb, inner=inner: not inner(e, bb)))
    for k in range(n_seg):
        outer.append(_wedge_rail(doc, f'Rail{k}', f'{p}SegmentPitch * ({k} - ({p}RakeSegments - 1) / 2)',
                                 f'{p}RailBase / 2', f'{p}RailDepth', '-1 mm',
                                 f'{p}RailBottom', f'{p}TrayTop', f'{p}BodyDepth / 2'))
        # 45 deg wedge under the rail so the tray prints without supports
        ch = doc.addObject('Part::Wedge', f'RailChamfer{k}')
        hw = f'{p}RailBase / 2 - 0.5 mm'
        _set(ch, Ymin='-1 mm', Ymax=f'{p}RailDepth', Xmin=f'-({hw})', Xmax=hw, X2min=f'-({hw})', X2max=hw,
             Zmin=f'max({p}RailBottom - {p}RailDepth - 1 mm; {p}RideHeight)', Zmax=f'{p}RailBottom + 0.5 mm',
             Z2min=f'{p}RailBottom', Z2max=f'{p}RailBottom + 0.5 mm')
        _placement(ch, x=f'{p}SegmentPitch * ({k} - ({p}RakeSegments - 1) / 2)', y=f'{p}BodyDepth / 2')
        outer.append(ch)
    tray_outer = _fuse(doc, 'TrayOuterFuse', outer)
    open_cavity = _box(doc, 'TrayOpenCavity', f'{p}BodyWidth - 2 * {p}SideWall',
                       f'{p}BodyDepth - {p}Wall - {p}FrontWall', f'{p}TrayTop - {p}RideHeight',
                       x=f'-{p}BodyWidth / 2 + {p}SideWall', y=f'-{p}BodyDepth / 2 + {p}Wall',
                       z=f'{p}RideHeight + {p}Wall')
    shell = _cut(doc, 'TrayShell', tray_outer, open_cavity)

    adds = [_box(doc, 'JetBar', f'{p}BodyWidth - 2 * {p}SideWall + 2 mm', f'{p}JetBarDepth - {p}Wall + 1 mm',
                 f'{p}JetBarHeight - {p}Wall + 1 mm', x=f'-{p}BodyWidth / 2 + {p}SideWall - 1 mm',
                 y=f'-{p}BodyDepth / 2 + {p}Wall - 1 mm', z=f'{p}RideHeight + {p}Wall - 1 mm')]
    for sx in (1, -1):
        adds.append(_cyl(doc, f'RearBoss{"R" if sx > 0 else "L"}', f'{p}RearBossDiameter / 2',
                         f'{p}TrayTop - {p}RideHeight - {p}JetBarHeight',
                         x=f'{sx} * 4 * {p}NozzlePitch', y=f'-{p}BodyDepth / 2 + {p}Wall + 1 mm',
                         z=f'{p}RideHeight + {p}JetBarHeight'))
    filled = _fuse(doc, 'TrayFilled', [shell] + adds)

    _, _, jets = _air_pieces(doc, n_jets, 'Tray')
    holes = list(jets)
    for i in range(n_jets):
        holes.append(_cyl(doc, f'NozzleSocket{i:02d}', f'{p}NozzleSocketDiameter / 2', f'10 mm + {p}NozzleSocketDepth',
                          x=f'{p}NozzlePitch * ({i} - ({p}NozzleCount - 1) / 2)',
                          y=f'-{p}BodyDepth / 2 - 10 mm * cos({p}NozzleAngle)',
                          z=f'{p}JetExitZ - 10 mm * sin({p}NozzleAngle)', axis=(1, 0, 0), angle=f'{p}JetTilt'))
    for sx, sname in ((1, 'R'), (-1, 'L')):
        for sy, yname in ((1, 'Up'), (-1, 'Down')):
            holes.append(_hex(doc, f'AxlePocket{sname}{yname}', f'{p}AxleHex + {p}HexClearance',
                              f'{p}PocketDepth + 1 mm', x=f'{sx} * ({p}AxleBaseX + 1 mm)',
                              y=f'{sy} * {p}AxleY', z=f'{p}AxleZ',
                              rot=HEX_X_NEG if sx > 0 else HEX_X_POS))
            holes.append(_cyl(doc, f'LugPinHole{sname}{yname}', f'{p}LockPinHole / 2',
                              f'{p}LugTop - {p}RideHeight + 2 mm',
                              x=f'{sx} * ({p}AxleBaseX - {p}LockPinInset)', y=f'{sy} * {p}AxleY',
                              z=f'{p}RideHeight - 1 mm'))
    for i, (x, y) in enumerate(_screw_points()):
        holes.append(_cyl(doc, f'ScrewPilot{i}', f'{p}ScrewPilot / 2', f'{p}ScrewDepth + 1 mm',
                          x=x, y=y, z=f'{p}TrayTop - {p}ScrewDepth'))
    for k in range(n_seg):
        for j in (-1, 0, 1):
            holes.append(_cyl(doc, f'RailHole{k}_{j + 1}', f'{p}LockPinHole / 2', f'{p}RailDepth + 0.2 mm',
                              x=f'{p}SegmentPitch * ({k} - ({p}RakeSegments - 1) / 2)',
                              y=f'{p}BodyDepth / 2 + 0.8 mm',
                              z=f'{p}RakeMountZ + {j} * {p}RakeAdjustStep', axis=(1, 0, 0), angle='-90 deg'))
    tool = _fuse(doc, 'TrayHoles', holes, refine=False)
    tray = _cut(doc, 'Tray', filled, tool)
    _hide(*outer, tray_outer, open_cavity, shell, *adds, filled, *holes, tool)
    return tray


# ---------------------------------------------------------------- lid
def build_lid(doc, n_jets):
    p = P
    tilt = f'{p}BendSweep'
    plate = _box(doc, 'LidPlate', f'{p}BodyWidth', f'{p}BodyDepth', f'{p}LidThickness',
                 x=f'-{p}BodyWidth / 2', y=f'-{p}BodyDepth / 2', z=f'{p}TrayTop')
    plate_elbow = [_round(doc, plate, 'CornerRadius', lambda e, bb: _vertical(e, bb) or _on_top(e, bb)),
                   _elbow(doc, 'ElbowOuter', f'{p}NeckOD / 2')]
    base = _fuse(doc, 'LidPlateElbow', plate_elbow, refine=False)
    # Fillet the elbow/plate seam on the lid top before the neck and gusset are added
    # (OCC fails on the full fuse).  Part::Fillet stores edge indices, so the edges are
    # picked here; re-run the generator after changing lid/elbow sizes.  On this
    # torus/plane seam the fillet only succeeds up to ~4 mm.
    doc.recompute()
    top = float(doc.Params.get('BodyTop').Value)
    reach = float(doc.Params.get('NeckOD').Value) / 2 + 1
    seam = [i + 1 for i, e in enumerate(base.Shape.Edges)
            if abs(e.BoundBox.ZMin - top) < 1e-4 and abs(e.BoundBox.ZMax - top) < 1e-4
            and _curve_type(e) not in ('Part::GeomLine', None) and max(abs(e.BoundBox.XMin), abs(e.BoundBox.XMax)) <= reach]
    assert seam, 'elbow/lid seam edges not found'
    rad = float(doc.Params.get('ElbowFilletRadius').Value)
    fil = doc.addObject('Part::Fillet', 'LidElbowFillet')
    fil.Base = base
    fil.Edges = [(i, rad, rad) for i in seam]
    outer = plate_elbow + [base, fil,
             _cyl(doc, 'NeckOuter', f'{p}NeckOD / 2', f'{p}NeckLength',
                  y=f'{p}BendExitY', z=f'{p}BendExitZ', axis=(1, 0, 0), angle=tilt),
             _round(doc, _box(doc, 'Gusset', f'{p}GussetThickness', f'{p}GussetLength + 15 mm',
                              f'{p}BendExitZ - {p}TrayTop', x=f'-{p}GussetThickness / 2',
                              y=f'-{p}BodyDepth / 2 - {p}GussetLength', z=f'{p}TrayTop'),
                    'CornerRadius', lambda e, bb: _vertical(e, bb) and abs(e.YMin - bb.YMin) < _T)]
    brand = build_branding(doc)
    lid_outer = _fuse(doc, 'LidOuterFuse', [fil] + outer[-2:] + brand)
    cav, bores, _ = _air_pieces(doc, n_jets, 'Lid')
    holes = [cav] + bores
    py, pz = _along(f'{p}BendExitY', f'{p}BendExitZ', tilt, f'{p}NeckPassage + {p}PinPosition')
    holes.append(_cyl(doc, 'PipePinHole', f'{p}PinDiameter / 2', f'{p}NeckOD + 10 mm',
                      x=f'-({p}NeckOD + 10 mm) / 2', y=py, z=pz, axis=(0, 1, 0), angle='90 deg'))
    for i, (x, y) in enumerate(_screw_points()):
        holes.append(_cyl(doc, f'LidScrewHole{i}', f'{p}ScrewClearance / 2', f'{p}LidThickness + 2 mm',
                          x=x, y=y, z=f'{p}TrayTop - 1 mm'))
    tool = _fuse(doc, 'LidHoles', holes, refine=False)
    lid = _cut(doc, 'Lid', lid_outer, tool)
    _hide(*outer, lid_outer, *holes, tool)
    return lid


# ---------------------------------------------------------------- branding
def _prism(face, h):
    return face.extrude(V(0, 0, h))


def _ellipse(cx, cy, a, b, rot=0.0):
    e = Part.Ellipse(V(0, 0, 0), a, b).toShape()
    f = Part.Face(Part.Wire(e))
    f.rotate(V(), V(0, 0, 1), rot)
    f.translate(V(cx, cy, 0))
    return f


def _circle(cx, cy, r):
    return Part.Face(Part.Wire(Part.makeCircle(r, V(cx, cy, 0))))


def _poly(pts):
    return Part.Face(Part.makePolygon([V(x, y, 0) for x, y in pts] + [V(*pts[0], 0)]))


def _bar(x0, y0, length, width, ang):
    f = _poly([(0, -width / 2), (length, -width / 2), (length, width / 2), (0, width / 2)])
    f.rotate(V(), V(0, 0, 1), ang)
    f.translate(V(x0, y0, 0))
    return f


def rat_logo_shape(h):
    """Original 'roof rat' mark: a rat standing on a roof peak, built from simple
    shapes (units ~mm before scaling, rat facing +X)."""
    add = [
        _poly([(-40, -26), (0, -6), (40, -26), (40, -32), (0, -12), (-40, -32)]),   # roof peak
        _ellipse(-2, 6, 18, 10),                    # body
        _ellipse(19, 9, 9, 6.5, -15),               # head
        _poly([(22, 13.5), (32.5, 5.5), (21, 3.5)]),  # snout
        _circle(32.5, 5.5, 1.6),                    # nose
        _circle(15.5, 17, 5),                       # ear
        _poly([(8, -11.5), (12, -11.5), (12, 0), (8, 0)]),        # front leg
        _poly([(-15, -13), (-10.5, -13), (-10.5, 0), (-15, 0)]),  # back leg
        _ellipse(12, -11, 3.5, 1.8), _ellipse(-10, -12.5, 3.5, 1.8),  # feet
        _bar(31, 6.5, 8, 1.0, 18), _bar(31, 5.0, 8, 1.0, -12),   # whiskers
    ]
    tail_box = Part.makeBox(27, 16, h, V(-45, -12, 0))
    tail = _prism(_circle(-30, 2, 11), h).cut(_prism(_circle(-30.5, 3.2, 9.4), h)).common(tail_box)
    solid = _prism(add[0], h).multiFuse([_prism(f, h) for f in add[1:]] + [tail])
    cuts = [_prism(_circle(15.5, 17.3, 2.6), h + 2), _prism(_circle(22.5, 10.5, 1.4), h + 2)]  # inner ear, eye
    for c in cuts:
        c.translate(V(0, 0, -1))
    return solid.cut(Part.makeCompound(cuts)).removeSplitter()


def build_branding(doc):
    """Raised name (left of the elbow) and rat logo (right) on the lid top.
    Static shapes positioned from the sheet at build time; re-run after changes."""
    q = lambda a: float(doc.Params.get(a).Value)
    h = q('EmbossHeight') + 0.2                 # sinks 0.2 mm into the plate to avoid coplanar faces
    z0 = q('BodyTop') - 0.2
    off = q('BrandOffsetX')
    # name
    letters = []
    for char_wires in Part.makeWireString(DEVICE_NAME, NAME_FONT, q('NameHeight')):
        if char_wires:
            letters.append(Part.makeFace(char_wires, 'Part::FaceMakerBullseye').extrude(V(0, 0, h)))
    name = Part.makeCompound(letters)
    bb = name.BoundBox
    k = min(1.0, q('NameMaxWidth') / bb.XLength)
    name = name.transformGeometry(App.Matrix(k, 0, 0, 0, 0, k, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)) if k < 1 else name
    bb = name.BoundBox
    name.translate(V(-off - (bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, z0))
    # logo
    logo = rat_logo_shape(h)
    bb = logo.BoundBox
    k = q('LogoWidth') / bb.XLength
    logo = logo.transformGeometry(App.Matrix(k, 0, 0, 0, 0, k, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1))
    bb = logo.BoundBox
    logo.translate(V(off - (bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, z0))
    feats = []
    for nm, shp in (('NameEmboss', name), ('LogoEmboss', logo)):
        f = doc.addObject('Part::Feature', nm)
        f.Shape = shp
        f.Visibility = False
        feats.append(f)
    return feats


# ---------------------------------------------------------------- wheel, axle, clip, pins
def build_wheel(doc):
    """One wheel centred on the origin, axle along X."""
    p = P
    r_out, r_edge, half = f'{p}WheelDiameter / 2', f'{p}WheelEdgeRadius', f'{p}WheelWidth / 2'
    core = _cyl(doc, 'WheelTreadCore', f'{r_out} - {r_edge}', f'{p}WheelWidth', x=f'-{half}', rot=ROT_X_POS)
    mid = _cyl(doc, 'WheelTreadMid', r_out, f'{p}WheelWidth - 2 * {r_edge}', x=f'-{half} + {r_edge}', rot=ROT_X_POS)
    tori = []
    for name, sign in (('In', -1), ('Out', 1)):
        t = doc.addObject('Part::Torus', f'WheelEdge{name}')
        _set(t, Radius1=f'{r_out} - {r_edge}', Radius2=r_edge)
        _placement(t, x=f'{sign} * ({half} - {r_edge})', rot=ROT_X_POS)
        tori.append(t)
    rim = _fuse(doc, 'WheelOuter', [core, mid] + tori)
    pockets, parts = [], []
    for name, sign in (('In', -1), ('Out', 1)):
        depth = f'({p}WheelWidth - {p}WheelWeb) / 2 + 1 mm'
        rr = _cyl(doc, f'WheelRecess{name}', f'{r_out} - {p}WheelRim', depth,
                  x=(f'{p}WheelWeb / 2' if sign > 0 else f'-{half} - 1 mm'), rot=ROT_X_POS)
        hub = _cyl(doc, f'WheelHub{name}', f'{p}WheelHubDiameter / 2', f'{depth} + 1 mm',
                   x=(f'{p}WheelWeb / 2 - 0.5 mm' if sign > 0 else f'-{half} - 1.5 mm'), rot=ROT_X_POS)
        pockets.append(_cut(doc, f'WheelPocket{name}', rr, hub))
        parts += [rr, hub]
    bore = _cyl(doc, 'WheelBoreCut', f'{p}WheelBore / 2', f'{p}WheelWidth + 2 mm', x=f'-{half} - 1 mm', rot=ROT_X_POS)
    tool = _fuse(doc, 'WheelTool', pockets + [bore], refine=False)
    wheel = _cut(doc, 'Wheel', rim, tool)
    _hide(core, mid, *tori, rim, *parts, *pockets, bore, tool)
    return wheel


def build_axle(doc):
    """Axle in its +X-side frame: x=0 is the lug outer face, shank toward -X,
    flat (for printing) on the underside so the hex flats are top/bottom."""
    p = P
    pieces = [
        _hex(doc, 'AxleHexShank', f'{p}AxleHex', f'{p}AxleShank', x=f'-{p}AxleShank', rot=HEX_X_POS),
        _cyl(doc, 'AxleCollar', f'{p}AxleCollarDiameter / 2', f'{p}AxleCollarLength', rot=ROT_X_POS),
        _cyl(doc, 'AxleJournal', f'{p}AxleDiameter / 2', f'{p}JournalEnd - {p}AxleCollarLength',
             x=f'{p}AxleCollarLength', rot=ROT_X_POS),
        _cyl(doc, 'AxleGrooveCore', f'{p}GrooveDiameter / 2', f'{p}GrooveWidth', x=f'{p}JournalEnd', rot=ROT_X_POS),
        _cyl(doc, 'AxleLipCyl', f'{p}AxleDiameter / 2', f'{p}AxleLip - 1 mm',
             x=f'{p}JournalEnd + {p}GrooveWidth', rot=ROT_X_POS),
    ]
    cone = doc.addObject('Part::Cone', 'AxleChamfer')
    _set(cone, Radius1=f'{p}AxleDiameter / 2', Radius2=f'{p}AxleDiameter / 2 - 1 mm', Height='1 mm')
    _placement(cone, x=f'{p}JournalEnd + {p}GrooveWidth + {p}AxleLip - 1 mm', rot=ROT_X_POS)
    pieces.append(cone)
    body = _fuse(doc, 'AxleSolid', pieces)
    hole = _cyl(doc, 'AxleCrossHole', f'{p}LockPinHole / 2', f'{p}AxleCollarDiameter + 2 mm',
                x=f'-{p}LockPinInset', z=f'-({p}AxleCollarDiameter + 2 mm) / 2')
    keep = _box(doc, 'AxleFlatKeep', f'{p}AxleShank + {p}JournalEnd + {p}GrooveWidth + {p}AxleLip + 2 mm',
                f'{p}AxleCollarDiameter + 2 mm', f'{p}AxleCollarDiameter',
                x=f'-{p}AxleShank - 1 mm', y=f'-({p}AxleCollarDiameter + 2 mm) / 2', z=f'-{p}AxlePrintFlat')
    drilled = _cut(doc, 'AxleDrilled', body, hole)
    axle = _common(doc, 'Axle', drilled, keep)
    _hide(*pieces, body, hole, keep, drilled)
    return axle


def build_clip(doc):
    """Snap-on wheel retainer, modelled flat in its print orientation (XY plane,
    thickness +Z).  Throat opens toward -Y, pull tab toward +Y."""
    p = P
    disk = _cyl(doc, 'ClipDisk', f'{p}ClipOuterDiameter / 2', f'{p}ClipThickness')
    tab = _box(doc, 'ClipTab', f'{p}ClipTabWidth', f'{p}ClipTabLength + 2 mm', f'{p}ClipThickness',
               x=f'-{p}ClipTabWidth / 2', y=f'{p}ClipOuterDiameter / 2 - 2 mm')
    blank = _fuse(doc, 'ClipBlank', [disk, tab])
    bore = _cyl(doc, 'ClipBoreCut', f'{p}ClipBore / 2', f'{p}ClipThickness + 2 mm', z='-1 mm')
    throat = _box(doc, 'ClipThroatCut', f'{p}ClipThroat', f'{p}ClipOuterDiameter / 2 + 1 mm',
                  f'{p}ClipThickness + 2 mm', x=f'-{p}ClipThroat / 2',
                  y=f'-{p}ClipOuterDiameter / 2 - 1 mm', z='-1 mm')
    tool = _fuse(doc, 'ClipTool', [bore, throat], refine=False)
    clip = _cut(doc, 'WheelRetainer', blank, tool)
    _hide(disk, tab, blank, bore, throat, tool)
    return clip


def build_pin(doc, name, length_alias, dia_alias='LockPinDiameter', barb=False):
    """Lock pin: shaft from z=-L to 0 with a chamfered tip, head on top, print flat on the -Y side."""
    p = P
    d, c = f'{p}{dia_alias}', f'{p}PinTipChamfer'
    shaft = _cyl(doc, f'{name}Shaft', f'{d} / 2', f'{p}{length_alias} - {c} + 0.01 mm',
                 z=f'-{p}{length_alias} + {c}')
    tip = doc.addObject('Part::Cone', f'{name}Tip')
    if barb:
        # arrowhead: lead-in cone up to a flat shoulder wider than the hole; the slot lets it squeeze through
        _set(shaft, Height=f'{p}{length_alias} - {p}PinBarbHeight + 0.01 mm')
        _placement(shaft, z=f'-{p}{length_alias} + {p}PinBarbHeight')
        _set(tip, Radius1=f'{p}PinBarbTipDiameter / 2', Radius2=f'{p}PinBarbDiameter / 2', Height=f'{p}PinBarbHeight')
    else:
        _set(tip, Radius1=f'{d} / 2 - {c}', Radius2=f'{d} / 2', Height=c)
    _placement(tip, z=f'-{p}{length_alias}')
    head = _cyl(doc, f'{name}Head', f'{p}LockPinHeadDiameter / 2', f'{p}LockPinHeadHeight')
    solid = _fuse(doc, f'{name}Solid', [shaft, tip, head])
    fused = solid
    if barb:
        slot = _box(doc, f'{name}Slot', f'{p}PinSlotWidth', f'{p}LockPinHeadDiameter + 2 mm',
                    f'{p}PinSlotLength + 1 mm', x=f'-{p}PinSlotWidth / 2', y=f'-({p}LockPinHeadDiameter + 2 mm) / 2',
                    z=f'-{p}{length_alias} - 1 mm')
        solid = _cut(doc, f'{name}Split', solid, slot)
    keep = _box(doc, f'{name}FlatKeep', f'{p}LockPinHeadDiameter + 2 mm', f'{p}LockPinHeadDiameter',
                f'{p}{length_alias} + {p}LockPinHeadHeight + 2 mm',
                x=f'-({p}LockPinHeadDiameter + 2 mm) / 2', y=f'-{p}LockPinFlat', z=f'-{p}{length_alias} - 1 mm')
    pin = _common(doc, name, solid, keep)
    _hide(shaft, tip, head, fused, solid, keep)
    if barb:
        _hide(slot)
    return pin


def build_wheel_cover(doc):
    """Press-in cover for the wheel's side recess (hides the bridged web underside).
    Print frame: face plate on the bed (z=0), skirt up; in use the skirt end bears on
    the web and six crush ribs grip the TPU rim."""
    p = P
    od, h = f'{p}WheelCoverOD', f'{p}WheelCoverHeight'
    outer = _cyl(doc, 'CoverOuter', f'{od} / 2', h)
    pocket = _cyl(doc, 'CoverPocket', f'{od} / 2 - {p}WheelCoverSkirt', h, z=f'{p}WheelCoverPlate')
    hole = _cyl(doc, 'CoverHubHole', f'{p}WheelCoverID / 2', f'{h} + 2 mm', z='-1 mm')
    ribs = []
    r_in = f'({od} / 2 - 0.5 mm)'
    for k in range(6):
        th = 30 + 60 * k
        c, sn = math.cos(math.radians(th)), math.sin(math.radians(th))
        ribs.append(_box(doc, f'CoverRib{k}', f'{p}WheelDiameter / 2 - {p}WheelRim + {p}WheelCoverRibInterference - {r_in}',
                         '1.2 mm', f'{h} - 1.5 mm',
                         x=f'{r_in} * {c:.6f} + 0.6 mm * {sn:.6f}', y=f'{r_in} * {sn:.6f} - 0.6 mm * {c:.6f}',
                         z='1.5 mm', rot=R(V(0, 0, 1), th)))
    tool = _fuse(doc, 'CoverTool', [pocket, hole], refine=False)
    ring = _cut(doc, 'CoverRing', outer, tool)
    cover = _fuse(doc, 'WheelCover', [ring] + ribs)
    _hide(outer, pocket, hole, tool, ring, *ribs)
    return cover


def build_rake_segment(doc, n_tines):
    """One slide-on segment centred at x = 0 (assembly frame, nominal height)."""
    p = P
    backbone_box = _box(doc, 'SegBackbone', f'{p}SegmentWidth', f'{p}RakeOuterY - {p}RakeRearY', f'{p}RakeHeight',
                    x=f'-{p}SegmentWidth / 2', y=f'{p}RakeRearY', z=f'{p}RakeBottom')
    backbone = _round(doc, backbone_box, 'EdgeRadius', _any)
    tines = []
    for i in range(n_tines):
        x = f'{p}TinePitch * ({i} - ({p}TinesPerSegment - 1) / 2) - {p}TineWidth / 2'
        y = f'{p}TineRootY - {p}TineThickness / 2 * cos({p}TineTilt)'
        z = f'{p}TineRootZ - {p}TineThickness / 2 * sin({p}TineTilt)'
        tines.append(_round(doc, _box(doc, f'Tine{i:02d}', f'{p}TineWidth', f'{p}TineThickness', f'{p}TineLength',
                                      x=x, y=y, z=z, axis=(1, 0, 0), angle=f'{p}TineTilt'), 'EdgeRadius', _any))
    solid = _fuse(doc, 'SegSolid', [backbone] + tines)
    groove = _wedge_rail(doc, 'SegGroove', '0 mm', f'{p}RailBase / 2 + {p}RailClearance',
                         f'{p}RailDepth + {p}RailClearance', '-1 mm',
                         f'{p}RakeBottom - 1 mm', f'{p}RakeBottom + {p}RakeHeight + 1 mm', f'{p}BodyDepth / 2')
    hole = _cyl(doc, 'SegPinHole', f'{p}LockPinHole / 2', f'{p}RakeBackWall + 2 mm',
                y=f'{p}RakeOuterY - {p}RakeBackWall - 1 mm', z=f'{p}RakeMountZ', axis=(1, 0, 0), angle='-90 deg')
    tool = _fuse(doc, 'SegTool', [groove, hole], refine=False)
    seg = _cut(doc, 'RakeSegment', solid, tool)
    _hide(backbone, *tines, solid, groove, hole, tool)
    return seg


# ---------------------------------------------------------------- nozzle inserts
def _insert_shank(doc, prefix):
    """Shank in the insert frame: z=0 sits on the socket shoulder, +Z points out
    along the jet.  Three crush ribs give a press fit; no key, so it can be twisted."""
    p = P
    parts = [_cyl(doc, f'{prefix}Shank', f'{p}InsertDiameter / 2', f'{p}NozzleSocketDepth')]
    r_in = f'({p}InsertDiameter / 2 - 0.5 mm)'
    for k, th in enumerate((90, 210, 330)):
        c, sn = math.cos(math.radians(th)), math.sin(math.radians(th))
        parts.append(_box(doc, f'{prefix}Rib{k}', f'{p}NozzleSocketDiameter / 2 + {p}CrushRibInterference - {r_in}',
                          '1.2 mm', f'{p}NozzleSocketDepth - 1.5 mm',
                          x=f'{r_in} * {c:.6f} + 0.6 mm * {sn:.6f}', y=f'{r_in} * {sn:.6f} - 0.6 mm * {c:.6f}',
                          z='1 mm', rot=R(V(0, 0, 1), th)))
    return parts


def build_nozzle_inserts(doc):
    p = P
    D, L = f'{p}NozzleSocketDepth', f'{p}NoseLength'
    out = {}
    # restrictor: tapered inlet down to a small orifice
    parts = _insert_shank(doc, 'Restr')
    parts.append(_cyl(doc, 'RestrNose', f'{p}InsertDiameter / 2', f'{L} + 0.01 mm', z=f'{D} - 0.01 mm'))
    body = _fuse(doc, 'RestrBody', parts)
    cone = doc.addObject('Part::Cone', 'RestrInlet')
    _set(cone, Radius1=f'{p}NozzleDiameter / 2', Radius2=f'{p}RestrictorBore / 2', Height=D)
    _placement(cone, z='-0.01 mm')
    orifice = _cyl(doc, 'RestrOrifice', f'{p}RestrictorBore / 2', f'{L} + 1 mm', z=f'{D} - 0.02 mm')
    tool = _fuse(doc, 'RestrTool', [cone, orifice], refine=False)
    out['NozzleRestrictor'] = _cut(doc, 'NozzleRestrictor', body, tool)
    _hide(*parts, body, cone, orifice, tool)
    # flat fan: blind bore ending in a cross slot
    parts = _insert_shank(doc, 'Fan')
    parts.append(_cyl(doc, 'FanNose', f'{p}InsertDiameter / 2', f'{L} + 0.01 mm', z=f'{D} - 0.01 mm'))
    body = _fuse(doc, 'FanBody', parts)
    bore = _cyl(doc, 'FanBore', f'{p}DirectionalBore / 2', f'{D} + {L} - 2 mm', z='-0.01 mm')
    slot = _box(doc, 'FanSlot', f'{p}FanSlotLength', f'{p}FanSlotWidth', '4 mm',
                x=f'-{p}FanSlotLength / 2', y=f'-{p}FanSlotWidth / 2', z=f'{D} + {L} - 3 mm')
    tool = _fuse(doc, 'FanTool', [bore, slot], refine=False)
    out['NozzleFan'] = _cut(doc, 'NozzleFan', body, tool)
    _hide(*parts, body, bore, slot, tool)
    # deflector: straight run then a swept bend toward local +X (twist to aim)
    turn = R(App.Matrix(-1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1))
    parts = _insert_shank(doc, 'Defl')
    parts.append(_cyl(doc, 'DeflStraight', f'{p}InsertDiameter / 2', f'{p}DirectionalStraight + 0.01 mm',
                      z=f'{D} - 0.01 mm'))
    bend_o = doc.addObject('Part::Torus', 'DeflBendOuter')
    _set(bend_o, Radius1=f'{p}DeflectRadius', Radius2=f'{p}InsertDiameter / 2', Angle3=f'{p}DeflectAngle')
    _placement(bend_o, x=f'{p}DeflectRadius', z=f'{D} + {p}DirectionalStraight', rot=turn)
    parts.append(bend_o)
    body = _fuse(doc, 'DeflBody', parts)
    bore = _cyl(doc, 'DeflBore', f'{p}DirectionalBore / 2', f'{D} + {p}DirectionalStraight + 0.02 mm', z='-0.01 mm')
    bend_i = doc.addObject('Part::Torus', 'DeflBendInner')
    _set(bend_i, Radius1=f'{p}DeflectRadius', Radius2=f'{p}DirectionalBore / 2', Angle3=f'{p}DeflectAngle + 1 deg')
    _placement(bend_i, x=f'{p}DeflectRadius', z=f'{D} + {p}DirectionalStraight', rot=turn)
    tool = _fuse(doc, 'DeflTool', [bore, bend_i], refine=False)
    out['NozzleDeflector'] = _cut(doc, 'NozzleDeflector', body, tool)
    _hide(*parts, body, bore, bend_i, tool)
    # blank: closes a jet; knob to pull it out
    parts = _insert_shank(doc, 'Blank')
    parts.append(_cyl(doc, 'BlankKnob', '4 mm', f'{L} + 0.01 mm', z=f'{D} - 0.01 mm'))
    out['NozzleBlank'] = _fuse(doc, 'NozzleBlank', parts)
    _hide(*parts)
    return out


def place_nozzle_demo(doc, inserts, n_jets):
    """Example inserts on the four right-most jets (delete freely; all optional)."""
    p = P
    links = []
    for name, jet in (('NozzleDeflector', n_jets - 1), ('NozzleFan', n_jets - 2),
                      ('NozzleRestrictor', n_jets - 3), ('NozzleBlank', n_jets - 4)):
        link = doc.addObject('App::Link', f'Demo{name}')
        link.setLink(inserts[name])
        link.Placement = App.Placement(V(), R(V(1, 0, 0), 0))
        link.setExpression('Placement.Rotation.Angle', f'{p}InsertTilt')
        _set(link, Placement__Base__x=f'{p}NozzlePitch * ({jet} - ({p}NozzleCount - 1) / 2)',
             Placement__Base__y=f'{p}InsertSeatY', Placement__Base__z=f'{p}InsertSeatZ')
        links.append(link)
    for o in inserts.values():
        o.Visibility = False
    return links


# ---------------------------------------------------------------- assembly links
def _link(doc, name, target, rot=None, **xyz):
    link = doc.addObject('App::Link', name)
    link.setLink(target)
    if rot is not None:
        link.Placement = App.Placement(V(), rot)
    _set(link, **{f'Placement__Base__{k}': v for k, v in xyz.items()})
    return link


def place_parts(doc, wheel, axle, clip, axle_pin, seg, rake_pin, n_seg, cover):
    p = P
    links = {'covers': [], 'wheels': [], 'axles': [], 'clips': [], 'axle_pins': [], 'segments': [], 'rake_pins': []}
    clip_rot_r = R(V(1, 1, 1), 120)                       # print XY -> YZ, thickness -> +X, tab -> +Z
    clip_rot_l = R(V(0, 0, 1), 180).multiply(clip_rot_r)
    for sx, sname in ((1, 'R'), (-1, 'L')):
        for sy, yname in ((1, 'Up'), (-1, 'Down')):
            tag = sname + yname
            ys, zs = f'{sy} * {p}AxleY', f'{p}AxleZ'
            links['wheels'].append(_link(doc, f'Wheel{tag}', wheel, x=f'{sx} * {p}WheelCentreX', y=ys, z=zs))
            # cover in the inboard recess (the side printed on the bed), skirt pointing outboard
            links['covers'].append(_link(doc, f'Cover{tag}', cover, rot=R(V(0, 1, 0), 90 * sx),
                                         x=f'{sx} * ({p}WheelCentreX - {p}WheelWidth / 2 + {p}WheelCoverSetback)',
                                         y=ys, z=zs))
            links['axles'].append(_link(doc, f'Axle{tag}', axle, rot=None if sx > 0 else R(V(0, 0, 1), 180),
                                        x=f'{sx} * {p}AxleBaseX', y=ys, z=zs))
            links['clips'].append(_link(doc, f'Retainer{tag}', clip, rot=clip_rot_r if sx > 0 else clip_rot_l,
                                        x=f'{sx} * ({p}AxleBaseX + {p}JournalEnd + ({p}GrooveWidth - {p}ClipThickness) / 2)',
                                        y=ys, z=zs))
            links['axle_pins'].append(_link(doc, f'AxlePin{tag}', axle_pin,
                                            x=f'{sx} * ({p}AxleBaseX - {p}LockPinInset)', y=ys, z=f'{p}LugTop'))
    for k in range(n_seg):
        x = f'{p}SegmentPitch * ({k} - ({p}RakeSegments - 1) / 2)'
        links['segments'].append(_link(doc, f'Segment{k}', seg, x=x))
        links['rake_pins'].append(_link(doc, f'RakePin{k}', rake_pin, rot=R(V(1, 0, 0), -90),
                                        x=x, y=f'{p}RakeOuterY', z=f'{p}RakeMountZ'))
    for o in (wheel, axle, clip, axle_pin, seg, rake_pin, cover):
        o.Visibility = False
    return links


def build_reference(doc):
    p = P
    tilt = f'{p}BendSweep'
    sy, sz = _along(f'{p}BendExitY', f'{p}BendExitZ', tilt, f'{p}NeckPassage')
    o = _cyl(doc, 'PipeStubOuter', f'{p}PipeOD / 2', f'{p}PipeStubLength', y=sy, z=sz, axis=(1, 0, 0), angle=tilt)
    i = _cyl(doc, 'PipeStubInner', f'{p}PipeID / 2', f'{p}PipeStubLength + 2 mm',
             y=f'{sy} + 1 mm * sin({tilt})', z=f'{sz} - 1 mm * cos({tilt})', axis=(1, 0, 0), angle=tilt)
    pipe = _cut(doc, 'PVCPipeStub', o, i)
    roof = doc.addObject('Part::Plane', 'RoofSurface')
    _set(roof, Length='700 mm', Width='550 mm')
    _placement(roof, x='-350 mm', y='-320 mm', z='-0.01 mm')
    _hide(o, i)
    return pipe, roof


def create_model(output_dir=None, export=True):
    if App.listDocuments().get(DOC_NAME):
        App.closeDocument(DOC_NAME)
    doc = App.newDocument(DOC_NAME)
    sheet = build_sheet(doc)
    n_jets, n_seg, n_tines = (int(sheet.get(a)) for a in ('NozzleCount', 'RakeSegments', 'TinesPerSegment'))
    tray = build_tray(doc, n_jets, n_seg)
    lid = build_lid(doc, n_jets)
    wheel, axle, clip = build_wheel(doc), build_axle(doc), build_clip(doc)
    axle_pin = build_pin(doc, 'AxleLockPin', 'AxlePinLength', 'AxlePinDiameter', barb=True)
    rake_pin = build_pin(doc, 'RakeLockPin', 'RakePinLength')
    seg = build_rake_segment(doc, n_tines)
    cover = build_wheel_cover(doc)
    links = place_parts(doc, wheel, axle, clip, axle_pin, seg, rake_pin, n_seg, cover)
    inserts = build_nozzle_inserts(doc)
    links['nozzles'] = place_nozzle_demo(doc, inserts, n_jets)
    pipe, roof = build_reference(doc)
    # air-path reference used by checks (hidden)
    cav, bores, jets = _air_pieces(doc, n_jets, 'Check')
    air = _fuse(doc, 'AirPathEnvelope', [cav] + bores + jets, refine=False)
    _hide(cav, *bores, *jets, air)
    asm = doc.addObject('App::Part', 'Assembly')
    asm.addObjects([tray, lid, pipe] + [l for group in links.values() for l in group])
    doc.recompute()
    if export:
        export_model(doc, output_dir)
    return doc


# ---------------------------------------------------------------- print orientation
PRINTED = [
    # object, qty, material, orientation note
    ('Tray', 1, 'ASA or PETG', 'floor down, as assembled; no supports'),
    ('Lid', 1, 'ASA or PETG', 'plate down; gusset carries socket; tree supports under socket sides'),
    ('Wheel', 4, 'TPU 95A (or PETG)', 'axis vertical'),
    ('Axle', 4, 'PETG/ASA, 100% infill or 6 walls', 'lying on its flat (layers along the axle)'),
    ('WheelRetainer', 4, 'PETG', 'flat'),
    ('WheelCover', 4, 'PETG', 'face plate down, skirt up'),
    ('AxleLockPin', 4, 'PETG', 'lying on its flat'),
    ('RakeLockPin', 3, 'PETG', 'lying on its flat'),
    ('NozzleRestrictor', 0, 'PETG/ASA', 'optional, as needed: shank end down'),
    ('NozzleDeflector', 0, 'PETG/ASA', 'optional, as needed: shank end down'),
    ('NozzleFan', 0, 'PETG/ASA', 'optional, as needed: shank end down'),
    ('NozzleBlank', 0, 'PETG/ASA', 'optional, as needed: shank end down'),
    ('RakeSegment', 3, 'TPU 95A', 'upside down: backbone top on bed, tines up'),
]


def print_shape(doc, name):
    shp = doc.getObject(name).Shape.copy()
    if name == 'Wheel':
        shp.rotate(V(), V(0, 1, 0), -90)
    elif name in ('AxleLockPin', 'RakeLockPin'):
        shp.rotate(V(), V(1, 0, 0), 90)
    elif name == 'RakeSegment':
        shp.rotate(V(), V(0, 1, 0), 180)
    bb = shp.optimalBoundingBox()
    shp.translate(V(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, -bb.ZMin))
    return shp


def _bed_contact(shp):
    return sum(f.Area for f in shp.Faces if f.BoundBox.ZMax < 0.01)


# ---------------------------------------------------------------- checks
def _q(sheet, alias):
    v = sheet.get(alias)
    return float(v.Value) if hasattr(v, 'Value') else float(v)


def validate_geometry(doc):
    s = doc.Params
    r = {'parts': {}}
    bed_x, bed_y, max_z = _q(s, 'BedX'), _q(s, 'BedY'), _q(s, 'MaxZ')
    total_mass = 0.0
    density = {'TPU': 1.21, 'ASA': 1.07, 'PETG': 1.27}
    for name, qty, mat, _ in PRINTED:
        src = doc.getObject(name).Shape
        assert src.isValid(), name + ' invalid'
        assert len(src.Solids) == 1, f'{name}: {len(src.Solids)} solids'
        slivers = [f for f in src.Faces if f.Area < 0.05]
        assert not slivers, f'{name}: {len(slivers)} sliver faces'
        shp = print_shape(doc, name)
        bb = shp.optimalBoundingBox()
        fits = (bb.XLength <= bed_x and bb.YLength <= bed_y) or (bb.XLength <= bed_y and bb.YLength <= bed_x)
        assert fits and bb.ZLength <= max_z, f'{name} does not fit the bed: {bb}'
        contact = _bed_contact(shp)
        assert contact > 10, f'{name}: only {contact:.1f} mm2 on the bed'
        g = src.Volume / 1000 * density[mat.split()[0].split('/')[0]]
        total_mass += g * qty
        r['parts'][name] = dict(qty=qty, print_bbox_mm=[round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
                                bed_contact_mm2=round(contact), solid_mass_g_each=round(g, 1))
    # hex flats must be horizontal (pin passes flat-to-flat)
    # branding: logo is one connected solid, and both clear the elbow and screw holes
    assert len(doc.LogoEmboss.Shape.Solids) == 1, f'logo has {len(doc.LogoEmboss.Shape.Solids)} islands'
    for nm in ('NameEmboss', 'LogoEmboss'):
        shp = doc.getObject(nm).Shape
        clear = min([shp.distToShape(doc.LidElbowFillet.Shape.common(
            Part.makeBox(400, 400, 1, V(-200, -200, _q(s, 'BodyTop') + 0.5))))[0]] +
            [shp.distToShape(o.Shape)[0] for o in doc.Objects if o.Name.startswith('LidScrewHole')])
        assert clear > 2, f'{nm} only {clear:.1f} mm from the elbow/screw holes'
        bb = shp.BoundBox
        r['parts'].setdefault('Lid', {})[f'{nm}_mm'] = [round(bb.XLength, 1), round(bb.YLength, 1)]
    pocket = doc.AxlePocketRUp.Shape.BoundBox
    assert abs(pocket.ZLength - (_q(s, 'AxleHex') + _q(s, 'HexClearance'))) < 0.05, 'hex pocket orientation'

    # air path: the void inside the shell (plus 3 mm jet stubs outside) must be one volume
    tray, lid = doc.Tray.Shape, doc.Lid.Shape
    void = doc.AirPathEnvelope.Shape.cut(tray).cut(lid)
    for o in doc.Objects:          # blind screw pilots in the rear bosses sit inside the envelope
        if o.Name.startswith('ScrewPilot'):
            void = void.cut(o.Shape)
    vs = [v for v in void.Solids if v.Volume > 1]
    assert len(vs) == 1, f'air path split into {len(vs)} volumes ' + str([round(v.Volume) for v in vs])
    for n in ('AxlePocketRUp', 'LugPinHoleRUp', 'ScrewPilot0', 'ScrewPilot4', 'RailHole1_2'):
        v = doc.getObject(n).Shape.common(doc.CheckCavity.Shape).Volume
        assert v < 1e-6, f'{n} breaks into the plenum ({v:.2f} mm3)'

    # interference between every pair of assembled solids
    names = ['Tray', 'Lid', 'PVCPipeStub'] + [o.Name for o in doc.Objects if o.TypeId == 'App::Link']
    shapes = {n: doc.getObject(n).Shape for n in names}
    clashes = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if not shapes[a].BoundBox.intersect(shapes[b].BoundBox):
                continue
            v = shapes[a].common(shapes[b]).Volume
            if v > 1e-3:
                clashes[f'{a}/{b}'] = round(v, 3)
    ribs = {k: v for k, v in clashes.items() if k.startswith('Tray/DemoNozzle')
            or (k.split('/')[0].startswith('Wheel') and k.split('/')[1].startswith('Cover'))
            or (k.split('/')[0].startswith('Cover') and k.split('/')[1].startswith('Wheel'))}
    clashes = {k: v for k, v in clashes.items() if k not in ribs}
    assert not clashes, clashes
    assert all(v < 5 for v in ribs.values()), f'press fit too tight: {ribs}'
    cover_fits = [k for k in ribs if 'Cover' in k]
    assert len(cover_fits) == 4, f'every wheel cover should grip its wheel: {cover_fits}'
    pin_gap = _q(s, 'LockPinHole') - _q(s, 'AxlePinDiameter')
    assert pin_gap >= 0.5, f'axle pin clearance only {pin_gap:.2f} mm'
    r['axle_pin_diametral_clearance_mm'] = round(pin_gap, 2)
    r['interference'] = 'none (except intended crush-rib press fit)'
    r['insert_crush_rib_overlap_mm3'] = ribs
    for n in [k for k in names if k.startswith('DemoNozzle')]:
        bb = shapes[n].optimalBoundingBox()
        assert bb.ZMin > 5, f'{n} too close to roof'

    wheels = [shapes[n] for n in names if n.startswith('Wheel')]
    wheel_min = min(w.optimalBoundingBox().ZMin for w in wheels)
    gap_req = _q(s, 'WheelSpacingGap')
    for side in ('R', 'L'):
        gap = shapes[f'Wheel{side}Up'].distToShape(shapes[f'Wheel{side}Down'])[0]
        assert gap >= gap_req - 0.01, f'wheel gap {gap:.2f} < {gap_req}'
    r['wheel_gap_mm'] = round(gap, 2)
    lug = doc.LugRUp.Shape.BoundBox
    assert lug.YMax <= _q(s, 'BodyDepth') / 2 - _q(s, 'CornerRadius'), 'axle lug overhangs the body corner'
    assert abs(wheel_min) < 0.01, f'wheels do not sit on roof ({wheel_min})'
    segs = [shapes[n] for n in names if n.startswith('Segment')]
    r['rake_tip_z_nominal'] = round(min(x.optimalBoundingBox().ZMin for x in segs), 2)
    r['rake_tip_z_range'] = [round(r['rake_tip_z_nominal'] - _q(s, 'RakeAdjustStep'), 2),
                             round(r['rake_tip_z_nominal'] + _q(s, 'RakeAdjustStep'), 2)]
    r['tray_underside_z'] = round(tray.optimalBoundingBox().ZMin, 2)
    r['pipe_min_z'] = round(shapes['PVCPipeStub'].optimalBoundingBox().ZMin, 2)
    r['pole_axis_height'] = round(_q(s, 'BendExitZ'), 1)
    ang = math.radians(_q(s, 'NozzleAngle'))
    r['jet_roof_impact_y'] = round(-_q(s, 'BodyDepth') / 2 - _q(s, 'JetExitZ') / math.tan(ang), 1)
    r['jet_to_pipe_area_ratio'] = round(_q(s, 'JetToPipeAreaRatio'), 2)
    pipe_a = _q(s, 'PipeArea')
    r['area_ratio_all_restrictors'] = round(_q(s, 'NozzleCount') * math.pi * _q(s, 'RestrictorBore') ** 2 / 4 / pipe_a, 2)
    r['area_ratio_all_fans'] = round(_q(s, 'NozzleCount') * _q(s, 'FanSlotWidth') * _q(s, 'FanSlotLength') / pipe_a, 2)
    asm_bb = Part.makeCompound([shapes[n] for n in names if n != 'PVCPipeStub']).optimalBoundingBox()
    r['head_envelope_mm'] = [round(asm_bb.XLength, 1), round(asm_bb.YLength, 1), round(asm_bb.ZLength, 1)]
    r['printed_mass_100pct_g'] = round(total_mass)
    return r


# ---------------------------------------------------------------- 3MF print plates
# (part, x, y, rotate 90 deg about Z) in bed coordinates, origin at the bed's front-left
# corner.  Nozzle inserts are optional and deliberately left off these plates.
PLATES = [
    ('Plate1_Tray_ASA', 'ASA (or PETG)', [('Tray', 160, 160, False)]),
    ('Plate2_Lid_ASA', 'ASA (or PETG)', [('Lid', 160, 160, False)]),
    ('Plate3_Wheels_RakeSegments_TPU', 'TPU 95A',
     [('Wheel', 55, 60, False), ('Wheel', 145, 60, False), ('Wheel', 55, 150, False), ('Wheel', 145, 150, False),
      ('RakeSegment', 225, 105, True), ('RakeSegment', 255, 105, True), ('RakeSegment', 285, 105, True)]),
    ('Plate4_Axles_Retainers_RakePins_PETG', 'PETG',
     [('Axle', 110, 130, False), ('Axle', 110, 160, False), ('Axle', 110, 190, False), ('Axle', 110, 220, False),
      ('WheelRetainer', 160, 135, False), ('WheelRetainer', 185, 135, False),
      ('WheelRetainer', 160, 175, False), ('WheelRetainer', 185, 175, False),
      ('RakeLockPin', 210, 160, False), ('RakeLockPin', 225, 160, False), ('RakeLockPin', 240, 160, False)]),
    # also the refit plate for already-printed heads: looser axle pins + wheel recess covers
    ('Plate5_AxlePins_WheelCovers_PETG', 'PETG',
     [('WheelCover', 50, 50, False), ('WheelCover', 125, 50, False),
      ('WheelCover', 50, 125, False), ('WheelCover', 125, 125, False),
      ('AxleLockPin', 180, 60, False), ('AxleLockPin', 195, 60, False),
      ('AxleLockPin', 210, 60, False), ('AxleLockPin', 225, 60, False)]),
]

# Extra single-purpose plates for other printers (not counted against the build quantities).
# Bambu A1: 256 x 256 mm bed.
EXTRA_PLATES = [
    ('Plate_A1_AxleLockPins_PETG', 'PETG', 256, 256,
     [('AxleLockPin', 128 + 14 * (k - 1.5), 128, False) for k in range(4)]),
]


def _write_3mf(path, objects, items, plate_name):
    """Minimal 3MF core file: one mesh resource per distinct part, one build item
    per copy (3MF row-vector transforms, millimetres)."""
    import zipfile
    from xml.sax.saxutils import escape
    res, build = [], []
    for oid, (name, mesh) in enumerate(objects, start=1):
        pts, tris = mesh.Topology
        v = ''.join(f'<vertex x="{p.x:.4f}" y="{p.y:.4f}" z="{p.z:.4f}"/>' for p in pts)
        t = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
        res.append(f'<object id="{oid}" name="{escape(name)}" type="model"><mesh><vertices>{v}</vertices>'
                   f'<triangles>{t}</triangles></mesh></object>')
    for oid, x, y, rot in items:
        m = '0 1 0 -1 0 0 0 0 1' if rot else '1 0 0 0 1 0 0 0 1'
        build.append(f'<item objectid="{oid}" transform="{m} {x:.3f} {y:.3f} 0"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{escape(plate_name)}</metadata><metadata name="Application">FreeCAD generate_roof_head.py</metadata>'
             f'<resources>{"".join(res)}</resources><build>{"".join(build)}</build></model>')
    types = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', types)
        z.writestr('_rels/.rels', rels)
        z.writestr('3D/3dmodel.model', model)


def export_print_plates(doc, out):
    summary = _export_plates(doc, out, [(p, m, None, None, l) for p, m, l in PLATES], count=True)
    summary += _export_plates(doc, out, EXTRA_PLATES, count=False)
    (out / 'print' / 'plates.json').write_text(json.dumps(summary, indent=2) + '\n')
    return summary


def _export_plates(doc, out, plates, count):
    """Write one 3MF per plate; checks every copy is on the bed with >= 3 mm spacing
    and that each plate holds the full quantity of its parts."""
    s = doc.Params
    bed_x, bed_y = _q(s, 'BedX'), _q(s, 'BedY')
    qty = {name: n for name, n, _, _ in PRINTED}
    placed = {}
    summary = []
    for plate, material, pbx, pby, layout in plates:
        if pbx:
            bed_x, bed_y = pbx, pby
        else:
            bed_x, bed_y = _q(s, 'BedX'), _q(s, 'BedY')
        meshes, ids, items, boxes = [], {}, [], []
        for name, x, y, rot in layout:
            if name not in ids:
                shp = print_shape(doc, name)
                mesh = MeshPart.meshFromShape(Shape=shp, LinearDeflection=0.05,
                                              AngularDeflection=math.radians(8), Relative=False)
                assert mesh.isSolid() and not mesh.hasNonManifolds(), f'{name}: bad mesh'
                meshes.append((name, mesh))
                ids[name] = (len(meshes), shp.optimalBoundingBox())
            oid, bb = ids[name]
            w, d = (bb.YLength, bb.XLength) if rot else (bb.XLength, bb.YLength)
            box = (x - w / 2, y - d / 2, x + w / 2, y + d / 2)
            assert box[0] >= 0 and box[1] >= 0 and box[2] <= bed_x and box[3] <= bed_y, f'{plate}: {name} off the bed {box}'
            for other in boxes:
                gap = max(other[0] - box[2], box[0] - other[2], other[1] - box[3], box[1] - other[3])
                assert gap >= 3, f'{plate}: {name} at ({x},{y}) is {gap:.1f} mm from a neighbour'
            boxes.append(box)
            items.append((oid, x, y, rot))
            placed[name] = placed.get(name, 0) + 1
        path = out / 'print' / f'{plate}.3mf'
        _write_3mf(path, meshes, items, plate)
        summary.append(dict(file=f'print/{plate}.3mf', material=material,
                            parts={n: sum(1 for l in layout if l[0] == n) for n in dict.fromkeys(l[0] for l in layout)}))
    for name, n in (qty.items() if count else ()):
        if n:                                   # optional nozzle inserts (qty 0) are not plated
            assert placed.get(name) == n, f'{name}: {placed.get(name, 0)} on plates, need {n}'
    return summary


def _export_step(shapes, path):
    Part.makeCompound(shapes).exportStep(str(path))


def export_model(doc, output_dir=None):
    out = Path(output_dir) if output_dir else ROOT / 'exports'
    (out / 'print').mkdir(parents=True, exist_ok=True)
    report = validate_geometry(doc)
    doc.saveAs(str(out / 'RoofCleanerHead.FCStd'))
    asm = [o.Shape for o in doc.Objects if o.TypeId == 'App::Link'] + [doc.Tray.Shape, doc.Lid.Shape, doc.PVCPipeStub.Shape]
    _export_step(asm, out / 'RoofCleanerHead_Assembly.step')
    manifest = []
    for name, qty, mat, orient in PRINTED:
        shp = print_shape(doc, name)
        _export_step([shp], out / 'print' / f'{name}.step')
        mesh = MeshPart.meshFromShape(Shape=shp, LinearDeflection=0.05,
                                      AngularDeflection=math.radians(8), Relative=False)
        if not mesh.isSolid() or mesh.hasNonManifolds():
            raise ValueError(f'{name}: mesh is not closed/manifold')
        mesh.write(str(out / 'print' / f'{name}.stl'))
        manifest.append(dict(file=f'print/{name}.stl', qty=qty or 'optional, 0-NozzleCount', material=mat, orientation=orient))
    (out / 'print' / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    report['print_plates'] = export_print_plates(doc, out)
    (out / 'geometry-validation.json').write_text(json.dumps(report, indent=2) + '\n')
    for old in ('ManifoldBody', 'RakeComb', 'Wheel'):
        for ext in ('stl', 'step'):
            f = out / f'{old}.{ext}'
            if f.exists():
                f.unlink()
    print('EXPORTED', out)
    print(json.dumps(report, indent=2))
    return report
