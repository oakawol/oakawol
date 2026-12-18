import io
import json
import math
import os
import re
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

from PIL import Image
from PIL import ImageDraw
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
USER = "oakawol"
DISPLAY = {
    "neomjs/neo": "Neo.mjs",
    "freeCodeCamp/freeCodeCamp": "freeCodeCamp",
    "kestra-io/kestra": "Kestra",
    "usebruno/bruno": "Bruno",
    "actualbudget/actual": "Actual Budget",
    "apache/comdev-metrics": "Apache",
    "gelenmedya/rustyfiles": "RustyFiles",
    "hannahro15/Musical-Match-Saga": "Musical Match Saga",
    "grafana/grafana": "Grafana",
    "hoppscotch/hoppscotch": "Hoppscotch",
    "topoteretes/cognee": "Cognee",
    "walidboulanouar/freefall": "Freefall",
}
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def get_json(url):
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "oakawol profile updater")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read().decode())


def fetch_counts():
    groups = defaultdict(lambda: {"merged": 0, "open": 0})
    page = 1
    while True:
        q = urllib.parse.quote("author:" + USER + " type:pr")
        url = "https://api.github.com/search/issues?q=" + q
        url += "&per_page=100&page=" + str(page)
        data = get_json(url)
        items = data.get("items", [])
        if not items:
            break
        for item in items:
            repo = item["repository_url"].split("/repos/")[1]
            if repo.split("/")[0].lower() == USER:
                continue
            pr = item.get("pull_request") or {}
            if pr.get("merged_at"):
                groups[repo]["merged"] += 1
            elif item.get("state") == "open":
                groups[repo]["open"] += 1
        if len(items) < 100:
            break
        page += 1
    rows = []
    for repo, counts in groups.items():
        if counts["merged"] or counts["open"]:
            rows.append((repo, counts["merged"], counts["open"]))
    rows.sort(key=lambda r: (r[1] + r[2], r[1], r[2]), reverse=True)
    return rows


def font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def center_text(draw, xy, text, fnt, fill):
    box = draw.textbbox((0, 0), text, font=fnt)
    w = box[2] - box[0]
    h = box[3] - box[1]
    draw.text((xy[0] - w / 2, xy[1] - h / 2), text, font=fnt, fill=fill)


def fit_font(draw, text, size, max_w):
    while size > 18:
        fnt = font(size)
        if draw.textlength(text, font=fnt) <= max_w:
            return fnt
        size -= 2
    return font(size)


def load_avatar(size):
    try:
        req = urllib.request.Request("https://github.com/" + USER + ".png?size=512")
        req.add_header("User-Agent", "oakawol profile updater")
        with urllib.request.urlopen(req) as res:
            img = Image.open(io.BytesIO(res.read())).convert("RGB")
    except Exception:
        img = Image.new("RGB", (size, size), (20, 24, 38))
    img = img.resize((size, size))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def label(merged, opened):
    parts = []
    if merged:
        parts.append(str(merged) + " merged")
    if opened:
        parts.append(str(opened) + " in review")
    return " · ".join(parts)


def draw_gif(rows):
    nodes = rows[:8]
    width, height = 1200, 660
    cx, cy = width // 2, 300
    avatar = load_avatar(190)
    left = nodes[0::2]
    right = nodes[1::2]
    placed = []
    for side, group in ((-1, left), (1, right)):
        n = len(group)
        for i, row in enumerate(group):
            y = 95 + i * (430 / max(n - 1, 1)) if n > 1 else 300
            x = cx + side * 405
            placed.append((x, y, row))
    frames = []
    for frame in range(24):
        img = Image.new("RGB", (width, height), (7, 10, 24))
        draw = ImageDraw.Draw(img, "RGBA")
        for r in (250, 205, 160):
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(70, 60, 140, 70), width=2)
        for x, y, row in placed:
            steps = 26
            for s in range(steps + 1):
                t = s / steps
                px = x + (cx - x) * t
                py = y + (cy - y) * t
                draw.ellipse((px - 2, py - 2, px + 2, py + 2), fill=(90, 110, 220, 160))
            t = ((frame / 24) + (abs(x + y) % 7) / 7) % 1
            px = x + (cx - x) * t
            py = y + (cy - y) * t
            draw.ellipse((px - 7, py - 7, px + 7, py + 7), fill=(34, 211, 238, 255))
        for i in range(36):
            ang = math.radians(i * 10 + frame * 5)
            px = cx + math.cos(ang) * 128
            py = cy + math.sin(ang) * 128
            col = (167, 139, 250) if i % 2 else (34, 211, 238)
            draw.ellipse((px - 4, py - 4, px + 4, py + 4), fill=col + (255,))
        img.paste(avatar, (cx - 95, cy - 95), avatar)
        draw.ellipse((cx - 98, cy - 98, cx + 98, cy + 98), outline=(240, 240, 255), width=3)
        center_text(draw, (cx, cy + 145), USER, font(42), (255, 255, 255))
        for x, y, row in placed:
            repo, merged, opened = row
            name = DISPLAY.get(repo, repo.split("/")[1])
            box = (x - 165, y - 48, x + 165, y + 48)
            draw.rounded_rectangle(box, radius=24, fill=(13, 18, 38, 255), outline=(99, 140, 255), width=3)
            center_text(draw, (x, y - 18), name, fit_font(draw, name, 34, 300), (255, 255, 255))
            center_text(draw, (x, y + 24), label(merged, opened), font(24, False), (170, 180, 210))
        frames.append(img)
    out = ROOT / "assets" / "opensource.gif"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=90, loop=0, optimize=True)


def update_readme(rows):
    merged = sum(r[1] for r in rows)
    opened = sum(r[2] for r in rows)
    count_line = "**" + str(merged) + " merged · " + str(opened) + " in review**"
    links = []
    for repo, m, o in rows:
        name = DISPLAY.get(repo, repo.split("/")[1])
        links.append("[" + name + "](https://github.com/" + repo + ")")
    block = count_line + "\n\n" + " · ".join(links)
    path = ROOT / "README.md"
    text = path.read_text()
    pattern = r"<!-- opensource:start -->.*?<!-- opensource:end -->"
    repl = "<!-- opensource:start -->\n" + block + "\n<!-- opensource:end -->"
    if re.search(pattern, text, flags=re.S):
        text = re.sub(pattern, repl, text, flags=re.S)
    else:
        text = re.sub(r"\*\*\d+ merged · \d+ in review\*\*\n\n[^\n]+", repl, text)
    path.write_text(text)
    return merged, opened


def main():
    rows = fetch_counts()
    draw_gif(rows)
    merged, opened = update_readme(rows)
    print("merged", merged, "in review", opened)
    for repo, m, o in rows:
        print(repo, m, o)


if __name__ == "__main__":
    main()
