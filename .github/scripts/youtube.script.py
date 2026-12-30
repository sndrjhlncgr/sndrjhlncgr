import base64, re, textwrap, time, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import escape
from pathlib import Path

FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCi3mbICnce7yIU1NGhgoSPw"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}
OUT = Path("assets/yt")


def fetch(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                return r.read()
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(10)


def thumbnail(vid):
    try:  # vertical Shorts image, undocumented
        data = fetch(f"https://i.ytimg.com/vi/{vid}/oardefault.jpg", 1)
    except OSError:
        data = fetch(f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg")
    return base64.b64encode(data).decode()


def card(title, date, views, short, new, img):
    title = " ".join(re.sub(r"[#@]\S+", "", title).split())
    lines = textwrap.wrap(title, 27, max_lines=2, placeholder="…")
    text = "".join(f'<text x="16" y="{348 + i * 20}" font-size="15" font-weight="600">{escape(l)}</text>'
                   for i, l in enumerate(lines))
    badge = ('<rect x="14" y="14" width="46" height="22" rx="11" fill="#ff0033"/>'
             '<text x="37" y="29" font-size="11" font-weight="700" text-anchor="middle">NEW</text>') if new else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="280" height="420" viewBox="0 0 280 420" font-family="Segoe UI,Helvetica,Arial,sans-serif" fill="#fff">
<defs><clipPath id="c"><rect x="4" y="4" width="272" height="412" rx="18"/></clipPath>
<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset=".45" stop-opacity="0"/><stop offset="1" stop-opacity=".92"/></linearGradient></defs>
<g clip-path="url(#c)"><image href="data:image/jpeg;base64,{img}" x="4" y="4" width="272" height="412" preserveAspectRatio="xMidYMid slice"/>
<rect width="280" height="420" fill="url(#g)"/></g>
<rect x="4" y="4" width="272" height="412" rx="18" fill="none" stroke="#8b949e" stroke-opacity=".35" stroke-width="1.5"/>
{badge}<rect x="{200 if short else 206}" y="14" width="{66 if short else 60}" height="22" rx="11" fill="#000" fill-opacity=".6"/>
<text x="{233 if short else 236}" y="29" font-size="11" text-anchor="middle">{"Shorts" if short else "Video"}</text>
<circle cx="140" cy="190" r="26" fill="#000" fill-opacity=".45"/><path d="M132 177l22 13-22 13z"/>
{text}<text x="16" y="398" font-size="12" fill-opacity=".75">{date} · {views:,} view{"" if views == 1 else "s"}</text>
</svg>'''


def main():
    entries = ET.fromstring(fetch(FEED)).findall("a:entry", NS)[:6]
    OUT.mkdir(parents=True, exist_ok=True)
    links = []
    for n, e in enumerate(entries, 1):
        url = e.find("a:link", NS).get("href")
        published = datetime.fromisoformat(e.findtext("a:published", namespaces=NS))
        stats = e.find(".//m:statistics", NS)
        svg = card(e.findtext("a:title", namespaces=NS), f"{published:%b %d, %Y}",
                   int(stats.get("views")) if stats is not None else 0, "/shorts/" in url,
                   (datetime.now(timezone.utc) - published).days < 7,
                   thumbnail(e.findtext("yt:videoId", namespaces=NS)))
        (OUT / f"{n}.svg").write_text(svg, encoding="utf-8")
        links.append(f'<a href="{url}"><img src="assets/yt/{n}.svg" width="32%" alt="YouTube video {n}"></a>')

    readme = Path("README.md")
    new_text, found = re.subn(r"(<!-- YOUTUBE:START -->).*?(<!-- YOUTUBE:END -->)",
                              lambda m: m[1] + "\n" + "\n".join(links) + "\n" + m[2],
                              readme.read_text(encoding="utf-8"), flags=re.S)
    if not found:
        raise SystemExit("YOUTUBE markers missing in README.md")
    readme.write_text(new_text, encoding="utf-8")


if __name__ == "__main__":
    main()