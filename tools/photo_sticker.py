# Replace drawn stickers with stickers built from real photos (config: tools/photo_stickers.json).
# Run AFTER tools/cutout.py:  python tools/photo_sticker.py <project_dir>
# Each entry: name, slug, photo, crop [x0,y0,x1,y1] (photo px), label [lines],
#   sky (remove blue sky touching the top), silhouette (photo-px polyline; keep only what is below it),
#   roads [{x, from: top|bottom}] working-px roads that ran under the old sticker,
#   erase [[x0,y0,x1,y1]] extra working-px areas to wipe (e.g. a flag poking out of the old box),
#   keep  [[x0,y0,x1,y1]] working-px areas whose dark map lines must survive the wipe,
#   lines [[x0,y0,x1,y1]] working-px map lines to redraw where the wipe removed them,
#   old_box [x,y,w,h] the drawn sticker's box (used for the wipe),
#   fit (box height follows the photo), rounded ("all" | "bottom"), open (cleanup kernel px),
#   anchors {name: [px,py] or [[px,py],...]} photo points to convert for fx.json.
import json, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

proj = sys.argv[1]
cfg = json.load(open(os.path.join(proj, "tools", "photo_stickers.json")))
stickers = json.load(open(os.path.join(proj, "stickers.json")))
base = Image.open(os.path.join(proj, "map.webp")).convert("RGB")
S = base.width // 1130
barr = np.array(base).astype(np.float32)
FONT = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
anchors_out = {}

for c in cfg:
    st = next(s for s in stickers if s["name"] == c["name"])
    obx, oby, obw, obh = c["old_box"]
    bx, by, bw, bh = c.get("left", obx), oby, c.get("width", obw), obh
    if c.get("width") or c.get("left"):
        st["box"] = [bx, by, bw, bh]
    CW = bw * 4
    PX0, PY0, PX1, PY1 = c["crop"]
    M = 18
    scale = (CW - 2 * M) / (PX1 - PX0)
    photo = Image.open(os.path.join(proj, c["photo"])).convert("RGB")
    pw, ph = round((PX1 - PX0) * scale), round((PY1 - PY0) * scale)
    crop = photo.crop((PX0, PY0, PX1, PY1)).resize((pw, ph), Image.LANCZOS)
    lines = c["label"]
    ox, oy = M, 10
    if c.get("fit"):                     # box height follows the photo, centred on the old box
        lh_ratio = 0.15 if len(lines) == 1 else 0.29
        CH = int((oy + ph + M) / (1 - lh_ratio * 0.55))
        bh = round(CH / 4); CH = bh * 4
        by = c.get("place_top", round(oby + obh / 2 - bh / 2))
        st["box"] = [bx, by, bw, bh]
    CH = bh * 4
    LH = int(CH * (0.15 if len(lines) == 1 else 0.29))
    if oy + ph > CH - M - LH * 0.45:     # keep the photo from running past the label
        ph_fit = int(CH - M - LH * 0.45 - oy)
        crop = crop.crop((0, 0, pw, ph_fit)); ph = ph_fit

    # ---- shape
    shape = np.zeros((ph, pw), np.uint8)
    yy, xx = np.mgrid[0:ph, 0:pw]
    cxp, cyp = pw / 2, ph / 2
    ang = np.arctan2((yy - cyp) / ph, (xx - cxp) / pw)
    wob = 1 + 0.025 * np.sin(ang * 7 + 0.6) + 0.018 * np.sin(ang * 13 + 2.1)
    nx, ny = np.abs((xx - cxp) / (pw / 2)), np.abs((yy - cyp) / (ph / 2))
    if c.get("rounded") == "bottom":     # top edge comes from the silhouette only
        ny = np.where(yy < cyp, 0, ny); wob = np.where(yy < cyp, 1.02, wob)
    se = (nx ** 3.2 + ny ** 3.2) ** (1 / 3.2)
    shape[se <= 0.985 * wob] = 255
    if c.get("sky"):
        arr = np.array(crop).astype(np.int16)
        r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
        mn, mx = np.minimum(np.minimum(r, g), b), np.maximum(np.maximum(r, g), b)
        pale = (mn > 205) & (mx - mn < 34)                       # washed-out sky
        blue = (b > g + 8) & (b > r + 30) & ((r + g + b) > 330)  # clear blue sky
        sky = (pale if c["sky"] == "bright" else blue | pale if c["sky"] == "both" else blue).astype(np.uint8)
        n, lab = cv2.connectedComponents(sky)
        edge_ids = set(np.unique(lab[0])) | set(np.unique(lab[:, 0])) | set(np.unique(lab[:, -1]))
        sky = np.isin(lab, list(edge_ids - {0})).astype(np.uint8) * 255
        shape[cv2.dilate(sky, np.ones((3, 3), np.uint8)) > 0] = 0
    if c.get("silhouette"):
        pts = [((x - PX0) * scale, (y - PY0) * scale - 3) for x, y in c["silhouette"]]
        poly = [(-5, pts[0][1])] + pts + [(pw + 5, pts[-1][1]), (pw + 5, ph + 5), (-5, ph + 5)]
        keep = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(keep).polygon(poly, fill=255)
        shape = np.minimum(shape, np.array(keep))
    shape = cv2.morphologyEx(shape, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (c.get("open", 9),) * 2))
    cnts, _ = cv2.findContours(shape, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    shape = np.zeros_like(shape); cv2.drawContours(shape, [max(cnts, key=cv2.contourArea)], -1, 255, -1)

    canvas_mask = np.zeros((CH, CW), np.uint8)
    canvas_mask[oy:oy + ph, ox:ox + pw] = shape

    # ---- label plaque
    font = ImageFont.truetype(FONT, int(CH * 0.075 if len(lines) == 1 else CH * 0.1))
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    LW = int(max(tmp.textlength(t, font=font) for t in lines) + CH * 0.14)
    lx0, ly0 = (CW - LW) // 2, CH - M - LH - 4
    plaque = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(plaque).rounded_rectangle([lx0, ly0, lx0 + LW, ly0 + LH], radius=LH // 5, fill=255)
    canvas_mask = np.maximum(canvas_mask, np.array(plaque))

    # ---- compose: shadow, white border, photo, plaque
    border = cv2.dilate(canvas_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
    border = cv2.GaussianBlur(border, (3, 3), 0)
    out = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    shadow = Image.fromarray(border).filter(ImageFilter.GaussianBlur(6))
    sh = Image.new("RGBA", (CW, CH), (40, 30, 30, 0)); sh.putalpha(shadow.point(lambda v: int(v * .28)))
    out.alpha_composite(sh, (0, 5))
    white = Image.new("RGBA", (CW, CH), (255, 255, 255, 0)); white.putalpha(Image.fromarray(border))
    out.alpha_composite(white)
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); layer.paste(crop, (ox, oy))
    pm = np.zeros((CH, CW), np.uint8); pm[oy:oy + ph, ox:ox + pw] = cv2.GaussianBlur(shape, (3, 3), 0)
    layer.putalpha(Image.fromarray(pm))
    out.alpha_composite(layer)
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([lx0, ly0, lx0 + LW, ly0 + LH], radius=LH // 5, fill=(20, 18, 18, 255))
    d.rounded_rectangle([lx0 + 5, ly0 + 5, lx0 + LW - 5, ly0 + LH - 5], radius=LH // 6, outline=(70, 66, 64, 255), width=2)
    step = LH / (len(lines) + 1)
    for i, t in enumerate(lines):
        tx, ty = CW / 2, ly0 + step * (i + 1) + (step * 0.08 if len(lines) > 1 else 0)
        d.text((tx + 2, ty + 3), t, font=font, fill=(0, 0, 0, 200), anchor="mm")
        d.text((tx, ty), t, font=font, fill=(250, 248, 244, 255), anchor="mm")
    out.save(os.path.join(proj, "stickers", c["slug"] + ".webp"), quality=92, method=6)

    # ---- hit polygon
    bm = (border > 127).astype(np.uint8) * 255
    cnts, _ = cv2.findContours(bm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    poly = cv2.approxPolyDP(max(cnts, key=cv2.contourArea), 2.5, True)[:, 0, :]
    st["poly"] = [[round(px / CW * 100, 2), round(py / CH * 100, 2)] for px, py in poly]

    # ---- wipe the old drawn sticker (and its shadow) off the base map
    MG = 20
    ex0, ey0 = max(obx - MG, 0), max(oby - MG, 0)
    ex1, ey1 = obx + obw + MG, oby + obh + MG
    for x0, y0, x1, y1 in c.get("erase", []) + c.get("keep", []):
        ex0, ey0, ex1, ey1 = min(ex0, max(x0 - MG, 0)), min(ey0, max(y0 - MG, 0)), max(ex1, x1 + MG), max(ey1, y1 + MG)
    ex1, ey1 = min(ex1, base.width // S), min(ey1, base.height // S)
    om = np.zeros(((ey1 - ey0) * S, (ex1 - ex0) * S), np.uint8)
    old = np.array(Image.open(os.path.join(proj, "tools", "old-masks", c["slug"] + ".png")).convert("L").resize((obw * S, obh * S)))
    om[(oby - ey0) * S:(oby - ey0 + obh) * S, (obx - ex0) * S:(obx - ex0 + obw) * S] = old
    for x0, y0, x1, y1 in c.get("erase", []):
        om[max(y0 - ey0, 0) * S:max(y1 - ey0, 0) * S, max(x0 - ex0, 0) * S:max(x1 - ex0, 0) * S] = 255
    om = cv2.dilate(om, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    drop = np.roll(om, 6 * S, axis=0); drop[:6 * S] = 0
    om = cv2.GaussianBlur(np.maximum(om, drop), (9, 9), 0)
    region = barr[ey0 * S:ey1 * S, ex0 * S:ex1 * S]
    orig = region.copy()
    a = (om.astype(np.float32) / 255)[..., None]
    region[:] = region * (1 - a) + np.array([253, 253, 253], np.float32) * a
    lum = orig.mean(2)
    for k0, k1, k2, k3 in c.get("keep", []):
        ys, xs = slice((k1 - ey0) * S, (k3 - ey0) * S), slice((k0 - ex0) * S, (k2 - ex0) * S)
        dark = lum[ys, xs] < 100
        region[ys, xs][dark] = orig[ys, xs][dark]
    for rd in c.get("roads", []):
        cols = [x for x in range(region.shape[1]) if abs(ex0 + x / S - rd["x"]) <= 5]
        if rd["from"] == "bottom":
            edge, lo, hi = -2, int((rd.get("to", oby + obh * 0.4) - ey0) * S), region.shape[0]
        else:
            edge, lo, hi = 1, 0, int((rd.get("to", oby + obh * 0.6) - ey0) * S)
        for x in cols:
            if lum[edge, x] < 90:
                region[lo:hi, x] = np.minimum(region[lo:hi, x], orig[edge, x])

    if c.get("lines"):
        ink = Image.new("L", (region.shape[1], region.shape[0]), 0)
        dl = ImageDraw.Draw(ink)
        for ln in c["lines"]:
            x0, y0, x1, y1 = ln[:4]
            wpx = ln[4] if len(ln) > 4 else 3.4
            dl.line([((x0 - ex0) * S, (y0 - ey0) * S), ((x1 - ex0) * S, (y1 - ey0) * S)], fill=255, width=max(1, int(wpx * S)))
        ink = np.array(ink.filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32)[..., None] / 255
        region[:] = region * (1 - ink) + np.array([18, 16, 16], np.float32) * ink

    # ---- effect anchors (working map px)
    def P(px, py):
        cx, cy = ox + (px - PX0) * scale, oy + (py - PY0) * scale
        return [round(bx + cx / CW * bw, 1), round(by + cy / CH * bh, 1)]
    conv = {}
    for k, v in c.get("anchors", {}).items():
        conv[k] = P(*v) if isinstance(v[0], (int, float)) else [P(*p) for p in v]
    conv["wpx_per_photo_px"] = round(scale / CW * bw, 4)
    anchors_out[c["name"]] = conv

json.dump(stickers, open(os.path.join(proj, "stickers.json"), "w"), separators=(",", ":"))
Image.fromarray(barr.astype(np.uint8)).save(os.path.join(proj, "map.webp"), quality=90, method=6)
print(json.dumps(anchors_out, indent=1))
