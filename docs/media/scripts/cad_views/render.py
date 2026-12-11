# Render the RADIAN assembly with the camera set of the P1 CAD views.
import os, sys, json, pickle, re, numpy as np
os.environ.setdefault('PYOPENGL_PLATFORM', 'egl')
import trimesh, pyrender
from PIL import Image, ImageDraw, ImageFont
P = pickle.load(open(os.environ.get('PARTS', 'parts.pkl'), 'rb'))
BG = np.array([241, 241, 240]) / 255
AMB = float(os.environ.get('AMB', 0.45)); K1 = float(os.environ.get('K1', 0.62)); K2 = float(os.environ.get('K2', 0.12))
# Fixed world lights (towards the light): from above and slightly in front, and a weak one from the left.
EDGE_MM = float(os.environ.get('EDGE_MM', 1.2)); EDGE_DARK = float(os.environ.get('EDGE_DARK', 0.65))
HEAD = float(os.environ.get('HEAD', 0.5)); CREASE = float(os.environ.get('CREASE', 0.6)); CAM_F = np.array([0, 0, -1.0])
L1 = np.array([-0.3, -0.5, 1.0]); L1 /= np.linalg.norm(L1)
L2 = np.array([-1.0, -0.2, 0.3]); L2 /= np.linalg.norm(L2)
def group(name):
    if name.startswith(('CASE_desktop_dock', 'CASE_dock_nuts')): return 'dock'
    if name.startswith(('PANEL_BOARD', 'P_')): return 'panelboard'
    if name.startswith(('MAIN_BOARD', 'M_')): return 'mainboard'
    if name.startswith(('CASE_corner', 'CASE_spacers', 'CASE_rear_guard')): return 'frame'
    return 'front'
# Coplanar engraving and markers sit 0.05 mm proud for rendering only (avoids z-fighting).
NUDGE = ('CASE_engraving', 'CASE_patch_ink', 'CASE_mode_ink', 'CASE_accent', 'CASE_P1_markers')
METAL = ('nut', 'screw', 'standoff', 'spacer', 'shim', 'MOLEX', 'WURTH')
EXPLODE = {'front': 58.0, 'panelboard': 26.0, 'frame': 0.0, 'mainboard': 0.0, 'dock': -46.0}
MODES = {'desktop': {'dock', 'front', 'panelboard', 'mainboard', 'frame'},
         'module': {'front', 'panelboard', 'mainboard', 'frame'},
         'exploded': {'dock', 'front', 'panelboard', 'mainboard', 'frame'},
         'internal': {'panelboard', 'mainboard', 'frame'},
         'board': {'panelboard', 'mainboard'}}
def to_linear(c):
    # XCAF stores linear RGB; the renderer writes its result without a display transform, so the
    # base colour is given in sRGB to show the CAD colours as designed.
    c = np.array(c if c else (0.13, 0.13, 0.13), float)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)
def scene_for(mode, focus=None):
    global CAM_F
    sc = pyrender.Scene(bg_color=np.r_[BG, 1.0])
    pts = []
    for p in P:
        name = p['path'][1] if len(p['path']) > 1 else p['path'][0]
        g = group(name)
        if g not in MODES[mode]: continue
        V = p['V'].copy()
        if name.startswith(NUDGE): V[:, 2] += 0.05
        if mode == 'exploded': V[:, 2] += EXPLODE[g]
        base = to_linear(p['color'])
        tm = trimesh.Trimesh(V, p['F'], process=False)
        n = tm.face_normals
        shade = AMB + K1 * np.clip(n @ L1, 0, None) + K2 * np.clip(n @ L2, 0, None) + HEAD * np.clip(n @ (-CAM_F), 0, None) * (1 - np.clip(n @ L1, 0, 1)) ** 2
        if any(k.lower() in name.lower() for k in METAL): shade = shade * 1.08
        fc = np.clip(base[None, :] * shade[:, None], 0, 1)
        # Unshared vertices, so every face keeps its own flat colour.
        Vf = V[p['F']].reshape(-1, 3); Ff = np.arange(len(Vf)).reshape(-1, 3)
        vc = np.repeat(fc, 3, axis=0)
        tm2 = trimesh.Trimesh(Vf, Ff, vertex_colors=np.c_[(vc * 255).astype(np.uint8), np.full(len(vc), 255, np.uint8)], process=False)
        sc.add(pyrender.Mesh.from_trimesh(tm2, smooth=False))
        if focus is None or name.startswith(tuple(focus)): pts.append(V)
    return sc, np.vstack(pts)
def look(direction, up):
    f = -np.asarray(direction, float); f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    return r, u, f
def render(view, out, ss=2, margin=0.07, preview=None):
    global CAM_F
    CAM_F = look(view['direction'], view['up'])[2]
    sc, pts = scene_for(view['mode'], view.get('focus'))
    margin = view.get('margin', margin)
    W, H = view['image_size']
    if preview: W, H = W // preview, H // preview
    r, u, f = look(view['direction'], view['up'])
    if view.get('target_override'):
        c = np.array(view['target_override']); half = view['half_height']
        ymag = half; xmag = ymag * W / H
    else:
        x, y = pts @ r, pts @ u
        cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
        c = pts.mean(0); c = c - (c @ r) * r - (c @ u) * u + cx * r + cy * u
        ymag = max((y.max() - y.min()) / 2, (x.max() - x.min()) / 2 * H / W) * (1 + margin)
        xmag = ymag * W / H
    eye = c - f * 600
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = r, u, -f, eye
    sc.add(pyrender.OrthographicCamera(xmag=xmag, ymag=ymag, znear=1, zfar=2000), pose=M)
    rr = pyrender.OffscreenRenderer(W * ss, H * ss)
    img, depth = rr.render(sc, flags=pyrender.RenderFlags.SKIP_CULL_FACES | pyrender.RenderFlags.FLAT)
    rr.delete()
    # Outlines where depth jumps (silhouettes and overlapping parts), like the P1 set.
    d = np.where(depth > 0, depth, depth[depth > 0].max() * 1.5 if (depth > 0).any() else 1)
    jump = np.zeros(d.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        s = np.roll(np.roll(d, dy, 0), dx, 1)
        jump |= np.abs(d - s) > EDGE_MM
    # Creases: sharp change of surface slope inside one part (depth second derivative).
    lap = np.abs(np.roll(d, 1, 0) + np.roll(d, -1, 0) - 2 * d) + np.abs(np.roll(d, 1, 1) + np.roll(d, -1, 1) - 2 * d)
    px_mm = 2 * ymag / d.shape[0]
    crease = (lap > CREASE * px_mm) & ~jump & (depth > 0)
    line = jump | np.roll(jump, 1, 0) | np.roll(jump, 1, 1)
    img = img.astype(np.float32)
    lum = img.mean(2)
    dark = lum < 45
    ink = np.where(dark[..., None], np.array([92, 98, 90], np.float32), np.array([18, 20, 18], np.float32))
    img[line] = img[line] * (1 - EDGE_DARK) + ink[line] * EDGE_DARK
    cr = crease & dark
    img[cr] = img[cr] * 0.55 + ink[cr] * 0.45
    img = img.clip(0, 255).astype(np.uint8)
    # Transparent background: geometry and its outline are opaque; downsampling in
    # premultiplied alpha keeps the antialiased silhouette free of background fringes.
    alpha = np.where((depth > 0) | line, 255, 0).astype(np.uint8)
    im = Image.fromarray(np.dstack([img, alpha]), 'RGBA').convert('RGBa').resize((W, H), Image.LANCZOS).convert('RGBA')
    im.save(out, optimize=True)
    return im
if __name__ == '__main__':
    views = json.load(open(sys.argv[1])); pv = int(sys.argv[3]) if len(sys.argv) > 3 else None
    for v in views:
        if len(sys.argv) > 2 and sys.argv[2] not in ('all', v['id']): continue
        render(v, f"out/{v['id']}.png", preview=pv); print('rendered', v['id'])
