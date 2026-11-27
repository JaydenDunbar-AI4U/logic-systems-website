#!/usr/bin/env python3
"""Static site generator for logicsystems.tech.

Run `python build.py` from the repo root after editing anything in `_src/`.
It writes finished HTML next to this file (index.html, tools/*/index.html,
pricing/index.html, ...), plus sitemap.xml. The written files are what
GitHub Pages serves; commit them together with the `_src/` change.

No dependencies beyond the Python standard library.

Layout of `_src/`:
  site.json      site-wide settings (name, url, email, booking, forms, analytics)
  layout.html    the shell every page is poured into ({{placeholders}})
  pages/*.html   one file per page; a JSON block in an HTML comment at the top
                 carries the page's title, description, path and nav key
  tools.json     every tool, in display order; tool pages are rendered from it
  tool.html      template for a single tool page
  tools/_<name>.html    a piece several tool pages share ({{include:name}})
  tools/<slug>.html     optional long-form sections for one tool (walkthrough,
                        method, full example), poured in at {{feature}}
  examples/<slug>.json  a real result file the tool page renders in full
                        ({{example_outline}} for Site Discovery,
                        {{example_sheets}} for Plant Palette Imagery)
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "_src"
META_RE = re.compile(r"^\s*<!--\s*meta\s*(\{.*?\})\s*-->", re.S)

NAV = [
    ("tools", "Tools", "/tools/"),
    ("pricing", "Pricing", "/pricing/"),
    ("security", "Security", "/security/"),
    ("about", "About", "/about/"),
    ("faq", "FAQ", "/faq/"),
    ("book", "Book a call", "/book/"),
]


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def render(template: str, ctx: dict) -> str:
    """{{key}} substitution. Missing keys render empty. No logic in templates:
    anything conditional is decided in Python and passed in as a string."""
    def sub(m):
        key = m.group(1).strip()
        return str(ctx.get(key, ""))
    return re.sub(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}", sub, template)


def load_site() -> dict:
    return json.loads((SRC / "site.json").read_text(encoding="utf-8"))


def nav_html(active: str) -> str:
    items = []
    for key, label, href in NAV:
        cls = ' class="active"' if key == active else ""
        extra = ' data-nav-cta' if key == "book" else ""
        items.append(f'<li{extra}><a href="{href}"{cls} data-magnet>{label}</a></li>')
    return "\n      ".join(items)


def footer_tools_html(tools: list[dict]) -> str:
    return "\n".join(
        f'<li><a href="/tools/{t["slug"]}/">{esc(t["name"])}</a></li>' for t in tools
    )


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def out_path(url_path: str) -> Path:
    if url_path == "/":
        return ROOT / "index.html"
    return ROOT / url_path.strip("/") / "index.html"


def page_shell(site: dict, layout: str, tools: list[dict], meta: dict, body: str) -> str:
    path = meta["path"]
    title = meta["title"]
    full_title = site["name"] if path == "/" and meta.get("title_is_full") else f'{title} | {site["name"]}'
    analytics = ""
    a = site.get("analytics") or {}
    if a.get("provider") == "cloudflare" and a.get("token"):
        analytics = (f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
                     f'data-cf-beacon=\'{{"token": "{esc(a["token"])}"}}\'></script>')
    elif a.get("provider") == "plausible" and a.get("domain"):
        analytics = (f'<script defer data-domain="{esc(a["domain"])}" '
                     f'src="https://plausible.io/js/script.js"></script>')
    ctx = {
        "site_name": esc(site["name"]),
        "title": esc(full_title),
        "description": esc(meta.get("description", site["description"])),
        "canonical": site["url"].rstrip("/") + path,
        "og_image": site["url"].rstrip("/") + (meta.get("og_image") or "/og-image.png"),
        "og_type": "website",
        "nav": nav_html(meta.get("nav", "")),
        "footer_tools": footer_tools_html(tools),
        "body": body,
        "email": esc(site["email"]),
        "year": str(date.today().year),
        "page_class": esc(meta.get("page_class", "page")),
        "loader": LOADER if meta.get("loader") else "",
        "extra_head": meta.get("extra_head", ""),
        "analytics": analytics,
        "robots": '<meta name="robots" content="noindex">' if meta.get("noindex") else "",
        "book_path": "/book/",
    }
    return render(layout, ctx)


LOADER = """<div class="loader" id="loader" aria-hidden="true">
  <div class="loader__mark">
    <span>l</span><span>o</span><span>g</span><span>i</span><span>c</span><span class="loader__space"></span><span>s</span><span>y</span><span>s</span><span>t</span><span>e</span><span>m</span><span>s</span>
  </div>
</div>"""


# ----------------------------------------------------------------- tool pages
def li(items: list[str]) -> str:
    return "\n".join(f"<li>{x}</li>" for x in items)


def tool_card(t: dict) -> str:
    cat = "Inside AutoCAD" if t["category"] == "autocad" else "Desktop app"
    return f"""<li class="tool-card reveal">
  <a class="tool-card__link" href="/tools/{t['slug']}/" data-cursor="Open">
    <span class="tool-card__cat">{esc(cat)}{(' · ' + esc(t['command'])) if t.get('command') else ''}</span>
    <h3 class="tool-card__title">{esc(t['name'])}</h3>
    <p class="tool-card__short">{esc(t['short'])}</p>
    <span class="tool-card__more">Details <span aria-hidden="true">↗</span></span>
  </a>
</li>"""


def film_html(t: dict) -> str:
    film = t.get("film")
    if not film:
        reason = t.get("film_pending", "Film coming.")
        return f"""<figure class="media-slot media-slot--pending reveal" data-video="" data-youtube="">
  <div class="media-slot__frame" role="button" tabindex="0" aria-label="Film not available yet">
    <span class="media-slot__play" aria-hidden="true"></span>
    <span class="media-slot__hint">Not filmed yet</span>
  </div>
  <figcaption>{esc(reason)}</figcaption>
</figure>"""
    facts = "".join(f"<li>{esc(f)}</li>" for f in film.get("facts", []))
    return f"""<figure class="media-slot reveal" data-video="/media/{esc(film['file'])}" data-youtube="">
  <div class="media-slot__frame" role="button" data-cursor="Play" tabindex="0" aria-label="Play {esc(t['name'])} demo">
    <span class="media-slot__play" aria-hidden="true"></span>
    <span class="media-slot__hint">Screen recording · {esc(film['length'])}</span>
  </div>
  <figcaption><strong>{esc(film['caption'])}</strong></figcaption>
</figure>
<ul class="film-facts reveal">{facts}</ul>"""


def _include(name: str) -> str:
    """A piece of markup several tool pages share: `_src/tools/_<name>.html`."""
    path = SRC / "tools" / f"_{name}.html"
    if not path.exists():
        sys.exit(f"missing shared piece _src/tools/_{name}.html")
    return path.read_text(encoding="utf-8").rstrip("\n")


def feature_html(site: dict, t: dict) -> str:
    """Optional long-form sections for one tool: `_src/tools/<slug>.html`.
    The partial is plain HTML. `{{include:name}}` pulls in a shared piece, and
    each placeholder named in EXAMPLES is replaced by the example in
    `_src/examples/<slug>.json`, rendered by Python so the page can never
    drift from the data file. HTML comments in the partial are notes to the
    author and are not published."""
    src = SRC / "tools" / f"{t['slug']}.html"
    if not src.exists():
        return ""
    body = re.sub(r"<!--.*?-->\s*", "", src.read_text(encoding="utf-8"), flags=re.S)
    body = re.sub(r"\{\{include:([a-z0-9-]+)\}\}", lambda m: _include(m.group(1)), body)
    data = None
    for name, (render_fn, notes_fn) in EXAMPLES.items():
        token = "{{" + name + "}}"
        if token not in body:
            continue
        if data is None:
            data_path = SRC / "examples" / f"{t['slug']}.json"
            if not data_path.exists():
                sys.exit(f"{src.name}: uses {token} but examples/{data_path.name} is missing")
            data = json.loads(data_path.read_text(encoding="utf-8"))
        body = body.replace(token, render_fn(data))
        if notes_fn:
            PUBLISH_NOTES.extend(notes_fn(data))
    if data is not None:
        PUBLISH_NOTES.extend(gate_notes(t["slug"], data))
    return body.replace("{{email}}", esc(site["email"]))


# --------------------------------------- example sheets (Plant Palette Imagery)
# Renders a Plant Palette Imagery result: the sheet JPGs the app wrote, and the
# photo record from its JSON sidecar. `_src/examples/plant-imagery.json` is a
# trimmed copy of that sidecar plus the web-sized sheet images in
# /media/plant-imagery/. Every name, source and credit comes from the data file.
PUBLISH_NOTES: list[str] = []   # printed after a build; see palette_publish_notes

_PHOTO_SOURCES = {
    "office_library": "Office library", "library_path": "Office library", "user": "Office library",
    "wikipedia": "Wikipedia", "wikimedia_commons": "Wikimedia Commons", "inaturalist": "iNaturalist",
}
_CC_NAMES = {"cc0": "CC0", "cc-by": "CC BY", "cc-by-sa": "CC BY-SA", "cc-by-nd": "CC BY-ND",
             "cc-by-nc": "CC BY-NC", "cc-by-nc-sa": "CC BY-NC-SA", "cc-by-nc-nd": "CC BY-NC-ND"}


def _photo_licence(p: dict) -> str:
    """The licence as the app recorded it, in plain words."""
    lic = str(p.get("license") or "").strip()
    if "all rights reserved" in str(p.get("author") or "").lower():
        return "All rights reserved"
    if lic.lower() in _CC_NAMES:
        return _CC_NAMES[lic.lower()]
    if not lic or lic.lower() == "see source page":
        return "See source page"
    return lic


def palette_publish_notes(data: dict) -> list[str]:
    """Photos on the example sheets whose recorded licence does not cover a
    commercial web page. Swap them in the app and re-export before going live."""
    blocked = []
    for s in data.get("sheets") or []:
        for p in s.get("plants") or []:
            lic = _photo_licence(p)
            if lic == "All rights reserved" or "-NC" in lic:
                blocked.append(f"    {s.get('number', '')}  {p.get('label', '')}  ({lic})")
    if not blocked:
        return []
    return [f"plant-imagery example: {len(blocked)} photos are recorded as all rights reserved or "
            "non-commercial. Swap them before this page is published:"] + blocked


def palette_sheets_html(data: dict) -> str:
    sheets = data.get("sheets") or []
    plants = [p for s in sheets for p in (s.get("plants") or [])]
    total = len(sheets)

    by_source: dict[str, int] = {}
    for p in plants:
        name = _PHOTO_SOURCES.get(p.get("source", ""), p.get("source") or "Unknown")
        by_source[name] = by_source.get(name, 0) + 1

    secs: list[tuple[str, str, str]] = []   # (id, heading, inner html)
    for i, s in enumerate(sheets, 1):
        page, full = s["image"]["page"], s["image"]["full"]
        names = [p.get("label", "") for p in s.get("plants") or []]
        bands = []
        for p in s.get("plants") or []:
            band = str(p.get("band") or "").capitalize()
            if band and band not in bands:
                bands.append(band)
        figure = (
            f'<figure class="sheet">'
            f'<a class="sheet__page" href="{esc(full["src"])}" target="_blank" rel="noopener" data-cursor="Enlarge" '
            f'aria-label="Open sheet {i} of {total} at full size">'
            f'<img src="{esc(page["src"])}" width="{page["width"]}" height="{page["height"]}" loading="lazy" '
            f'alt="Palette sheet {i} of {total}: a grid of labeled plant photos. {esc(", ".join(names))}."></a>'
            f'<figcaption>{len(names)} plants · {esc(", then ".join(bands).lower())} · '
            f'<a href="{esc(full["src"])}" target="_blank" rel="noopener">Open at full size</a></figcaption>'
            f'</figure>')
        listing = ('<p class="outline__label">On this sheet</p><ol class="sheet__plants">'
                   + "".join(f"<li>{esc(n)}</li>" for n in names) + "</ol>")
        secs.append((f"sheet-{i}", f"Sheet {i}", figure + listing))

    rows = []
    for s in sheets:
        for p in s.get("plants") or []:
            src_name = _PHOTO_SOURCES.get(p.get("source", ""), p.get("source") or "Unknown")
            src = (f'<a href="{esc(p["page"])}" target="_blank" rel="noopener">{esc(src_name)}</a>'
                   if p.get("page") else esc(src_name))
            credit = re.sub(r"^\(c\)\s*", "© ", str(p.get("author") or "").strip())
            rows.append(f'<tr><td>{esc(p.get("label", ""))}<i>{esc(p.get("botanical_name", ""))}</i></td>'
                        f'<td>{esc(s.get("number", ""))}</td><td>{src}</td>'
                        f'<td>{esc(_photo_licence(p))}</td><td>{esc(credit) or "Not recorded"}</td></tr>')
    secs.append(("photo-record", "Photo record",
                 '<p class="outline__label">Saved beside the sheets, one row per plant</p>'
                 '<div class="table-wrap"><table class="data-table sheet__record"><thead><tr>'
                 "<th>Plant</th><th>Sheet</th><th>Photo source</th><th>Licence as recorded</th><th>Credit as recorded</th>"
                 "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"))

    index = "".join(f'<li><a href="#outline-{sid}">{esc(h)}</a></li>' for sid, h, _ in secs)
    sections = "".join(f'<section class="outline__sec" id="outline-{sid}"><h4>{esc(h)}</h4>{inner}</section>'
                       for sid, h, inner in secs)
    counts = "".join(f"<li><b>{n}</b>{esc(label)}</li>" for n, label in [
        (len(plants), "plants pictured"),
        (total, "sheets"),
        *[(n, f"{'photo' if n == 1 else 'photos'} from {name}")
          for name, n in sorted(by_source.items(), key=lambda kv: -kv[1])],
        (len(data.get("unresolved") or []), "plants left without a photo"),
    ] if n)
    meta_bits = [data.get("location", ""), f'Generated {data.get("generated", "")}'.strip()]
    return f"""<article class="outline outline--sheets">
  <header class="outline__head">
    <p class="outline__eyebrow">{esc(data.get("sheet_title") or "Plant palette")}</p>
    <h3 class="outline__title">{len(plants)} plants on {total} sheets</h3>
    <p class="outline__meta">{esc(" · ".join(x for x in meta_bits if x))}</p>
    <ul class="outline__counts">{counts}</ul>
  </header>
  <div class="outline__body">
    <nav class="outline__index" aria-label="Sheets in this set"><ol>{index}</ol></nav>
    <div class="outline__sections">{sections}</div>
  </div>
</article>"""


# ------------------------------------------- example outline (Site Discovery)
# Renders a Site Discovery result file the way the app's own PDF lays it out
# (same sections, same order, same row labels), in this site's type. Every
# word comes from the data file; nothing here writes copy.
def _numbered(text: str) -> list[str] | None:
    """Split '1. A 2. B 3. C' (or '1) A 2) B') into its items. Only when the
    text opens with item 1 and the numbers run in order; otherwise None and
    the caller prints the text as one paragraph."""
    text = text.strip()
    for sep in (". ", ") "):
        if not text.startswith("1" + sep):
            continue
        parts, pos, n = [], 0, 1
        while True:
            start = pos + len(f"{n}{sep}")
            nxt = text.find(f" {n + 1}{sep}", start)
            if nxt == -1:
                parts.append(text[start:].strip())
                break
            parts.append(text[start:nxt].strip())
            pos, n = nxt + 1, n + 1
        if len(parts) >= 2:
            return parts
    return None


def _o_para(text) -> str:
    return f"<p>{esc(text)}</p>" if text else ""


def _o_link(url) -> str:
    return f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(url)}</a>' if url else ""


def _o_facts(rows: list[tuple[str, str]]) -> str:
    """rows: (label, value) where value is already safe HTML."""
    rows = [(k, v) for k, v in rows if v]
    if not rows:
        return ""
    return ('<dl class="outline__facts">'
            + "".join(f"<dt>{esc(k)}</dt><dd>{v}</dd>" for k, v in rows) + "</dl>")


def _o_items(label: str, text) -> str:
    """A labelled block of prose; a numbered run-on becomes a real list."""
    if not text:
        return ""
    head = f'<p class="outline__label">{esc(label)}</p>' if label else ""
    parts = _numbered(str(text))
    if not parts:
        return head + _o_para(text)
    lis = []
    for p in parts:
        m = re.match(r"^([A-Z][A-Z /&-]{2,}:)\s+(.*)$", p, re.S)
        lis.append(f"<li><strong>{esc(m.group(1))}</strong> {esc(m.group(2))}</li>" if m
                   else f"<li>{esc(p)}</li>")
    return head + '<ol class="outline__list">' + "".join(lis) + "</ol>"


def _o_join(name, code) -> str:
    name, code = str(name or "").strip(), str(code or "").strip()
    return esc(f"{name} ({code})" if name and code else name or code)


def discovery_outline_html(data: dict) -> str:
    d = data["discovery"]
    inputs = data.get("inputs") or {}
    loc, eco = d.get("location") or {}, d.get("ecoregion") or {}
    clim, soil = d.get("climate_zone") or {}, d.get("soil") or {}
    hood, pd = d.get("neighborhood") or {}, d.get("planned_development") or {}
    gaps, srcs = d.get("data_gaps") or [], d.get("sources") or []
    reqs = [r for r in (pd.get("requirements") or []) if isinstance(r, dict)]

    title = str(d.get("title", "Project Discovery Outline"))
    eyebrow, _, rest = title.partition(" — ")
    if not rest:
        eyebrow, rest = "Project Discovery", title
    meta_bits = [inputs.get("project_type", ""), f'Generated {data.get("generated_at", "")}'.strip()]

    secs: list[tuple[str, str, str]] = []   # (id, heading, inner html)

    coords = ""
    if loc.get("latitude") is not None:
        coords = esc(f"{loc.get('latitude')}, {loc.get('longitude')} "
                     f"(geocode confidence: {loc.get('geocode_confidence', 'unknown')})")
    secs.append(("location", "Location", _o_facts([
        ("Address", esc(loc.get("address") or inputs.get("address") or "")),
        ("City / County / State", esc(", ".join(x for x in [loc.get("city"), loc.get("county"), loc.get("state")] if x))),
        ("Coordinates", coords),
    ])))

    secs.append(("ecoregion", "Ecoregion", _o_facts([
        ("Level III", _o_join(eco.get("level3_name"), eco.get("level3_code"))),
        ("Level IV", _o_join(eco.get("level4_name"), eco.get("level4_code"))),
        ("Source", _o_link(eco.get("source_url"))),
    ]) + _o_para(eco.get("description"))))

    secs.append(("climate", "USDA Climate Zone", _o_facts([
        ("USDA hardiness zone", esc(clim.get("usda_hardiness_zone", ""))),
        ("Avg annual extreme min", esc(clim.get("avg_annual_extreme_min_temp_f", ""))),
        ("AHS heat zone", esc(clim.get("ahs_heat_zone", ""))),
        ("Sunset / regional zone", esc(clim.get("sunset_zone", ""))),
        ("Frost dates", esc(clim.get("frost_dates", ""))),
        ("Source", _o_link(clim.get("source_url"))),
    ]) + _o_para(clim.get("description"))))

    units = [dict(u) for u in (soil.get("dominant_map_units") or []) if isinstance(u, dict)]
    for u in units:
        u["ph"] = u.get("ph") or u.get("ph_range") or ""
    unit_cols = [("Symbol", "symbol"), ("Map unit", "name"), ("Texture", "texture"),
                 ("Drainage", "drainage_class"), ("Hyd. group", "hydrologic_group"),
                 ("pH", "ph"), ("Notes", "notes")]
    unit_cols = [(h, k) for h, k in unit_cols if any(str(u.get(k) or "").strip() for u in units)]
    units_table = ""
    if units:
        units_table = ('<div class="table-wrap"><table class="data-table"><thead><tr>'
                       + "".join(f"<th>{esc(h)}</th>" for h, _ in unit_cols) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{esc(u.get(k) or '')}</td>" for _, k in unit_cols) + "</tr>"
                                 for u in units)
                       + "</tbody></table></div>")
    secs.append(("soil", "Soil Type", _o_facts([
        ("Survey area", esc(soil.get("survey_area", ""))),
        ("Source", _o_link(soil.get("source_url"))),
    ]) + units_table + _o_para(soil.get("summary"))
        + _o_items("Landscape implications", soil.get("landscape_implications"))))

    secs.append(("neighborhood", "Neighborhood", _o_facts([
        ("Name", esc(hood.get("name", ""))),
        ("Subdivision / district", esc(hood.get("subdivision_or_district", ""))),
        ("Municipality", esc(hood.get("municipality", ""))),
        ("Source", _o_link(hood.get("source_url"))),
    ]) + _o_items("Surrounding land use", hood.get("surrounding_land_use"))
        + _o_items("Character", hood.get("character_summary"))
        + _o_items("Notable features", hood.get("notable_features"))))

    within = str(pd.get("within_pd", "unknown"))
    badge = {"yes": "Within a Planned Development (PD)", "no": "Not within a PD"}.get(within, "PD status unknown")
    req_html = ""
    if reqs:
        rows = []
        for r in reqs:
            cat = r.get("category") or r.get("topic") or ""
            text = " ".join(x for x in [str(r.get("requirement") or "").strip(),
                                        str(r.get("standard") or "").strip()] if x)
            rows.append(f"<dt>{esc(cat)}</dt><dd>{esc(text)}</dd>")
        req_html = ('<p class="outline__label">Landscape requirements</p>'
                    '<dl class="outline__reqs">' + "".join(rows) + "</dl>")
    secs.append(("zoning", "Zoning", _o_facts([
        ("PD status", f'<span class="outline__badge">{esc(badge)}</span>'),
        ("Designation", esc(pd.get("pd_designation", ""))),
        ("Base zoning", esc(pd.get("base_zoning", ""))),
        ("Ordinance", esc(pd.get("ordinance_citation", ""))),
        ("Ordinance / map link", _o_link(pd.get("ordinance_url"))),
        ("Source", _o_link(pd.get("source_url"))),
    ]) + _o_para(pd.get("summary")) + req_html
        + (f'<p class="outline__aside">{esc(pd["notes"])}</p>' if pd.get("notes") else "")))

    if gaps:
        secs.append(("gaps", "Data Gaps", '<p class="outline__label">Verify before design development</p>'
                     '<ul class="limits outline__gaps">' + "".join(f"<li>{esc(g)}</li>" for g in gaps) + "</ul>"))
    if d.get("verification_note"):
        secs.append(("verification", "Verification",
                     f'<p class="outline__verify">{esc(d["verification_note"])}</p>'))
    if srcs:
        items = []
        for s in srcs:
            if isinstance(s, dict) and s.get("url"):
                host = re.sub(r"^https?://(www\.)?", "", s["url"]).split("/")[0]
                items.append(f'<li><a href="{esc(s["url"])}" target="_blank" rel="noopener">'
                             f'{esc(s.get("title") or s["url"])}</a><span>{esc(host)}</span></li>')
            else:
                items.append(f"<li>{esc(s.get('title', '') if isinstance(s, dict) else s)}</li>")
        secs.append(("sources", "Sources", '<ol class="outline__sources">' + "".join(items) + "</ol>"))

    index = "".join(f'<li><a href="#outline-{sid}">{esc(h)}</a></li>' for sid, h, _ in secs)
    sections = "".join(f'<section class="outline__sec" id="outline-{sid}"><h4>{esc(h)}</h4>{inner}</section>'
                       for sid, h, inner in secs)
    counts = "".join(f"<li><b>{n}</b>{esc(label)}</li>" for n, label in [
        (len(srcs), "sources cited"),
        (len(gaps), "data gaps named"),
        (len(reqs), "landscape requirements read from the zoning"),
    ] if n)
    summary = f'<p class="outline__summary">{esc(d["site_summary"])}</p>' if d.get("site_summary") else ""
    return f"""<article class="outline">
  <header class="outline__head">
    <p class="outline__eyebrow">{esc(eyebrow)}</p>
    <h3 class="outline__title">{esc(rest)}</h3>
    <p class="outline__meta">{esc(" · ".join(x for x in meta_bits if x))}</p>
    {summary}
    <ul class="outline__counts">{counts}</ul>
  </header>
  <div class="outline__body">
    <nav class="outline__index" aria-label="Outline sections"><ol>{index}</ol></nav>
    <div class="outline__sections">{sections}</div>
  </div>
</article>"""


# ------------------------------------------ example year (Seasonal Color Plans)
# Renders a Seasonal Color Plans result: the four stills and the year animation
# the app wrote, and the tables from its JSON sidecar, for both modes (drawn
# from the sheet, and a seasoned render). `_src/examples/seasonal-plans.json`
# is built by copying values out of those sidecars; every number and note on
# the page comes from it.
_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _sf(x) -> str:
    return f"{round(float(x)):,} sf"


def _player(anim: dict, label: str, hint: str, extra_class: str = "") -> str:
    """Click-to-play animation in the site's own video slot. The MP4 carries
    the GIF's frames; the GIF itself is offered as the tool wrote it."""
    w, h = anim["width"] - anim["width"] % 2, anim["height"] - anim["height"] % 2
    return (
        f'<figure class="media-slot media-slot--fit {extra_class}" data-video="{esc(anim["mp4"])}" data-loop data-youtube="">'
        f'<div class="media-slot__frame" role="button" data-cursor="Play" tabindex="0" aria-label="{esc(label)}" '
        f'style="aspect-ratio: {w} / {h}">'
        f'<img class="media-slot__poster" src="{esc(anim["poster"])}" width="{anim["width"]}" height="{anim["height"]}" loading="lazy" alt="">'
        f'<span class="media-slot__play" aria-hidden="true"></span>'
        f'<span class="media-slot__hint">{esc(hint)}</span></div>'
        f'<figcaption>{anim["frames"]} frames from {esc(anim["start_day"])}, {anim["duration_ms"]} ms each. '
        f'<a href="{esc(anim["gif"])}" download>Download the GIF as the tool wrote it ({anim["gif_mb"]} MB)</a></figcaption>'
        f'</figure>')


def _calendar_rows(cal: dict) -> list[tuple[str, str]]:
    source = str(cal.get("zone_source") or "").replace("_", " ")   # as the app's own panel prints it
    zone = cal.get("usda_zone", "")
    shift = cal.get("bloom_shift_days")
    return [
        ("Location", esc(cal.get("location", ""))),
        ("USDA zone", esc(f"{zone} ({source})" if zone and source else zone)),
        ("Last frost", esc(cal.get("last_frost", ""))),
        ("Leaf-out", esc(cal.get("leaf_out", ""))),
        ("Peak fall color", esc(cal.get("fall_peak", ""))),
        ("First frost", esc(cal.get("first_frost", ""))),
        ("Bloom shift vs. North Texas", esc(f"{shift} days") if shift is not None else ""),
    ]


def _outline(extra_class: str, eyebrow: str, title: str, meta: list[str], counts: list[tuple[int, str]],
             secs: list[tuple[str, str, str]], nav_label: str) -> str:
    index = "".join(f'<li><a href="#outline-{sid}">{esc(h)}</a></li>' for sid, h, _ in secs)
    sections = "".join(f'<section class="outline__sec" id="outline-{sid}"><h4>{esc(h)}</h4>{inner}</section>'
                       for sid, h, inner in secs)
    count_html = "".join(f"<li><b>{n:,}</b>{esc(label)}</li>" for n, label in counts if n)
    return f"""<article class="outline {extra_class}">
  <header class="outline__head">
    <p class="outline__eyebrow">{esc(eyebrow)}</p>
    <h3 class="outline__title">{esc(title)}</h3>
    <p class="outline__meta">{esc(" · ".join(x for x in meta if x))}</p>
    <ul class="outline__counts">{count_html}</ul>
  </header>
  <div class="outline__body">
    <nav class="outline__index" aria-label="{esc(nav_label)}"><ol>{index}</ol></nav>
    <div class="outline__sections">{sections}</div>
  </div>
</article>"""


def seasonal_example_html(data: dict) -> str:
    plan, cal, gif = data["plan"], data["plan"]["calendar"], data["gif"]
    sheet = data.get("sheet", "")
    areas = plan.get("areas") or []
    total_areas = sum(int(a.get("areas") or 0) for a in areas)

    secs: list[tuple[str, str, str]] = []
    for s in data["seasons"]:
        key, date_ = s["season"], s["date"]
        page, full = s["image"]["page"], s["image"]["full"]
        showing = (plan["seasons"].get(key) or {}).get("showing") or []
        names = ", ".join(f'{x.get("name", "")} {x.get("note", "")}' for x in showing)
        chips = "".join(
            f'<li><i style="background:{x["hex"]}"></i>{esc(x.get("name", ""))}<span>{esc(x.get("note", ""))}</span></li>'
            for x in showing if _HEX_RE.match(str(x.get("hex", ""))))
        figure = (
            f'<figure class="sheet"><a class="sheet__page" href="{esc(full["src"])}" target="_blank" rel="noopener" '
            f'data-cursor="Enlarge" aria-label="Open the {esc(key)} plan at full size">'
            f'<img src="{esc(page["src"])}" width="{page["width"]}" height="{page["height"]}" loading="lazy" '
            f'alt="{esc(key.capitalize())} plan of sheet {esc(sheet)} on {esc(date_)}: planting beds and tree canopies '
            f'painted in that day\'s colors. Showing: {esc(names)}."></a>'
            f'<figcaption>{esc(date_)} · {full["width"]:,} × {full["height"]:,} px · '
            f'<a href="{esc(full["src"])}" target="_blank" rel="noopener">Open at full size</a></figcaption></figure>')
        legend = (f'<p class="outline__label">Showing on {esc(date_)}</p><ul class="season__showing">{chips}</ul>'
                  if chips else "")
        secs.append((key, key.capitalize(), figure + legend))

    secs.append(("year", "The year",
                 _player(gif, f"Play the year on sheet {sheet}", f'{gif["frames"]} frames · {gif["seconds"]} s')))

    secs.append(("growing-year", "The site's growing year", _o_facts(_calendar_rows(cal))))

    size = plan.get("plan_size_ft") or []
    notes = "".join(f"<li>{esc(n)}</li>" for n in plan.get("notes") or [])
    secs.append(("drawing", "What the drawing gave us", _o_facts([
        ("Sheet", esc(sheet)),
        ("Sheet scale", esc(plan.get("scale", ""))),
        ("Plan size", esc(f"{size[0]} × {size[1]} ft") if len(size) == 2 else ""),
        ("Planted ground", esc(_sf(plan["planted_sf"])) if plan.get("planted_sf") else ""),
        ("Trees drawn", str((plan.get("canopies") or {}).get("total", ""))),
        ("Plants on the schedule", str(data.get("schedule_plants", ""))),
    ]) + (f'<p class="outline__label">Notes from the run</p><ul class="limits outline__gaps">{notes}</ul>' if notes else "")))

    rows = "".join(
        f'<tr><td>{esc(a.get("code", ""))}</td><td>{esc(a.get("name", ""))}</td><td>{int(a.get("areas") or 0)}</td>'
        f'<td>{esc(_sf(a.get("called_sf") or 0))}</td><td>{esc(_sf(a.get("drawn_sf") or 0))}</td></tr>'
        for a in areas)
    secs.append(("areas", "Planting areas drawn",
                 '<p class="outline__label">Called out on the sheet against drawn by the tool, per plant</p>'
                 '<div class="table-wrap"><table class="data-table season__areas"><thead><tr>'
                 "<th>Code</th><th>Plant</th><th>Areas</th><th>Called out</th><th>Drawn</th>"
                 "</tr></thead><tbody>" + rows + "</tbody></table></div>"))

    return _outline(
        "outline--seasons", "Seasonal color plans · drawn from the sheet",
        f"Sheet {sheet}, through the year",
        [cal.get("location", ""), f'USDA {cal.get("usda_zone", "")}', f'Generated {data.get("generated_at", "")}'],
        [(total_areas, "planting areas painted"), (len(areas), "plants drawn"),
         ((plan.get("canopies") or {}).get("total", 0), "tree canopies"),
         (round(float(plan.get("planted_sf") or 0)), "square feet of planted ground"),
         (gif["frames"], "frames in the year")],
        secs, "Parts of this run")


def season_render_html(data: dict) -> str:
    r = data["render"]
    gif, seg, mix, crowns = r["gif"], r.get("segments") or {}, r.get("tree_mix") or {}, r.get("crowns") or {}

    cells = []
    for s in r["seasons"]:
        key, date_ = s["season"], s["date"]
        page, full = s["image"]["page"], s["image"]["full"]
        cells.append(
            f'<figure class="sheet"><a class="sheet__page" href="{esc(full["src"])}" target="_blank" rel="noopener" '
            f'data-cursor="Enlarge" aria-label="Open the {esc(key)} render larger">'
            f'<img src="{esc(page["src"])}" width="{page["width"]}" height="{page["height"]}" loading="lazy" '
            f'alt="The illustrative render recolored for {esc(key)}, {esc(date_)}."></a>'
            f'<figcaption><strong>{esc(key.capitalize())}</strong> · {esc(date_)}</figcaption></figure>')
    secs: list[tuple[str, str, str]] = [
        ("render-seasons", "Four seasons", '<div class="season__strip">' + "".join(cells) + "</div>"),
        ("render-year", "The year",
         _player(gif, "Play the year on the render", f'{gif["frames"]} frames · {gif["seconds"]} s', "media-slot--portrait")),
    ]
    src = r.get("source_size") or []
    share = mix.get("evergreen_share")
    notes = "".join(f"<li>{esc(n)}</li>" for n in r.get("notes") or [])
    secs.append(("render-read", "What it read", _o_facts([
        ("Render size", esc(f"{src[0]:,} × {src[1]:,} px") if len(src) == 2 else ""),
        ("Tree canopy", esc(f'{seg["canopy_pct"]}% of the image') if seg.get("canopy_pct") is not None else ""),
        ("Lawn", esc(f'{seg["lawn_pct"]}% of the image') if seg.get("lawn_pct") is not None else ""),
        ("Crowns found", str(crowns.get("total", ""))),
        ("Kept evergreen", str(crowns.get("evergreen", ""))),
        ("Evergreen share", esc(f"{share * 100:.1f}%, from the {mix.get('source', '')}") if share is not None else ""),
        ("Trees on the schedule", str(mix.get("trees_counted", ""))),
    ]) + (f'<p class="outline__label">Notes from the run</p><ul class="limits outline__gaps">{notes}</ul>' if notes else "")))

    cal = r.get("calendar") or {}
    return _outline(
        "outline--seasons", "Seasonal color plans · seasoned render",
        "The office's render, through the year",
        [cal.get("location", ""), f'USDA {cal.get("usda_zone", "")}', f'Generated {r.get("generated_at", "")}'],
        [(crowns.get("total", 0), "tree crowns found"), (crowns.get("evergreen", 0), "kept evergreen"),
         (mix.get("trees_counted", 0), "trees on the schedule"), (gif["frames"], "frames in the year")],
        secs, "Parts of this run")


# -------------------------------------------------- example chart (Bloom Chart)
# Renders a Bloom Chart result: the chart the app drew, and every row of data
# it was drawn from, out of the app's JSON. `_src/examples/bloom-chart.json`
# is a trimmed copy of that JSON; every name, month, color and score on the
# page comes from it.
_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_HABITS = {"evergreen": "Evergreen", "semi_evergreen": "Semi-evergreen",
           "deciduous": "Deciduous", "herbaceous": "Herbaceous"}


def _bloom_months(segments) -> set[int]:
    """Months (1-12) covered by a row's bloom windows; a window may wrap the year end."""
    months: set[int] = set()
    for seg in segments or []:
        a, b = int(seg[0]), int(seg[1])
        m = a
        while True:
            months.add(m)
            if m == b:
                break
            m = m % 12 + 1
    return months


def _bloom_window(row: dict) -> str:
    segs = row.get("bloom_segments") or []
    if not segs:
        return "No bloom charted"
    return ", ".join(_MONTHS[int(a) - 1] if a == b else f"{_MONTHS[int(a) - 1]} to {_MONTHS[int(b) - 1]}"
                     for a, b in segs)


def bloom_example_html(data: dict) -> str:
    meta, chart = data["meta"], data["chart"]
    sections = data.get("sections") or []
    rows = [r for s in sections for r in s.get("rows") or []]
    skipped = data.get("skipped") or []
    blooming = [r for r in rows if r.get("bloom_segments")]
    flagged = [r for r in rows if r.get("needs_review")]
    validated = [r for r in rows if r.get("source") == "user"]

    secs: list[tuple[str, str, str]] = []
    page, full = chart["page"], chart["full"]
    secs.append(("chart", "The chart", (
        f'<figure class="sheet"><a class="sheet__page" href="{esc(full["src"])}" target="_blank" rel="noopener" '
        f'data-cursor="Enlarge" aria-label="Open the chart at full size">'
        f'<img src="{esc(page["src"])}" width="{page["width"]}" height="{page["height"]}" loading="lazy" '
        f'alt="The seasonal interest chart: a strip of garden color by month over a matrix of {len(rows)} plants, '
        f'each with its bloom window drawn as a bar in the flower color and evergreens as year-round green bands. '
        f'Every row is listed in the tables below."></a>'
        f'<figcaption>{full["width"]:,} × {full["height"]:,} px · '
        f'<a href="{esc(full["src"])}" target="_blank" rel="noopener">Open at full size</a> · '
        f'<a href="{esc(chart["svg"])}" download>Download the SVG</a></figcaption></figure>')))

    counts = [sum(1 for r in blooming if m in _bloom_months(r["bloom_segments"])) for m in range(1, 13)]
    secs.append(("by-month", "In bloom, by month",
                 '<p class="outline__label">How many of the charted plants are in their bloom window each month</p>'
                 '<div class="table-wrap"><table class="data-table bloom__months"><thead><tr>'
                 + "".join(f"<th>{m}</th>" for m in _MONTHS) + "</tr></thead><tbody><tr>"
                 + "".join(f"<td>{n}</td>" for n in counts) + "</tr></tbody></table></div>"))

    for s in sections:
        body = []
        for r in s.get("rows") or []:
            habit = _HABITS.get(r.get("foliage_habit") or "", r.get("foliage_habit") or "")
            shade = r.get("foliage_shade")
            foliage = f"{habit}, {shade}" if habit and shade else habit
            hexv = str(r.get("bloom_hex") or "")
            color = (f'<i class="swatch" style="background:{hexv}"></i>{esc(r.get("bloom_color") or "")}'
                     if _HEX_RE.match(hexv) else esc(r.get("bloom_color") or ""))
            if r.get("source") == "user":
                status = "Validated"
            else:
                conf = r.get("confidence")
                status = "AI" + (f" · {conf}" if conf is not None else "")
            if r.get("needs_review"):
                status += '<b class="bloom__flag">review</b>'
            note = (f'<span class="bloom__note">{esc(r["bloom_notes"])}</span>' if r.get("bloom_notes") else "")
            body.append(
                f'<tr><td>{esc(r.get("common_name", ""))}<i>{esc(r.get("botanical_name", ""))}</i>{note}</td>'
                f'<td>{esc(r.get("code", ""))}</td><td>{esc(r.get("qty", ""))}</td><td>{esc(foliage)}</td>'
                f'<td>{esc(_bloom_window(r))}</td><td>{color}</td><td>{status}</td></tr>')
        label = str(s.get("label", "")).capitalize()
        secs.append((f'rows-{s.get("key", "")}', label,
                     '<div class="table-wrap"><table class="data-table bloom__rows"><thead><tr>'
                     "<th>Plant</th><th>Code</th><th>Qty</th><th>Foliage</th><th>Bloom window</th>"
                     "<th>Flower color</th><th>Status</th></tr></thead><tbody>"
                     + "".join(body) + "</tbody></table></div>"))

    if skipped:
        secs.append(("skipped", "Left off the chart",
                     '<p class="outline__label">Schedule lines the tool did not chart, and why</p>'
                     '<ul class="limits outline__gaps">'
                     + "".join(f'<li>{esc(x.get("code", ""))}: {esc(x.get("reason", ""))}</li>' for x in skipped)
                     + "</ul>"))

    research = data.get("research") or {}
    secs.append(("status", "Where the data stands", _o_facts([
        ("Plants charted", str(len(rows))),
        ("With bloom or foliage data", str((data.get("coverage") or {}).get("with_data", ""))),
        ("Missing data", str((data.get("coverage") or {}).get("no_data", ""))),
        ("AI-researched", str(len(rows) - len(validated))),
        ("Validated by the office", str(len(validated))),
        ("Flagged for review", esc(", ".join(r.get("code", "") for r in flagged)) or "0"),
        ("Researched in this run", str(research.get("researched", ""))),
    ])))

    return _outline(
        "outline--bloom", f'{str(meta.get("title", "Seasonal interest")).capitalize()} · bloom chart',
        f"{len(rows)} plants, month by month",
        [f'Generated {meta.get("generated", "")}',
         f'Peak bloom: {meta["peak_month"]}' if meta.get("peak_month") else ""],
        [(len(rows), "plants charted"), (len(blooming), "with a bloom window"),
         (data.get("schedule_lines") or 0, "lines on the plant schedule"),
         (len(skipped), "lines left off"), (len(flagged), "flagged for review")],
        secs, "Parts of this chart")


# --------------------------------------------- example report (Sun & Shade Check)
# Renders one Sun & Shade run on a finished plan: the summary, the two maps as
# they appeared on screen, and every flagged row, out of the report the app
# wrote. `_src/examples/sun-shade.json` is a trimmed copy of that report.
def _plain(s) -> str:
    """'part_shade..full_sun' -> 'part shade to full sun' (the report's own classes, spelled out)."""
    return str(s or "").replace("..", " to ").replace("_", " ")


def _table(cls: str, heads: list[str], rows: list[list[str]]) -> str:
    return ('<div class="table-wrap"><table class="data-table ' + cls + '"><thead><tr>'
            + "".join(f"<th>{esc(h)}</th>" for h in heads) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
            + "</tbody></table></div>")


def _shot_fig(shot: dict, alt: str, caption: str) -> str:
    return (f'<figure class="sheet"><a class="sheet__page" href="{esc(shot["src"])}" target="_blank" rel="noopener" '
            f'data-cursor="Enlarge" aria-label="Open this image at full size">'
            f'<img src="{esc(shot["src"])}" width="{shot["width"]}" height="{shot["height"]}" loading="lazy" alt="{esc(alt)}"></a>'
            f"<figcaption>{esc(caption)}</figcaption></figure>")


def sunshade_example_html(data: dict) -> str:
    sun, water = data["sun_counts"], data["water_counts"]
    shots = data["shots"]
    sheets = ", ".join(f'{s["sheet"]} ({round(float(s["confidence"]) * 100)}%)' for s in data.get("sheets_registered") or [])
    skipped = "; ".join(f'{u["sheet"]}: {u["n_labels"]} labels, {u["reason"]}' for u in data.get("unchecked") or [])

    secs: list[tuple[str, str, str]] = []
    secs.append(("summary", "Run summary",
                 '<p class="outline__label">The summary as the run wrote it</p><ul class="limits outline__gaps">'
                 + "".join(f"<li>{esc(x)}</li>" for x in data.get("summary_lines") or []) + "</ul>"
                 + _o_facts([
                     ("Plants on the schedule", str(data.get("schedule_species", ""))),
                     ("Labels read", str(data.get("labels_total", ""))),
                     ("Labels checked", str(data.get("labels_checked", ""))),
                     ("Sheets lined up, and how sure", esc(sheets)),
                     ("Sheets not checked", esc(skipped)),
                     ("Adjacent means within", esc(f'{data.get("neighbor_ft")} ft')),
                 ])))

    secs.append(("light-map", "Light map", _shot_fig(
        shots["light-map"],
        "The site plan with building masses in color and the year's shadow drawn in grey. Red numbered markers "
        "sit on each plant in the wrong light; green dots mark plants that suit their light.",
        "As it appeared on screen in the recorded run. Each red number matches a row in the table below.")))

    secs.append(("light-rows", "Plants in the wrong light", _table("sun__rows",
        ["No.", "Sheet", "Label", "Plant", "Spot gets", "Intense sun", "Plant needs", "What the run said"],
        [[str(r.get("n", "")), esc(r.get("sheet", "")), esc(r.get("label", "")), esc(r.get("plant", "")),
          esc(_plain(r.get("measured"))), esc(f'{r.get("intense")} h') if r.get("intense") is not None else "",
          esc(_plain(r.get("needs"))), esc(_plain(r.get("detail")))] for r in data.get("sun_rows") or []])))

    secs.append(("water-map", "Water map", _shot_fig(
        shots["water-map"],
        "The same site plan with every plant label colored by water use: low, medium, or high. Lines join "
        "low-water plants to high-water plants drawn within the set distance.",
        "As it appeared on screen in the recorded run. Lines join low-water and high-water plants drawn close together.")))

    secs.append(("water-pairs", "Opposing water use, by plant pair", _table("sun__pairs",
        ["One plant", "Water", "Its neighbor", "Water", "Places"],
        [[esc(p.get("a_plant", "")) + f'<i>{esc(p.get("a_code", ""))}</i>', esc(p.get("a_water", "")),
          esc(p.get("b_plant", "")) + f'<i>{esc(p.get("b_code", ""))}</i>', esc(p.get("b_water", "")),
          str(p.get("places", ""))] for p in data.get("water_species_pairs") or []])))

    secs.append(("water-rows", "Labels in low-to-high adjacency", _table("sun__water",
        ["No.", "Sheet", "Label", "Plant", "Water"],
        [[str(r.get("n", "")), esc(r.get("sheet", "")), esc(r.get("label", "")), esc(r.get("plant", "")),
          esc(r.get("water", ""))] for r in data.get("water_rows") or []])))

    secs.append(("assumed", "What it assumed for each plant",
                 '<p class="outline__label">The light band and water use the plant library held on the day of the run</p>'
                 + _table("sun__species",
                          ["Code", "Plant", "Light it tolerates", "Water use", "Labels", "Wrong light", "Low-to-high"],
                          [[esc(s.get("code", "")), esc(s.get("plant", "")), esc(_plain(s.get("light_band")) or "no data"),
                            esc(s.get("water") or "no data"), str(s.get("labels", "")), str(s.get("wrong_light", "")),
                            str(s.get("severe_water", ""))] for s in data.get("species") or []])))

    unknown = data.get("unknown_rows") or []
    if unknown:
        secs.append(("no-data", "Not checked",
                     '<p class="outline__label">Labels the run could not judge, and why</p><ul class="limits outline__gaps">'
                     + "".join(f'<li>{esc(u.get("sheet", ""))} · {esc(u.get("label", ""))}: {esc(u.get("why", ""))}</li>'
                               for u in unknown) + "</ul>"))

    return _outline(
        "outline--sun", "Sun & shade check · a finished plan",
        f'{data.get("labels_checked", "")} labels against a year of shadow',
        [f'Run {data.get("run_date", "")}', f'Adjacent within {data.get("neighbor_ft")} ft'],
        [(data.get("labels_checked", 0), "labels checked"), (sun.get("ok", 0), "suit their light"),
         (sun.get("fail", 0), "in the wrong light"),
         ((data.get("summary_water") or {}).get("severe_labels") or 0, "beside opposing water use"),
         (sun.get("unknown", 0), "with no data")],
        secs, "Parts of this report")


# ----------------------------------------------- example report (Set Hyperlinks)
# Renders one Set Hyperlinks run: the sheets it indexed and every link it
# wrote, out of the report the app saved beside the linked PDF.
def links_example_html(data: dict) -> str:
    sheets, links = data.get("sheets") or [], data.get("links") or []
    kinds = data.get("links_by_kind") or {}
    unresolved = data.get("unresolved") or []

    def jump(l: dict) -> str:
        return f'zoom to detail {l.get("detail")}' if l.get("dest") == "detail" else "page"

    secs: list[tuple[str, str, str]] = []
    secs.append(("sheets", "Sheets", _table("rep__table",
        ["Sheet", "Title", "Details indexed", "Links out"],
        [[esc(s.get("sheet", "")), esc(s.get("title", "")),
          esc(", ".join(str(x) for x in s.get("details_indexed") or [])) or "none", str(s.get("links_out", 0))]
         for s in sheets])))
    secs.append(("links", "Links created", _table("rep__table",
        ["On sheet", "Reference", "Goes to", "Lands on", "Matched"],
        [[esc(l.get("from", "")), esc(l.get("text", "")), esc(l.get("to", "")), esc(jump(l)),
          "by sheet number" if l.get("resolution") == "fuzzy" else esc(l.get("resolution") or "")] for l in links])))
    if unresolved:
        body = '<ul class="limits outline__gaps">' + "".join(f"<li>{esc(json.dumps(u, ensure_ascii=False))}</li>" for u in unresolved) + "</ul>"
    else:
        body = "<p>None in this set. Every reference it found points at a sheet or detail in the PDF.</p>"
    secs.append(("unresolved", "Unresolved references", body))

    return _outline(
        "outline--links", "Set hyperlinks · one CD set",
        f'{data.get("links_total", len(links))} links across {data.get("pages", len(sheets))} sheets',
        [f'Linked {data.get("generated_at", "")}'],
        [(data.get("pages", 0), "sheets read"), (data.get("links_total", 0), "links written"),
         (data.get("links_detail_zoom", 0), "zoom to their detail"), (kinds.get("matchline", 0), "matchlines"),
         (kinds.get("sheet_ref", 0), "sheet references")],
        secs, "Parts of this report")


# ------------------------------------------------ example run (DD to CD Placer)
# Renders the summary of one logged DD to CD run out of the report the tool
# saved. `_src/examples/dd-to-cd.json` is a trimmed copy (no handles, no paths).
def ddcd_example_html(data: dict) -> str:
    reg = data.get("registration") or {}
    skips = data.get("mass_skips") or {}
    used = data.get("plants_used") or {}
    unresolved = data.get("unresolved_codes") or {}
    img = data.get("image") or {}

    def pct(x) -> str:
        return f"{float(x) * 100:.0f}%" if x is not None else ""

    secs: list[tuple[str, str, str]] = []
    secs.append(("did", "What the run did", _o_facts([
        ("Sketch image", esc(f'{img.get("width", 0):,} × {img.get("height", 0):,} px') if img else ""),
        ("Plants on the project palette", str(data.get("palette_plants", ""))),
        ("Color masses traced", str(data.get("masses_input", ""))),
        ("Masses kept", str(data.get("masses_kept", ""))),
        ("Skipped as lawn or concept", str(skips.get("lawn_or_concept", ""))),
        ("Skipped as tree regions", str(skips.get("tree_region", ""))),
        ("Beds found in the drawing", str(data.get("beds_total", ""))),
        ("Hatches drawn", str(data.get("created", ""))),
        ("Earlier hatches removed", str(data.get("deleted", ""))),
        ("Hatches placed unresolved", str(data.get("unresolved_placed", ""))),
    ])))
    secs.append(("alignment", "How the sketch lined up", _o_facts([
        ("Overlap before refinement", esc(pct(reg.get("iou_before")))),
        ("Overlap after refinement", esc(pct(reg.get("iou_after")))),
        ("Alignment check", esc(reg.get("gate", ""))),
    ]) + "<p>Overlap is the share of the sketch's planting that lands on the drawing's beds once the two are laid "
         "over each other, as the run measured it.</p>"))
    secs.append(("plants", "Plant areas drawn, by code", _table("rep__table",
        ["Code", "Hatches", "Resolved"],
        [[esc(code), str(n), "no, label not on the palette" if code in unresolved else "yes"]
         for code, n in sorted(used.items(), key=lambda kv: -kv[1])])))
    other = [(k, data[k]) for k in ("lawn_hatched", "lawn_left", "regions_requested", "mass_tracing") if k in data]
    if other:
        secs.append(("other", "Other fields in the report",
                     '<p class="outline__label">Shown under the names the report uses</p>'
                     + _o_facts([(k, esc(v)) for k, v in other])))

    return _outline(
        "outline--ddcd", "DD to CD · one logged run",
        f'{data.get("created", "")} hatches across {data.get("beds_total", "")} beds',
        [f'Logged {data.get("logged", "")}', "an earlier release than the current one"],
        [(data.get("beds_total", 0), "beds found"), (data.get("created", 0), "hatches drawn"),
         (len(used), "plant codes used"), (data.get("unresolved_placed", 0), "placed unresolved")],
        secs, "Parts of this run")


# ------------------------------------------------------ examples and the gate
# Placeholder in a tool's partial -> (renderer, extra publish checks).
EXAMPLES = {
    "example_outline": (discovery_outline_html, None),
    "example_sheets": (palette_sheets_html, palette_publish_notes),
    "example_seasons": (seasonal_example_html, None),
    "example_season_render": (season_render_html, None),
    "example_bloom": (bloom_example_html, None),
    "example_sunshade": (sunshade_example_html, None),
    "example_links": (links_example_html, None),
    "example_ddcd": (ddcd_example_html, None),
}


def gate_notes(slug: str, data: dict) -> list[str]:
    """What an example still needs before it may go public. An example file
    lists the items under gate.notes; setting gate.cleared to true (the owner's
    decision) silences them."""
    gate = data.get("gate") or {}
    if gate.get("cleared") or not gate.get("notes"):
        return []
    return ([f"{slug} example is not cleared for publishing "
             f"(set gate.cleared to true in _src/examples/{slug}.json once approved):"]
            + [f"    {n}" for n in gate["notes"]])


# ------------------------------------------------------------- design phases
# The app lays a project's tools out in this order; the site follows it.
PHASES = [
    ("pre-design", "1", "Pre-Design", "Day one, from just the address."),
    ("concept", "2", "Concept and Schematic Design",
     "The pieces a client sees first: code research, the palette, bloom and seasonal color."),
    ("dd", "3", "Design Development", "The designer's sketch becomes the plant list and the schedule."),
    ("cd", "4", "Construction Documents",
     "Inside AutoCAD, on a <strong>GJ Auto</strong> ribbon tab. The app never opens or drives AutoCAD for you; "
     "you open the drawing, you run the command."),
    ("review", "5", "Review and QA", "Checks on the finished set before it goes out."),
    ("office", "", "Outside a project", "Needs no project."),
]
_PHASE_ORDER = {key: i for i, (key, *_rest) in enumerate(PHASES)}


def phase_of(t: dict) -> tuple[str, str, str, str]:
    for p in PHASES:
        if p[0] == t.get("phase"):
            return p
    sys.exit(f'tools.json: {t["slug"]} has no valid "phase" (one of {", ".join(_PHASE_ORDER)})')


def phase_label(t: dict) -> str:
    _, num, name, _ = phase_of(t)
    return f"{num} · {name}" if num else name


def tools_by_phase_html(tools: list[dict]) -> str:
    out = []
    for key, num, name, note in PHASES:
        group = [t for t in tools if t.get("phase") == key]
        if not group:
            continue
        out.append(
            f'<div class="phase">\n'
            f'  <div class="phase__head reveal"><span class="phase__num">{esc(num) or "+"}</span>'
            f'<h2 class="phase__name">{esc(name)}</h2></div>\n'
            f'  <p class="phase__note reveal">{note}</p>\n'
            f'  <ul class="tool-grid">\n' + "\n".join(tool_card(t) for t in group) + "\n  </ul>\n</div>")
    return "\n".join(out)


def phase_list_html(tools: list[dict]) -> str:
    """The design phases as a plain list, each with links to its tools."""
    rows = []
    for key, num, name, note in PHASES:
        group = [t for t in tools if t.get("phase") == key]
        if not group:
            continue
        links = " · ".join(f'<a href="/tools/{t["slug"]}/">{esc(t["name"])}</a>' for t in group)
        rows.append(f'<li class="reveal"><span class="phase__num">{esc(num) or "+"}</span><div>'
                    f'<h3>{esc(name)}</h3><p>{note}</p><p class="phase-list__tools">{links}</p></div></li>')
    return '<ol class="phase-list">\n' + "\n".join(rows) + "\n</ol>"


def tool_jsonld(site: dict, t: dict) -> str:
    """Structured data for a tool page: what the software is, and where the
    page sits in the site."""
    base = site["url"].rstrip("/")
    url = f"{base}/tools/{t['slug']}/"
    app = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": t["name"],
           "description": t["meta_description"], "applicationCategory": "DesignApplication",
           "operatingSystem": "Windows", "url": url,
           "publisher": {"@type": "Organization", "name": site["name"], "url": base}}
    if t.get("share_image"):
        app["image"] = base + t["share_image"]
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Tools", "item": f"{base}/tools/"},
        {"@type": "ListItem", "position": 2, "name": t["name"], "item": url}]}
    return "\n".join('<script type="application/ld+json">'
                     + json.dumps(x, ensure_ascii=False).replace("</", "<\\/") + "</script>"
                     for x in (app, crumbs))


def tool_page(site: dict, layout: str, tpl: str, tools: list[dict], t: dict, i: int) -> str:
    cat = "Inside AutoCAD" if t["category"] == "autocad" else "In the desktop app"
    related = [x for x in tools if x["slug"] in t.get("related", [])]
    related_html = "".join(
        f'<li><a href="/tools/{r["slug"]}/">{esc(r["name"])}</a><span>{esc(r["short"])}</span></li>'
        for r in related
    )
    prev_t = tools[i - 1] if i > 0 else None
    next_t = tools[i + 1] if i + 1 < len(tools) else None
    pager = ""
    if prev_t:
        pager += f'<a class="pager__prev" href="/tools/{prev_t["slug"]}/">← {esc(prev_t["name"])}</a>'
    if next_t:
        pager += f'<a class="pager__next" href="/tools/{next_t["slug"]}/">{esc(next_t["name"])} →</a>'
    facts = "".join(
        f'<div class="stat reveal"><span class="stat__num">{esc(f["num"])}</span>'
        f'<span class="stat__label">{esc(f["label"])}</span></div>'
        for f in t.get("facts", [])
    )
    how_block = ""
    if t.get("how"):
        how_block = ('<h2 class="h-section reveal">How a run goes</h2>\n'
                     f'    <ol class="steps reveal">{li(t["how"])}</ol>')
    jump = ""
    if t.get("jump"):
        links = "".join(f'<a href="{esc(href)}">{esc(label)}</a>' for label, href in t["jump"])
        jump = f'<nav class="page-head__jump reveal" aria-label="On this page">{links}</nav>'
    body = render(tpl, {
        "how_block": how_block,
        "jump": jump,
        "feature": feature_html(site, t),
        "name": esc(t["name"]),
        "cat": esc(f"{phase_label(t)} · {cat}"),
        "command": (f'<span class="page-head__cmd">{esc(t["command"])}</span>' if t.get("command") else ""),
        "tags": esc(t.get("tags", "")),
        "lede": t["lede"],
        "summary": t["summary"],
        "inputs": li(t["inputs"]),
        "outputs": li(t["outputs"]),
        "limits": li(t["limits"]),
        "film": film_html(t),
        "facts": facts,
        "facts_note": (f'<p class="stats__note reveal">{t["facts_note"]}</p>' if t.get("facts_note") else ""),
        "related": related_html,
        "pager": pager,
        "requires": li(t.get("requires", [])),
    })
    meta = {
        "title": t["name"],
        "description": t["meta_description"],
        "path": f"/tools/{t['slug']}/",
        "nav": "tools",
        "page_class": "page page--tool",
        "extra_head": tool_jsonld(site, t),
        "og_image": t.get("share_image", ""),
    }
    return page_shell(site, layout, tools, meta, body)


# ----------------------------------------------------------------------- main
def build() -> list[str]:
    site = load_site()
    layout = (SRC / "layout.html").read_text(encoding="utf-8")
    tools = json.loads((SRC / "tools.json").read_text(encoding="utf-8"))
    tool_tpl = (SRC / "tool.html").read_text(encoding="utf-8")
    tools.sort(key=lambda t: _PHASE_ORDER[phase_of(t)[0]])   # stable: file order within a phase
    written: list[str] = []
    PUBLISH_NOTES.clear()

    # content pages
    for src in sorted((SRC / "pages").glob("*.html")):
        raw = src.read_text(encoding="utf-8")
        m = META_RE.match(raw)
        if not m:
            sys.exit(f"{src.name}: missing <!-- meta {{...}} --> block at top")
        meta = json.loads(m.group(1))
        body = raw[m.end():]
        # page-level macros
        body = body.replace("{{tools_by_phase}}", tools_by_phase_html(tools))
        body = body.replace("{{phase_list}}", phase_list_html(tools))
        body = body.replace("{{tool_cards}}", "\n".join(tool_card(t) for t in tools))
        body = body.replace("{{tool_cards_autocad}}", "\n".join(tool_card(t) for t in tools if t["category"] == "autocad"))
        body = body.replace("{{tool_cards_browser}}", "\n".join(tool_card(t) for t in tools if t["category"] == "browser"))
        body = body.replace("{{booking}}", booking_html(site))
        body = body.replace("{{contact_form}}", contact_form_html(site))
        body = body.replace("{{pricing_floor}}", pricing_floor_html(site))
        body = body.replace("{{email}}", esc(site["email"]))
        dest = out_path(meta["path"])
        write(dest, page_shell(site, layout, tools, meta, body))
        if not meta.get("noindex"):
            written.append(meta["path"])

    # tool pages
    for i, t in enumerate(tools):
        dest = out_path(f"/tools/{t['slug']}/")
        write(dest, tool_page(site, layout, tool_tpl, tools, t, i))
        written.append(f"/tools/{t['slug']}/")

    # sitemap
    today = date.today().isoformat()
    urls = "\n".join(
        f"  <url><loc>{site['url'].rstrip('/')}{p}</loc><lastmod>{today}</lastmod></url>"
        for p in sorted(written)
    )
    write(ROOT / "sitemap.xml",
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "\n</urlset>\n")
    return written


# ---------------------------------------------------------------- booking etc
def booking_html(site: dict) -> str:
    """The scheduler embed. Which service is decided once, in site.json, so the
    page copy never has to change when the account is set up."""
    b = site.get("booking") or {}
    provider = (b.get("provider") or "none").lower()
    url = b.get("url", "")
    email = esc(site["email"])
    if provider == "google" and url:
        return (f'<div class="embed embed--tall"><iframe src="{esc(url)}" title="Book a time with Logic Systems" '
                f'loading="lazy" frameborder="0"></iframe></div>'
                f'<p class="embed__fallback">Calendar not loading? <a href="{esc(url)}" target="_blank" rel="noopener">Open the booking page</a> or email <a href="mailto:{email}">{email}</a>.</p>')
    if provider == "cal" and url:
        # url is the cal.com link, e.g. https://cal.com/jayden/30min
        slug = url.split("cal.com/", 1)[-1]
        return (f'<div class="embed embed--tall" id="calEmbed" data-cal-link="{esc(slug)}"></div>'
                f'<script>(function (C, A, L) {{ let p = function (a, ar) {{ a.q.push(ar); }}; let d = C.document; C.Cal = C.Cal || function () {{ let cal = C.Cal; let ar = arguments; if (!cal.loaded) {{ cal.ns = {{}}; cal.q = cal.q || []; d.head.appendChild(d.createElement("script")).src = A; cal.loaded = true; }} if (ar[0] === L) {{ const api = function () {{ p(api, arguments); }}; const namespace = ar[1]; api.q = api.q || []; typeof namespace === "string" ? (cal.ns[namespace] = api) && p(api, ar) : p(cal, ar); return; }} p(cal, ar); }}; }})(window, "https://app.cal.com/embed/embed.js", "init");'
                f'Cal("init", {{origin: "https://cal.com"}}); Cal("inline", {{elementOrSelector: "#calEmbed", calLink: "{esc(slug)}", layout: "month_view"}}); Cal("ui", {{theme: "dark", hideEventTypeDetails: false}});</script>'
                f'<p class="embed__fallback">Calendar not loading? <a href="{esc(url)}" target="_blank" rel="noopener">Open the booking page</a> or email <a href="mailto:{email}">{email}</a>.</p>')
    if provider == "calendly" and url:
        return (f'<div class="embed embed--tall"><iframe src="{esc(url)}?hide_gdpr_banner=1&background_color=0b0d08&text_color=ece7da&primary_color=c8a24a" '
                f'title="Book a time with Logic Systems" loading="lazy" frameborder="0"></iframe></div>'
                f'<p class="embed__fallback">Calendar not loading? <a href="{esc(url)}" target="_blank" rel="noopener">Open the booking page</a> or email <a href="mailto:{email}">{email}</a>.</p>')
    # no scheduler yet: an honest email path with a prefilled message
    subject = "Call with Logic Systems"
    body = ("Hi Jayden,%0A%0AI'd like a 30-minute call about the tools.%0A%0A"
            "Firm: %0AWhat we draft in: AutoCAD / Land F/X (yes/no)%0A"
            "Tools I'm curious about: %0ATimes that work (Central): %0A")
    return (f'<div class="book-fallback reveal">'
            f'<p class="book-fallback__lead">Scheduling opens by email for now. Send three times that work for you and you\'ll get a calendar invite with a video link within one business day.</p>'
            f'<a class="btn btn--primary" href="mailto:{email}?subject={subject}&body={body}" data-magnet>Email three times that work</a>'
            f'<p class="book-fallback__note">Or write to <a href="mailto:{email}">{email}</a> in your own words.</p>'
            f'</div>')


def contact_form_html(site: dict) -> str:
    """Contact form. Web3Forms (recommended: 250/mo free, plain HTML POST,
    honeypot + optional hCaptcha) or Formspree. Nothing configured = email only."""
    f = site.get("forms") or {}
    provider = (f.get("provider") or "").lower()
    email = esc(site["email"])
    if provider == "web3forms" and f.get("access_key"):
        action = "https://api.web3forms.com/submit"
        hidden = (f'<input type="hidden" name="access_key" value="{esc(f["access_key"])}">'
                  f'<input type="hidden" name="subject" value="Website contact: logicsystems.tech">'
                  f'<input type="hidden" name="from_name" value="logicsystems.tech">'
                  f'<input type="hidden" name="redirect" value="{esc(site["url"].rstrip("/"))}/thanks/">'
                  f'<input type="checkbox" name="botcheck" class="form__honeypot" tabindex="-1" aria-hidden="true">')
        captcha = ('<div class="h-captcha" data-captcha="true"></div>'
                   '<script src="https://web3forms.com/client/script.js" async defer></script>') if f.get("hcaptcha") else ""
        label = "Web3Forms"
    elif provider == "formspree" and f.get("endpoint"):
        action = f["endpoint"]
        hidden = ('<input type="text" name="_gotcha" tabindex="-1" autocomplete="off" class="form__honeypot" aria-hidden="true">'
                  '<input type="hidden" name="_subject" value="Website contact: logicsystems.tech">')
        captcha = ""
        label = "Formspree"
    else:
        return (f'<div class="contact-fallback reveal"><p>The contact form is not switched on yet. Email '
                f'<a href="mailto:{email}">{email}</a> and you will hear back within one business day.</p></div>')
    return f"""<form class="form reveal" action="{esc(action)}" method="POST">
  {hidden}
  <label class="form__field"><span>Name</span><input type="text" name="name" required autocomplete="name"></label>
  <label class="form__field"><span>Work email</span><input type="email" name="email" required autocomplete="email"></label>
  <label class="form__field"><span>Firm</span><input type="text" name="firm" autocomplete="organization"></label>
  <label class="form__field"><span>What are you drafting in?</span><input type="text" name="stack" placeholder="AutoCAD 2025 + Land F/X, Windows"></label>
  <label class="form__field form__field--wide"><span>What would you like to talk about?</span><textarea name="message" rows="5" required></textarea></label>
  {captcha}
  <button class="btn btn--primary" type="submit" data-magnet>Send</button>
  <p class="form__note">Delivered by {label} straight to Jayden's inbox. No account, no newsletter. Prefer email? <a href="mailto:{email}">{email}</a>.</p>
</form>"""


def pricing_floor_html(site: dict) -> str:
    p = site.get("pricing") or {}
    if p.get("from_per_tool"):
        return (f'<p class="price-floor reveal"><span class="price-floor__num">from {esc(p["from_per_tool"])}</span>'
                f'<span class="price-floor__label">per tool, per month, per studio. Final numbers on your order form.</span></p>')
    return ('<p class="price-floor reveal"><span class="price-floor__label">Per tool, per month. Numbers go on your order form, '
            'and we send one the same day you ask.</span></p>')


if __name__ == "__main__":
    pages = build()
    print(f"built {len(pages)} pages")
    for p in pages:
        print("  ", p)
    if PUBLISH_NOTES:
        print("\nBEFORE PUBLISHING:")
        for note in PUBLISH_NOTES:
            print("  " + note)
