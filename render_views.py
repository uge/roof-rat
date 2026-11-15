# Renders docs/renders/*.png through the FreeCAD GUI MCP addon (XML-RPC on localhost:9875).
# Run with system python3 after build.py; FreeCAD desktop must be open with the RPC server started.
import xmlrpc.client

CODE = r'''
import FreeCAD as App, FreeCADGui as Gui
path = '/home/uge/Development/roof-cleaner-claude/exports/RoofCleanerHead.FCStd'
out = '/home/uge/Development/roof-cleaner-claude/docs/renders/'
if 'RoofCleanerHead' in App.listDocuments():
    App.closeDocument('RoofCleanerHead')
doc = App.openDocument(path)
doc.recompute()
Gui.setActiveDocument(doc.Name)
gd = Gui.getDocument(doc.Name)
shown = ('Tray', 'Lid', 'PVCPipeStub', 'RoofSurface', 'Assembly')
for o in doc.Objects:
    vis = o.Name in shown or o.TypeId == 'App::Link'
    gd.getObject(o.Name).Visibility = vis
colours = {'Tray': (0.95, 0.45, 0.10), 'Lid': (0.98, 0.60, 0.20), 'PVCPipeStub': (0.85, 0.85, 0.85),
           'RoofSurface': (0.45, 0.35, 0.30), 'Wheel': (0.12, 0.12, 0.12), 'Axle': (0.20, 0.45, 0.85),
           'WheelRetainer': (0.95, 0.85, 0.10), 'AxleLockPin': (0.10, 0.70, 0.30),
           'RakeLockPin': (0.10, 0.70, 0.30), 'RakeSegment': (0.25, 0.25, 0.30)}
for n, c in colours.items():
    gd.getObject(n).ShapeColor = c
gd.getObject('RoofSurface').Transparency = 40
gd.getObject('PVCPipeStub').Transparency = 30
v = gd.activeView()

def shot(name, orient=None, view=None):
    if view: getattr(v, view)()
    if orient: v.setCameraOrientation(orient.Q)
    v.fitAll(); v.saveImage(out + name, 1400, 1000, 'White')

Rot = App.Rotation; Vec = App.Vector
shot('iso_downhill.png', view='viewAxonometric')
shot('iso_uphill.png', orient=Rot(Vec(0, 0, 1), 160).multiply(Rot(Vec(1, 0, 0), 70)))
shot('side_profile.png', view='viewRight')
shot('bottom.png', view='viewBottom')
# close-up of one wheel corner, lid hidden
gd.getObject('RoofSurface').Visibility = False
shot('wheel_corner.png', orient=Rot(Vec(0, 0, 1), 40).multiply(Rot(Vec(1, 0, 0), 60)))
# close-up of the jet row with the demo nozzle inserts (seen from downhill, slightly below)
for n in ('NozzleRestrictor', 'NozzleDeflector', 'NozzleFan', 'NozzleBlank'):
    gd.getObject(n).ShapeColor = (0.20, 0.45, 0.85)
for o in doc.Objects:
    gd.getObject(o.Name).Visibility = o.Name in ('Tray', 'Assembly') or o.Name.startswith('DemoNozzle')
v.setCameraOrientation(Rot(Vec(0, 0, 1), -20).multiply(Rot(Vec(1, 0, 0), 80)).Q)
Gui.Selection.clearSelection()
for o in doc.Objects:
    if o.Name.startswith('DemoNozzle'):
        Gui.Selection.addSelection(doc.Name, o.Name)
v.fitAll(); Gui.SendMsgToActiveView('ViewSelection'); Gui.Selection.clearSelection()
v.saveImage(out + 'nozzle_inserts.png', 1400, 1000, 'White')
v.viewAxonometric()
# exploded view of the printed parts in their print orientation
import Part
expl = doc.addObject('Part::Feature', 'PrintLayoutPreview')
import sys
sys.path.insert(0, '/home/uge/Development/roof-cleaner-claude')
import importlib, generate_roof_head as g
importlib.reload(g)
shapes, x = [], 0.0
for name, qty, _, _ in g.PRINTED:
    s = g.print_shape(doc, name)
    bb = s.BoundBox
    s.translate(Vec(x - bb.XMin, 0, 0))
    shapes.append(s); x += bb.XLength + 15
expl.Shape = Part.makeCompound(shapes)
for o in doc.Objects:
    if o.Name != 'PrintLayoutPreview':
        gd.getObject(o.Name).Visibility = False
gd.getObject('PrintLayoutPreview').ShapeColor = (0.95, 0.45, 0.10)
shot('print_parts.png', view='viewAxonometric')
App.closeDocument(doc.Name)
print('rendered')
'''

if __name__ == '__main__':
    s = xmlrpc.client.ServerProxy('http://localhost:9875', allow_none=True)
    print(s.execute_code(CODE, 180))
