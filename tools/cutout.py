import json, re, sys, os
import numpy as np, cv2
from PIL import Image, ImageEnhance, ImageFilter

proj = sys.argv[1]
full = Image.open(os.path.join(proj, "map.png")).convert("RGB")
W, H = 1130, 1392          # working grid for boxes and masks
src = full.resize((W, H), Image.LANCZOS)
S = 2                      # output scale for base map and stickers

# base map, downsampled from full resolution
big = full.resize((W * S, H * S), Image.LANCZOS)
big.save(os.path.join(proj, "map.webp"), quality=90, method=6)

js = open(os.path.join(proj, "app.js")).read()
rows = re.findall(r'\["([^"]+)", \[(\d+), (\d+), (\d+), (\d+)\], "([^"]+)"\]', js)

# map text that touches a sticker: rects (x0, y0, x1, y1) in working px to cut away
EXCLUDE = {
    "Hopper's Cabin": [(222, 1080, 330, 1160)],
    "Hawkins Water & Sewer Authority": [(771, 900, 800, 1032)],
    "Scoops Ahoy": [(780, 650, 1030, 670)],
    "Hawkins Memorial Hospital": [(652, 512, 699, 537)],
    "Brimborn Steel Works": [(798, 735, 840, 790)],
}
arr = np.array(src)
os.makedirs(os.path.join(proj, "stickers"), exist_ok=True)
out = []
debug = arr.copy()
for i, (name, x, y, w, h, blurb) in enumerate(rows):
    x, y, w, h = map(int, (x, y, w, h))
    p = 14
    x0, y0 = max(x - p, 0), max(y - p, 0)
    x1, y1 = min(x + w + p, W), min(y + h + p, H)
    crop = arr[y0:y1, x0:x1]
    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    vt = 228 if "Water" in name else 205
    content = ((hsv[..., 1] > 38) | (hsv[..., 2] < vt)).astype(np.uint8) * 255
    # drop thin map lines and labels
    pre = cv2.morphologyEx(content, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))
    m = cv2.morphologyEx(pre, cv2.MORPH_OPEN, k)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    if n > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        big_i = 1 + int(np.argmax(areas))
        keep = [j for j in range(1, n) if stats[j, cv2.CC_STAT_AREA] > areas.max() * 0.08]
        # keep components that sit inside the original box
        m = np.isin(lab, keep).astype(np.uint8) * 255
    # stay inside the hand-picked box
    lim = np.zeros_like(m); lim[y - y0 + 2:y - y0 + h - 2, x - x0 + 2:x - x0 + w - 2] = 255
    m = cv2.bitwise_and(m, lim)
    for ex0, ey0, ex1, ey1 in EXCLUDE.get(name, []):
        m[max(ey0 - y0, 0):max(ey1 - y0, 0), max(ex0 - x0, 0):max(ex1 - x0, 0)] = 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    if n > 1:
        a = stats[1:, cv2.CC_STAT_AREA]
        m = np.isin(lab, [j for j in range(1, n) if stats[j, cv2.CC_STAT_AREA] > a.max() * 0.08]).astype(np.uint8) * 255
    # fill holes
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = np.zeros_like(m)
    cv2.drawContours(m, cnts, -1, 255, -1)
    if False and "Water" in name:  # thin tower next to map lines: hand shape
        m = np.zeros_like(m); o = np.array([x0, y0])
        cv2.ellipse(m, tuple(int(v) for v in np.array([743, 963]) - o), (40, 34), 0, 0, 360, 255, -1)
        cv2.fillPoly(m, [np.array([[710, 985], [776, 985], [784, 1036], [703, 1036]]) - o], 255)
        cv2.rectangle(m, tuple(int(v) for v in np.array([698, 1033]) - o), tuple(int(v) for v in np.array([794, 1082]) - o), 255, -1)
        m = cv2.erode(m, np.ones((3, 3), np.uint8))
    # white sticker border
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=cv2.contourArea)
    m = np.zeros_like(m)
    cv2.drawContours(m, [c], -1, 255, -1)
    bx, by, bw, bh = cv2.boundingRect(c)
    gx, gy = x0 + bx, y0 + by

    # sticker image from base map at 2x
    st = big.crop((gx * S, gy * S, (gx + bw) * S, (gy + bh) * S))
    mask = m[by:by + bh, bx:bx + bw]
    mask = cv2.resize(mask, (bw * S, bh * S), interpolation=cv2.INTER_LINEAR)
    mask = cv2.GaussianBlur(mask, (3, 3), 0)
    rgba = st.convert("RGBA")
    rgba.putalpha(Image.fromarray(mask))
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    rgba.save(os.path.join(proj, "stickers", slug + ".webp"), quality=92, method=6)

    poly = cv2.approxPolyDP(c, 1.2, True)[:, 0, :]
    pts = [[round((px - bx) / bw * 100, 2), round((py - by) / bh * 100, 2)] for px, py in poly]
    out.append({"name": name, "blurb": blurb, "slug": slug, "box": [gx, gy, bw, bh], "poly": pts})
    cv2.drawContours(debug[y0:y1, x0:x1], [c], -1, (255, 0, 0), 2)
    print(f"{name}: {bw}x{bh}, {len(pts)} pts")

json.dump(out, open(os.path.join(proj, "stickers.json"), "w"), separators=(",", ":"))
Image.fromarray(debug).save(sys.argv[2])
