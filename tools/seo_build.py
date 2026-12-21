#!/usr/bin/env python3
"""Static, crawlable HTML for search engines and AI answer engines (SEO + GEO).

The gallery renders with JavaScript; crawlers such as GPTBot, ClaudeBot and PerplexityBot do not run it.
This script writes, from data/entries.json:
- index.html: head metadata (canonical, Open Graph, Twitter, JSON-LD) and a static summary inside <main>
  (about, how to cite, the nine fields with sub-categories, the latest update) between marker comments;
  app.js removes the static block when it starts, so the interactive gallery is unchanged.
- field/<id>.html and field/<id>.zh.html: every work of a field (title, creators, year, type, idea, links),
  one page per field and language, with hreflang alternates and a CollectionPage/ItemList JSON-LD.
- sitemap.xml, robots.txt, llms.txt (index), llms-full.txt (= catalog.md).

Run after tools/build_data.py (which calls it):  python3 tools/seo_build.py
"""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://more-than-human.reality.design"
NAME = "More than Human Inspire"
PUBLISHER = {"@type": "Organization", "@id": "https://reality.design/#org", "name": "Reality Design Lab", "url": "https://reality.design"}
OG_IMAGE = f"{SITE}/assets/og-image.png"
TITLE = "More than Human Inspire — more-than-human design gallery"
DESC = ("{n:,} papers, prototypes, artworks and products in more-than-human design, bio design, biocomputing "
        "and animal–computer interaction. Bilingual, by Reality Design Lab.")
BOTS = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
        "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot", "Applebot-Extended", "CCBot", "DuckDuckBot"]

L = {
    "en": {
        "about_h": "About this gallery",
        "about": ("{name} is a bilingual (English / Chinese) gallery of {works:,} works by {creators:,} creators in nine fields — "
                  "{fields}: papers, research prototypes, artworks, products and speculative projects. Every work has its core idea, "
                  "how it works, and links to its paper, video and images. It is compiled by Reality Design Lab as idea material for "
                  "designers, researchers and students, and was last updated on {date}; {papers:,} works have a paper with a checked DOI, "
                  "and {orgs:,} organizations and resources are listed."),
        "cite_h": "How to cite",
        "cite": "Reality Design Lab. {name}. {site} (updated {date}).",
        "fields_h": "The nine fields",
        "works_n": "{n} works",
        "browse": "All works in this field",
        "latest_h": "Latest update: {title} ({date})",
        "more": "For AI assistants: {md} (full catalog in Markdown), {zhmd} (Chinese), {llms}, {json} (raw data).",
        "open": "Open in the gallery",
        "paper": "Paper", "page": "Project page", "video": "Video",
        "home": "Gallery", "other_lang": "中文",
        "field_title": "{field} — {n} works | {name}",
        "field_desc": "{n} works in {field}: {desc}",
        "subs_h": "Sub-categories",
        "intro_field": "{n} works in {field}, grouped by sub-category, from the {name} gallery by Reality Design Lab (updated {date}).",
        "creators": "Creators",
    },
    "zh": {
        "about_h": "关于本站",
        "about": ("{name} 是一个中英双语作品库，收录 {creators:,} 位创作者的 {works:,} 件作品，涵盖九个领域——{fields}：论文、研究原型、"
                  "艺术作品、产品和思辨设计项目。每件作品都写明核心想法和实现方式，并附上论文、视频和图片链接。由 Reality Design Lab 整理，"
                  "作为设计师、研究者和学生的灵感库，最近更新于 {date}；其中 {papers:,} 件附有经过核对的论文，另收录 {orgs:,} 个组织与资源。"),
        "cite_h": "引用方式",
        "cite": "Reality Design Lab. {name}. {site}（更新于 {date}）。",
        "fields_h": "九个领域",
        "works_n": "{n} 件作品",
        "browse": "该领域全部作品",
        "latest_h": "最新更新：{title}（{date}）",
        "more": "供 AI 使用：{md}（英文完整目录）、{zhmd}（中文完整目录）、{llms}、{json}（原始数据）。",
        "open": "在作品库中打开",
        "paper": "论文", "page": "项目主页", "video": "视频",
        "home": "作品库", "other_lang": "English",
        "field_title": "{field}：{n} 件作品 | {name}",
        "field_desc": "{field}领域的 {n} 件作品：{desc}",
        "subs_h": "子类",
        "intro_field": "{field}领域的 {n} 件作品，按子类分组，来自 Reality Design Lab 整理的 {name} 作品库（更新于 {date}）。",
        "creators": "创作者",
    },
}


def e(s) -> str:
    return escape(str(s or ""), quote=True)


def field_url(fid: str, lang: str) -> str:
    return f"{SITE}/field/{fid}{'.zh' if lang == 'zh' else ''}.html"


def ld(obj: dict) -> str:
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"


def kind_label(tax: dict, k: str, lang: str) -> str:
    row = next((r for r in tax["kinds"] if r[0] == k), None)
    return (row[2] if lang == "zh" else row[1]) if row else k


def stats(data: dict) -> dict:
    tax = data["taxonomy"]
    return {"works": len(data["works"]), "creators": len(data["creators"]), "date": data["generated"],
            "papers": sum(bool((w.get("paper") or {}).get("url")) for w in data["works"]), "orgs": len(data.get("orgs") or []),
            "name": NAME, "site": SITE}


def about(data: dict, lang: str) -> str:
    s = L[lang]
    fields = ("、" if lang == "zh" else ", ").join(f[lang] for f in data["taxonomy"]["fields"])
    return s["about"].format(fields=fields, **stats(data))


def work_html(w: dict, lang: str, names: dict, tax: dict) -> str:
    s, zh = L[lang], lang == "zh"
    who = ", ".join(names.get(c, c) for c in w["creator_ids"])
    p = w.get("paper") or {}
    meta = " · ".join(x for x in [who, str(w["year"]) if w.get("year") else "", kind_label(tax, w.get("kind", ""), lang), p.get("venue", "")] if x)
    links = []
    if p.get("url"):
        links.append(f'<a href="{e(p["url"])}" rel="noopener">{s["paper"]}</a>')
    if w.get("source_url"):
        links.append(f'<a href="{e(w["source_url"])}" rel="noopener">{s["page"]}</a>')
    if (w.get("video") or {}).get("url"):
        links.append(f'<a href="{e(w["video"]["url"])}" rel="noopener">{s["video"]}</a>')
    links.append(f'<a href="/#view={e(w["field"])}&amp;w={e(w["id"])}">{s["open"]}</a>')
    idea = w.get("idea_zh" if zh else "idea_en") or ""
    return (f'<article class="work" id="{e(w["id"])}"><h3>{e(w["title"])}</h3><p class="meta">{e(meta)}</p>'
            + (f"<p>{e(idea)}</p>" if idea else "") + f'<p class="links">{" · ".join(links)}</p></article>')


def item_ld(w: dict, url: str, names: dict, kinds: dict) -> dict:
    it = {"@type": "CreativeWork", "name": w["title"], "url": url}
    if w.get("year"):
        it["dateCreated"] = str(w["year"])
    if w.get("creator_ids"):
        it["creator"] = [{"@type": "Person" if kinds.get(c) == "person" else "Organization", "name": names.get(c, c)} for c in w["creator_ids"]]
    if (w.get("paper") or {}).get("doi"):
        it["sameAs"] = "https://doi.org/" + re.sub(r"^https?://(dx\.)?doi\.org/", "", w["paper"]["doi"])
    return it


PAGE = """<!doctype html>
<html lang="{html_lang}">
<head>
<!-- Google Analytics -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-F7EJRNCND6"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-F7EJRNCND6');</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{url_en}">
<link rel="alternate" hreflang="zh-Hans" href="{url_zh}">
<link rel="alternate" hreflang="x-default" href="{url_en}">
<link rel="alternate" type="text/markdown" href="{site}/{md}" title="Full catalog (Markdown)">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{name}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{locale}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Design with more than humans. More than Human Inspire, by Reality Design Lab.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{og}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/static.css">
{jsonld}
</head>
<body>
<header>
<p class="nav"><a href="/">{name}</a> · <a href="{other}" hreflang="{other_hl}">{other_lang}</a></p>
<h1>{h1}</h1>
<p>{intro}</p>
<p>{fdesc}</p>
<nav aria-label="{subs_h}"><ul class="toc">{toc}</ul></nav>
</header>
<main>
{body}
</main>
<footer><p>{cite_h}: {cite}</p><p>{more}</p></footer>
</body>
</html>
"""


def more_links(lang: str) -> str:
    a = lambda href, t: f'<a href="/{href}">{t}</a>'  # noqa: E731
    return L[lang]["more"].format(md=a("catalog.md", "catalog.md"), zhmd=a("catalog.zh.md", "catalog.zh.md"),
                                  llms=a("llms.txt", "llms.txt"), json=a("data/entries.json", "entries.json"))


def field_page(data: dict, f: dict, lang: str, names: dict) -> str:
    kinds = {c["id"]: c.get("kind") for c in data["creators"]}
    s, tax = L[lang], data["taxonomy"]
    fw = [w for w in data["works"] if w["field"] == f["id"]]
    fname, fdesc = f[lang], f["desc_zh" if lang == "zh" else "desc_en"]
    url = field_url(f["id"], lang)
    toc, body, items = [], [], []
    subs = list(f["subs"]) + [{"id": None, "en": "Other", "zh": "其他", "desc_en": "", "desc_zh": ""}]
    for sub in subs:
        sw = [w for w in fw if w.get("sub") == sub["id"]] if sub["id"] else [w for w in fw if w.get("sub") not in {x["id"] for x in f["subs"]}]
        if not sw:
            continue
        sid = sub["id"] or "other"
        toc.append(f'<li><a href="#{e(sid)}">{e(sub[lang])}</a> ({len(sw)})</li>')
        body.append(f'<section id="{e(sid)}"><h2>{e(sub[lang])}</h2><p>{e(sub.get("desc_zh" if lang == "zh" else "desc_en", ""))}</p>'
                    + "".join(work_html(w, lang, names, tax) for w in sw) + "</section>")
        items += [item_ld(w, f"{url}#{w['id']}", names, kinds) for w in sw]
    st = stats(data)
    graph = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "@id": url, "url": url, "name": f"{fname} — {NAME}", "description": fdesc,
         "inLanguage": "zh-Hans" if lang == "zh" else "en", "isPartOf": {"@id": f"{SITE}/#website"}, "dateModified": st["date"],
         "publisher": PUBLISHER, "about": fname,
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(items),
                        "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": it} for i, it in enumerate(items)]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": NAME, "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": fname, "item": url}]},
    ]}
    other = "en" if lang == "zh" else "zh"
    title = s["field_title"].format(field=fname, n=len(fw), name=NAME)
    return PAGE.format(
        html_lang="zh-Hans" if lang == "zh" else "en", title=e(title), desc=e(trim(s["field_desc"].format(field=fname, n=len(fw), desc=fdesc), 300)),
        url=url, url_en=field_url(f["id"], "en"), url_zh=field_url(f["id"], "zh"), site=SITE, md="catalog.zh.md" if lang == "zh" else "catalog.md",
        name=NAME, locale="zh_CN" if lang == "zh" else "en_US", og=OG_IMAGE, jsonld=ld(graph),
        other=f"/field/{f['id']}{'.zh' if other == 'zh' else ''}.html", other_hl="zh-Hans" if other == "zh" else "en", other_lang=s["other_lang"],
        h1=e(fname), intro=e(s["intro_field"].format(field=fname, n=len(fw), **{k: v for k, v in st.items() if k != "works"})),
        fdesc=e(fdesc), subs_h=s["subs_h"], toc="".join(toc), body="\n".join(body),
        cite_h=s["cite_h"], cite=e(s["cite"].format(**st)), more=more_links(lang))


def trim(s: str, n: int) -> str:
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


def index_static(data: dict, names: dict) -> str:
    tax, st = data["taxonomy"], stats(data)
    out = ['<section class="static" id="about" aria-label="About">']
    for lang in ("en", "zh"):
        s = L[lang]
        attr = ' lang="zh-Hans"' if lang == "zh" else ""
        out.append(f'<div{attr}><h2>{s["about_h"]}</h2><p>{e(about(data, lang))}</p>'
                   f'<p><strong>{s["cite_h"]}:</strong> {e(s["cite"].format(**st))}</p><p>{more_links(lang)}</p></div>')
    out.append(f'<h2 id="fields">{L["en"]["fields_h"]} · {L["zh"]["fields_h"]}</h2>')
    for g in tax.get("field_groups", []):
        out.append(f'<h3>{e(g["en"])} · <span lang="zh-Hans">{e(g["zh"])}</span></h3>')
        for fid in g["fields"]:
            f = next(x for x in tax["fields"] if x["id"] == fid)
            n = sum(w["field"] == fid for w in data["works"])
            subs = ", ".join(f'{e(sb["en"])} ({sum(w["field"] == fid and w.get("sub") == sb["id"] for w in data["works"])})' for sb in f["subs"])
            out.append(f'<div class="field" id="field-{e(fid)}"><h4><a href="/field/{e(fid)}.html">{e(f["en"])}</a> · '
                       f'<a href="/field/{e(fid)}.zh.html" lang="zh-Hans" hreflang="zh-Hans">{e(f["zh"])}</a> — {n} works</h4>'
                       f'<p>{e(f["desc_en"])}</p><p lang="zh-Hans">{e(f["desc_zh"])}</p><p>{subs}</p></div>')
    ups = data.get("updates") or []
    if ups:
        u = ups[0]
        added = [w for w in data["works"] if w.get("added") == u["date"]]
        out.append(f'<h2 id="latest">{e(L["en"]["latest_h"].format(title=u.get("en") or u["date"], date=u["date"]))}</h2>'
                   f'<p>{e(u.get("note_en", ""))}</p><ul>')
        for w in added:
            who = ", ".join(names.get(c, c) for c in w["creator_ids"])
            out.append(f'<li><a href="/field/{e(w["field"])}.html#{e(w["id"])}">{e(w["title"])}</a> — {e(who)}'
                       + (f' ({w["year"]})' if w.get("year") else "") + "</li>")
        out.append("</ul>")
    out.append("</section>")
    return "\n".join(out)


def index_head(data: dict) -> str:
    st = stats(data)
    graph = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": NAME, "alternateName": "More than Human Inspire 与万物一起设计",
         "description": about(data, "en"), "inLanguage": ["en", "zh-Hans"], "publisher": PUBLISHER},
        PUBLISHER,
        {"@type": ["CollectionPage", "Dataset"], "@id": f"{SITE}/#catalog", "url": f"{SITE}/", "name": NAME,
         "description": about(data, "en"), "inLanguage": ["en", "zh-Hans"], "isPartOf": {"@id": f"{SITE}/#website"},
         "creator": PUBLISHER, "publisher": PUBLISHER, "dateModified": st["date"], "image": OG_IMAGE,
         "keywords": ["more-than-human design", "multispecies design", "animal–computer interaction", "human–nature interaction", "bio design",
                      "biocomputing", "organoid computing", "eco art", "speculative design", "AI and nonhuman"],
         "citation": L["en"]["cite"].format(**st),
         "distribution": [
             {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{SITE}/data/entries.json"},
             {"@type": "DataDownload", "encodingFormat": "text/markdown", "contentUrl": f"{SITE}/catalog.md", "inLanguage": "en"},
             {"@type": "DataDownload", "encodingFormat": "text/markdown", "contentUrl": f"{SITE}/catalog.zh.md", "inLanguage": "zh-Hans"}],
         "hasPart": [{"@type": "CollectionPage", "name": f["en"], "url": field_url(f["id"], "en")} for f in data["taxonomy"]["fields"]]},
    ]}
    return "\n".join([
        f"<title>{e(TITLE)}</title>",
        f'<meta name="description" content="{e(DESC.format(n=st["works"]))}">',
        f'<link rel="canonical" href="{SITE}/">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{NAME}">',
        f'<meta property="og:title" content="{NAME}">',
        '<meta property="og:description" content="Design with more than humans: fungi that compute, bacteria that dye, plants that sense, neurons that learn. A bilingual gallery by Reality Design Lab.">',
        f'<meta property="og:url" content="{SITE}/">',
        '<meta property="og:locale" content="en_US">',
        '<meta property="og:locale:alternate" content="zh_CN">',
        f'<meta property="og:image" content="{OG_IMAGE}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:alt" content="Design with more than humans. More than Human Inspire, by Reality Design Lab.">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{NAME}">',
        '<meta name="twitter:description" content="Design with more than humans: fungi that compute, bacteria that dye, plants that sense, neurons that learn. A bilingual gallery by Reality Design Lab.">',
        f'<meta name="twitter:image" content="{OG_IMAGE}">',
        '<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">',
        '<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">',
        '<link rel="alternate" type="text/markdown" href="catalog.md" title="Full catalog for AI (Markdown)">',
        '<link rel="alternate" type="text/markdown" href="catalog.zh.md" hreflang="zh-Hans" title="完整目录（Markdown，中文）">',
        ld(graph),
    ])


def replace_between(text: str, tag: str, new: str) -> str:
    pat = re.compile(rf"(<!-- {tag}:start -->\n).*?(<!-- {tag}:end -->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"index.html: markers <!-- {tag}:start/end --> not found")
    return pat.sub(lambda m: m.group(1) + new + "\n" + m.group(2), text)


def llms(data: dict) -> str:
    from markdown_export import llms_txt  # noqa: PLC0415
    base = llms_txt(data).rstrip("\n").split("\n## Website")[0].rstrip()
    st = stats(data)
    lines = [base, "", "## Fields (static HTML, one page per field and language)", ""]
    for f in data["taxonomy"]["fields"]:
        n = sum(w["field"] == f["id"] for w in data["works"])
        lines.append(f"- [{f['en']}]({field_url(f['id'], 'en')}): {n} works — {f['desc_en']} ([中文]({field_url(f['id'], 'zh')}))")
    lines += ["", "## Website", "",
              f"- [{SITE}/]({SITE}/): interactive gallery (JavaScript): images and videos, paper links, filters by field, organism and type, starring and SKILL.md export",
              f"- Deep link to a work: {SITE}/field/<field>.html#<work-id> (static) or {SITE}/#w=<work-id> (gallery)",
              "", "## How to cite", "", L["en"]["cite"].format(**st), "",
              "## Optional", "", f"- [Full catalog as one text file]({SITE}/llms-full.txt): same content as catalog.md", ""]
    return "\n".join(lines)


def main() -> None:
    data = json.loads((ROOT / "data" / "entries.json").read_text())
    names = {c["id"]: c["name"] for c in data["creators"]}
    index = ROOT / "index.html"
    html = index.read_text()
    html = replace_between(html, "seo", index_head(data))
    html = replace_between(html, "static", index_static(data, names))
    index.write_text(html)

    out = ROOT / "field"
    out.mkdir(exist_ok=True)
    urls = [(f"{SITE}/", None)]
    for f in data["taxonomy"]["fields"]:
        for lang in ("en", "zh"):
            (out / f"{f['id']}{'.zh' if lang == 'zh' else ''}.html").write_text(field_page(data, f, lang, names))
        urls.append((field_url(f["id"], "en"), f["id"]))
        urls.append((field_url(f["id"], "zh"), f["id"]))
    ids = {f["id"] for f in data["taxonomy"]["fields"]}
    for p in out.glob("*.html"):  # drop pages of fields that no longer exist
        if p.name.split(".")[0] not in ids:
            p.unlink()

    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for u, fid in urls:
        alt = "".join(f'<xhtml:link rel="alternate" hreflang="{hl}" href="{field_url(fid, lg)}"/>'
                      for hl, lg in (("en", "en"), ("zh-Hans", "zh"), ("x-default", "en"))) if fid else ""
        sm.append(f"<url><loc>{u}</loc><lastmod>{data['generated']}</lastmod>{alt}</url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n")

    robots = ["# Search engines and AI crawlers are welcome: the gallery is meant to be read, quoted and cited.", ""]
    for b in BOTS:
        robots += [f"User-agent: {b}", "Allow: /", ""]
    robots += ["User-agent: *", "Allow: /", "", f"Sitemap: {SITE}/sitemap.xml", ""]
    (ROOT / "robots.txt").write_text("\n".join(robots))

    (ROOT / "llms.txt").write_text(llms(data))
    (ROOT / "llms-full.txt").write_text((ROOT / "catalog.md").read_text())
    print(f"seo: index.html, {len(urls) - 1} field pages, sitemap.xml, robots.txt, llms.txt, llms-full.txt")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
