# Make lighter image variants so phones / 1x screens download less, while
# high-DPI screens still get the full-resolution files via srcset.
# Run last:  python tools/optimize.py <project_dir>
import json, os, sys
from PIL import Image

proj = sys.argv[1]
st_path = os.path.join(proj, "stickers.json")
stickers = json.load(open(st_path))
os.makedirs(os.path.join(proj, "stickers", "sm"), exist_ok=True)

for s in stickers:
    src = os.path.join(proj, "stickers", s["slug"] + ".webp")
    im = Image.open(src)
    s["w"] = im.width                       # natural width of the full file
    target = s["box"][2] * 2                # 2x the sticker's map width
    if im.width > target * 1.2:
        sm = im.resize((target, round(im.height * target / im.width)), Image.LANCZOS)
        sm.save(os.path.join(proj, "stickers", "sm", s["slug"] + ".webp"), quality=88, method=6)
        s["sm"] = target
    else:
        s.pop("sm", None)
json.dump(stickers, open(st_path, "w"), separators=(",", ":"))

base = Image.open(os.path.join(proj, "map.webp"))
base.resize((base.width // 2, base.height // 2), Image.LANCZOS).save(
    os.path.join(proj, "map-sm.webp"), quality=88, method=6)

logo = Image.open(os.path.join(proj, "logo.webp"))
if logo.width > 520:
    logo.resize((480, round(logo.height * 480 / logo.width)), Image.LANCZOS).save(
        os.path.join(proj, "logo.webp"), quality=92, method=6)

total = sum(os.path.getsize(os.path.join(proj, "stickers", "sm", f)) for f in os.listdir(os.path.join(proj, "stickers", "sm")))
print("sm stickers:", len(os.listdir(os.path.join(proj, "stickers", "sm"))), "files,", total // 1024, "KB")
print("map-sm:", os.path.getsize(os.path.join(proj, "map-sm.webp")) // 1024, "KB; logo:", os.path.getsize(os.path.join(proj, "logo.webp")) // 1024, "KB")
