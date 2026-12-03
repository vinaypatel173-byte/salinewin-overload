import io, struct, sys
from PIL import Image, ImageDraw, ImageFilter

out_dir = sys.argv[1]

def make(size=256):
    s = size * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # rounded dark tile
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.2), fill=(10, 0, 0, 255))
    # red glow
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    c = s // 2
    for r, a in [(0.46, 60), (0.38, 90), (0.30, 130)]:
        rr = int(s * r)
        g.ellipse([c - rr, c - rr, c + rr, c + rr], fill=(255, 20, 20, a))
    glow = glow.filter(ImageFilter.GaussianBlur(s * 0.05))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img)
    # eye: almond shape
    w, h = int(s * 0.40), int(s * 0.20)
    pts_top = []
    pts_bot = []
    import math
    for i in range(61):
        t = i / 60
        x = c - w + 2 * w * t
        y = h * math.sin(math.pi * t) ** 0.9
        pts_top.append((x, c - y))
        pts_bot.append((x, c + y))
    d.polygon(pts_top + pts_bot[::-1], fill=(20, 0, 0, 255), outline=(255, 30, 30, 255))
    d.line(pts_top + [pts_top[-1]], fill=(255, 30, 30, 255), width=int(s * 0.025))
    d.line(pts_bot, fill=(255, 30, 30, 255), width=int(s * 0.025))
    # iris + pupil
    ir = int(s * 0.15)
    d.ellipse([c - ir, c - ir, c + ir, c + ir], fill=(255, 20, 20, 255))
    pr = int(s * 0.07)
    d.ellipse([c - pr, c - pr, c + pr, c + pr], fill=(0, 0, 0, 255))
    hl = int(s * 0.025)
    d.ellipse([c - ir // 2 - hl, c - ir // 2 - hl, c - ir // 2 + hl, c - ir // 2 + hl], fill=(255, 200, 200, 255))
    # border
    d.rounded_rectangle([int(s*0.02)]*2 + [s - int(s*0.02)]*2, radius=int(s * 0.19), outline=(160, 0, 0, 255), width=int(s * 0.02))
    return img.resize((size, size), Image.LANCZOS)

big = make(256)
big.save(out_dir + "/icon_preview.png")
sizes = [16, 24, 32, 48, 64, 128, 256]
pngs = []
for sz in sizes:
    im = big.resize((sz, sz), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG")
    pngs.append((sz, b.getvalue()))

# --- .ico file ---
ico = struct.pack("<HHH", 0, 1, len(pngs))
off = 6 + 16 * len(pngs)
body = b""
for sz, data in pngs:
    ico += struct.pack("<BBBBHHII", sz % 256, sz % 256, 0, 0, 1, 32, len(data), off + len(body))
    body += data
open(out_dir + "/icon.ico", "wb").write(ico + body)

# --- COFF .syso with RT_ICON / RT_GROUP_ICON resources ---
def align4(n):
    return (n + 3) & ~3

# resource tree layout
n = len(pngs)
dir_size = lambda entries: 16 + 8 * entries
# Root: 2 entries (ICON=3, GROUP=14)
root_off = 0
root_sz = dir_size(2)
icon_name_dir_off = root_off + root_sz
icon_name_dir_sz = dir_size(n)
group_name_dir_off = icon_name_dir_off + icon_name_dir_sz
group_name_dir_sz = dir_size(1)
# language dirs: one per icon + one for group
lang_dirs_off = group_name_dir_off + group_name_dir_sz
lang_dir_sz = dir_size(1)
lang_offs_icons = [lang_dirs_off + i * lang_dir_sz for i in range(n)]
lang_off_group = lang_dirs_off + n * lang_dir_sz
data_entries_off = lang_off_group + lang_dir_sz
de_sz = 16
de_icons = [data_entries_off + i * de_sz for i in range(n)]
de_group = data_entries_off + n * de_sz
raw_off = de_group + de_sz

# group icon data
grp = struct.pack("<HHH", 0, 1, n)
for i, (sz, data) in enumerate(pngs):
    grp += struct.pack("<BBBBHHIH", sz % 256, sz % 256, 0, 0, 1, 32, len(data), i + 1)

blobs = []  # (offset, bytes)
cur = raw_off
icon_blob_offs = []
for sz, data in pngs:
    icon_blob_offs.append(cur)
    blobs.append((cur, data))
    cur = align4(cur + len(data))
grp_off = cur
blobs.append((grp_off, grp))
cur = align4(grp_off + len(grp))
total = cur

buf = bytearray(total)
def dir_hdr(off, n_id):
    struct.pack_into("<IIHHHH", buf, off, 0, 0, 0, 0, 0, n_id)
def dir_ent(off, idx, id_, target, is_dir):
    struct.pack_into("<II", buf, off + 16 + 8 * idx, id_, (target | 0x80000000) if is_dir else target)

dir_hdr(root_off, 2)
dir_ent(root_off, 0, 3, icon_name_dir_off, True)
dir_ent(root_off, 1, 14, group_name_dir_off, True)
dir_hdr(icon_name_dir_off, n)
for i in range(n):
    dir_ent(icon_name_dir_off, i, i + 1, lang_offs_icons[i], True)
dir_hdr(group_name_dir_off, 1)
dir_ent(group_name_dir_off, 0, 1, lang_off_group, True)
for i in range(n):
    dir_hdr(lang_offs_icons[i], 1)
    dir_ent(lang_offs_icons[i], 0, 0x0409, de_icons[i], False)
dir_hdr(lang_off_group, 1)
dir_ent(lang_off_group, 0, 0x0409, de_group, False)

relocs = []
for i, (sz, data) in enumerate(pngs):
    struct.pack_into("<IIII", buf, de_icons[i], icon_blob_offs[i], len(data), 0, 0)
    relocs.append(de_icons[i])
struct.pack_into("<IIII", buf, de_group, grp_off, len(grp), 0, 0)
relocs.append(de_group)
for off, data in blobs:
    buf[off:off + len(data)] = data

# COFF
file_hdr_sz = 20
sec_hdr_sz = 40
raw_ptr = file_hdr_sz + sec_hdr_sz
reloc_ptr = raw_ptr + len(buf)
sym_ptr = reloc_ptr + 10 * len(relocs)
coff = struct.pack("<HHIIIHH", 0x8664, 1, 0, sym_ptr, 1, 0, 0)
coff += struct.pack("<8sIIIIIIHHI", b".rsrc\0\0\0", 0, 0, len(buf), raw_ptr, reloc_ptr, 0, len(relocs), 0, 0x40000040)
coff += bytes(buf)
for r in relocs:
    coff += struct.pack("<IIH", r, 0, 3)  # IMAGE_REL_AMD64_ADDR32NB, symbol 0
coff += struct.pack("<8sIhHBB", b".rsrc\0\0\0", 0, 1, 0, 3, 0)
coff += struct.pack("<I", 4)
open(out_dir + "/app/rsrc_windows_amd64.syso", "wb").write(coff)
print("ok", len(coff))
