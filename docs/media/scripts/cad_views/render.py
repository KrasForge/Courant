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
XRAY_INSIDE = {'panelboard', 'mainboard', 'frame'}
XRAY_SHELL = {'dock', 'front'}
MODES['xray'] = XRAY_INSIDE | XRAY_SHELL
def scene_for(groups, mode, focus=None):
    sc = pyrender.Scene(bg_color=np.r_[BG, 1.0])
    pts = []
    for p in P:
        name = p['path'][1] if len(p['path']) > 1 else p['path'][0]
        g = group(name)
        if g not in groups: continue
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
    return sc, (np.vstack(pts) if pts else np.zeros((0, 3)))
def look(direction, up):
    f = -np.asarray(direction, float); f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    return r, u, f
def frame(view, pts, W, H, margin):
    r, u, f = look(view['direction'], view['up'])
    x, y = pts @ r, pts @ u
    cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
    c = pts.mean(0); c = c - (c @ r) * r - (c @ u) * u + cx * r + cy * u
    ymag = max((y.max() - y.min()) / 2, (x.max() - x.min()) / 2 * H / W) * (1 + margin)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = r, u, -f, c - f * 600
    return M, ymag * W / H, ymag
def layer(sc, cam, W, H, ss):
    """Flat-shaded colour, depth (0 = empty), outline and crease masks at ss x size."""
    M, xmag, ymag = cam
    sc.add(pyrender.OrthographicCamera(xmag=xmag, ymag=ymag, znear=1, zfar=2000), pose=M)
    rr = pyrender.OffscreenRenderer(W * ss, H * ss)
    img, depth = rr.render(sc, flags=pyrender.RenderFlags.SKIP_CULL_FACES | pyrender.RenderFlags.FLAT)
    rr.delete()
    # pyrender applies its perspective depth formula to orthographic cameras too; undo it
    # so depth is the true distance in mm (znear 1, zfar 2000).
    depth = np.where(depth > 0, 2001.0 - 2000.0 / np.where(depth > 0, depth, 1.0), 0.0)
    # Outlines where depth jumps (silhouettes and overlapping parts), like the P1 set.
    d = np.where(depth > 0, depth, depth[depth > 0].max() * 1.5 if (depth > 0).any() else 1)
    jump = np.zeros(d.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        s = np.roll(np.roll(d, dy, 0), dx, 1)
        jump |= np.abs(d - s) > EDGE_MM
    # Creases: sharp change of surface slope inside one part (depth second derivative).
    lap = np.abs(np.roll(d, 1, 0) + np.roll(d, -1, 0) - 2 * d) + np.abs(np.roll(d, 1, 1) + np.roll(d, -1, 1) - 2 * d)
    crease = (lap > CREASE * (2 * ymag / d.shape[0])) & ~jump & (depth > 0)
    line = jump | np.roll(jump, 1, 0) | np.roll(jump, 1, 1)
    return img.astype(np.float32), depth, line, crease
def ink_lines(img, line, crease):
    dark = img.mean(2) < 45
    ink = np.where(dark[..., None], np.array([92, 98, 90], np.float32), np.array([18, 20, 18], np.float32))
    img[line] = img[line] * (1 - EDGE_DARK) + ink[line] * EDGE_DARK
    cr = crease & dark
    img[cr] = img[cr] * 0.55 + ink[cr] * 0.45
    return img
SKIP_EDGES = ('CASE_engraving', 'CASE_patch_ink', 'CASE_mode_ink', 'CASE_accent', 'CASE_P1_markers', 'CASE_screw', 'CASE_dock_nuts')
def feature_edges(groups, cam, dep, Wp, Hp, ss, angle=25.0, step=0.6):
    from PIL import ImageDraw
    M, xmag, ymag = cam; r, u, f = M[:3, 0], M[:3, 1], -M[:3, 2]; c = M[:3, 3] + 600 * f
    segs = []
    for p in P:
        name = p['path'][1]
        if group(name) not in groups or name.startswith(SKIP_EDGES): continue
        tm = trimesh.Trimesh(p['V'], p['F'], process=True)
        if len(tm.faces) < 4: continue
        sharp = tm.face_adjacency_angles > np.radians(angle)
        e = tm.vertices[tm.face_adjacency_edges[sharp]]
        if len(e): segs.append(e)
    if not segs: return np.zeros((Hp, Wp), bool), np.zeros((Hp, Wp), bool)
    S = np.vstack(segs)  # (n, 2, 3)
    # Subdivide so each piece gets its own visibility test.
    L = np.linalg.norm(S[:, 1] - S[:, 0], axis=1); k = np.maximum(1, np.ceil(L / step)).astype(int)
    idx = np.repeat(np.arange(len(S)), k); off = np.arange(k.sum()) - np.repeat(np.cumsum(k) - k, k)
    t0 = off / np.repeat(k, k); t1 = (off + 1) / np.repeat(k, k)
    A = S[idx, 0] + (S[idx, 1] - S[idx, 0]) * t0[:, None]; B = S[idx, 0] + (S[idx, 1] - S[idx, 0]) * t1[:, None]
    def proj(X):
        d = X - c
        return (d @ r / xmag * 0.5 + 0.5) * Wp, (0.5 - d @ u / ymag * 0.5) * Hp, 600 + d @ f
    ax, ay, az = proj(A); bx, by, bz = proj(B)
    mx, my, mz = (ax + bx) / 2, (ay + by) / 2, (az + bz) / 2
    ix = np.clip(mx.astype(int), 0, Wp - 1); iy = np.clip(my.astype(int), 0, Hp - 1)
    di = dep[iy, ix]; hidden = (di > 0) & (mz > di + 0.3)
    out = []
    for sel in (~hidden, hidden):
        im = Image.new('L', (Wp, Hp), 0); dr = ImageDraw.Draw(im)
        for x0, y0, x1, y1 in zip(ax[sel], ay[sel], bx[sel], by[sel]): dr.line((x0, y0, x1, y1), fill=255, width=max(2, ss + 1))
        out.append(np.asarray(im) > 0)
    return out[0], out[1]
def grow(m): return m | np.roll(m, 1, 0) | np.roll(m, 1, 1) | np.roll(np.roll(m, 1, 0), 1, 1)
XRAY_FILL = float(os.environ.get('XRAY_FILL', 0.34)); XRAY_EDGE = float(os.environ.get('XRAY_EDGE', 0.85))
def render(view, out, ss=2, margin=0.07, preview=None):
    global CAM_F
    CAM_F = look(view['direction'], view['up'])[2]
    mode = view['mode']; margin = view.get('margin', margin)
    W, H = view['image_size']
    if preview: W, H = W // preview, H // preview
    if mode != 'xray':
        sc, pts = scene_for(MODES[mode], mode, view.get('focus'))
        img, depth, line, crease = layer(sc, frame(view, pts, W, H, margin), W, H, ss)
        img = ink_lines(img, line, crease)
        alpha = np.where((depth > 0) | line, 1.0, 0.0)
    else:
        # See-through case: inside parts solid; the shell as tinted glass with its edges,
        # laid over them only where the shell surface is nearer than the inside part.
        _, pts = scene_for(MODES['xray'], mode)
        cam = frame(view, pts, W, H, margin)
        sci, _ = scene_for(XRAY_INSIDE, mode); img, dep, line, crease = layer(sci, cam, W, H, ss)
        img = ink_lines(img, line, crease); alpha = np.where((dep > 0) | line, 1.0, 0.0)
        scs, _ = scene_for(XRAY_SHELL, mode); simg, sdep, sline, screase = layer(scs, cam, W, H, ss)
        front = (sdep > 0) & ((dep == 0) | (sdep < dep))
        # Far walls: the same shell seen from the opposite side, mirrored back; its depth
        # converts to the front camera's (eyes 1200 mm apart along the view axis).
        M, xm, ym = cam; Mb = M.copy(); Mb[:3, 0] = -M[:3, 0]; Mb[:3, 2] = -M[:3, 2]; Mb[:3, 3] = M[:3, 3] + 1200 * CAM_F
        scb, _ = scene_for(XRAY_SHELL, mode); _, bdep, bline, bcrease = layer(scb, (Mb, xm, ym), W, H, ss)
        bdep, bline, bcrease = bdep[:, ::-1], bline[:, ::-1], bcrease[:, ::-1]
        bfront = np.where(bdep > 0, 1200 - bdep, 0)
        far_edge = grow(bline | bcrease) & (bdep > 0) & ((dep == 0) | (bfront < dep))
        glass = simg * 0.65 + 70
        a = np.where(front, XRAY_FILL, 0.0)
        edge = grow(sline | screase) & (front | (sdep == 0))
        a = np.where(far_edge, np.maximum(a, XRAY_EDGE * 0.45), a)
        a = np.where(edge, XRAY_EDGE, a)
        # Sharp edges of the shell (fillets have none), projected and depth-tested against the
        # inside parts: solid where in front, faint where an inside part hides them.
        fe_front, fe_hidden = feature_edges(XRAY_SHELL, cam, dep, img.shape[1], img.shape[0], ss)
        a = np.where(fe_hidden, np.maximum(a, XRAY_EDGE * 0.4), a)
        a = np.where(fe_front, XRAY_EDGE, a)
        glass[edge | far_edge | fe_front | fe_hidden] = np.array([24, 27, 24], np.float32)
        out_a = a + alpha * (1 - a)
        img = np.where(out_a[..., None] > 0, (glass * a[..., None] + img * alpha[..., None] * (1 - a[..., None])) / np.maximum(out_a, 1e-6)[..., None], img)
        alpha = out_a
    img = img.clip(0, 255).astype(np.uint8)
    # Transparent background; downsampling in premultiplied alpha keeps the antialiased
    # silhouette free of background fringes.
    im = Image.fromarray(np.dstack([img, (alpha * 255).astype(np.uint8)]), 'RGBA').convert('RGBa').resize((W, H), Image.LANCZOS).convert('RGBA')
    im.save(out, optimize=True)
    return im
if __name__ == '__main__':
    views = json.load(open(sys.argv[1])); pv = int(sys.argv[3]) if len(sys.argv) > 3 else None
    for v in views:
        if len(sys.argv) > 2 and sys.argv[2] not in ('all', v['id']): continue
        render(v, f"out/{v['id']}.png", preview=pv); print('rendered', v['id'])
