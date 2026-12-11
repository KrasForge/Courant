# Read a STEP assembly with XCAF: every solid with its label path, colour and world transform,
# tessellated, cached to an npz per solid group.
import sys, json, pickle, numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType, XCAFDoc_ColorTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_REVERSED
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.IFSelect import IFSelect_RetDone
src, out = sys.argv[1], sys.argv[2]
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True)
assert r.ReadFile(src) == IFSelect_RetDone; r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
def name(l):
    a = TDataStd_Name()
    return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else ''
def color(l, shape=None):
    c = Quantity_Color()
    for t in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
        if XCAFDoc_ColorTool.GetColor_s(l, t, c): return (c.Red(), c.Green(), c.Blue())
        if shape is not None and ct.GetColor(shape, t, c): return (c.Red(), c.Green(), c.Blue())
    return None
parts = []
def tess(shape, loc, path, col):
    BRepMesh_IncrementalMesh(shape, 0.05, False, 0.35, True)
    V=[]; F=[]; n=0
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current()); l = TopLoc_Location(); tri = BRep_Tool.Triangulation_s(f, l)
        if tri is not None:
            tr = l.Transformation()
            pts = np.array([[*tri.Node(i).Transformed(tr).Coord()] for i in range(1, tri.NbNodes()+1)])
            idx = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles()+1)]) - 1
            if f.Orientation() == TopAbs_REVERSED: idx = idx[:, ::-1]
            V.append(pts); F.append(idx + n); n += len(pts)
        ex.Next()
    if V:
        V = np.vstack(V); 
        if not loc.IsIdentity(): 
            t = loc.Transformation(); M = np.array([[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)])
            V = V @ M[:, :3].T + M[:, 3]
        parts.append(dict(path=path, color=col, V=V.astype(np.float32), F=np.vstack(F).astype(np.int32)))
def walk(l, loc, path, inherited):
    nm = name(l); col = color(l) or inherited
    if st.IsReference_s(l):
        ref = TDF_Label(); st.GetReferredShape_s(l, ref)
        walk(ref, loc.Multiplied(st.GetLocation_s(l)), path + [nm], col); return
    if st.IsAssembly_s(l):
        seq = TDF_LabelSequence(); st.GetComponents_s(l, seq)
        for i in range(1, seq.Length()+1): walk(seq.Value(i), loc, path + [nm], col)
        return
    shape = st.GetShape_s(l)
    ex = TopExp_Explorer(shape, TopAbs_SOLID); k = 0
    while ex.More():
        s = ex.Current(); c = color(l, s) or col
        tess(s, loc, path + [nm, f"solid{k}"], c); k += 1; ex.Next()
    if k == 0: tess(shape, loc, path + [nm], col)
roots = TDF_LabelSequence(); st.GetFreeShapes(roots)
for i in range(1, roots.Length()+1): walk(roots.Value(i), TopLoc_Location(), [], None)
pickle.dump(parts, open(out, 'wb'))
import collections
print(len(parts), 'solids', sum(len(p['F']) for p in parts), 'triangles')
top = collections.Counter(' / '.join(x for x in p['path'][:3] if x) for p in parts)
for k, v in top.most_common(60): print(f'{v:5} {k[:120]}')
cols = collections.Counter(tuple(round(c, 2) for c in p['color']) if p['color'] else None for p in parts)
print('colours', cols.most_common(15))
