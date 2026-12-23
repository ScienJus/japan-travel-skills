#!/usr/bin/env python3
"""Build localized GitHub Pages documents and public demos outside the checkout."""

import argparse
from html import escape
import json
import os
from pathlib import Path
from posixpath import relpath
import re
import shutil
from string import Template
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import quote, unquote, urlsplit, urlunsplit
from xml.etree import ElementTree

from markdown_it import MarkdownIt

from check_privacy import check_root


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
REPOSITORY = "https://github.com/ScienJus/japan-travel-skills"
INSTALL_AGENTS = {
    "openclaw": "OpenClaw", "hermes-agent": "Hermes Agent", "cursor": "Cursor",
    "gemini-cli": "Gemini CLI", "github-copilot": "GitHub Copilot",
    "opencode": "OpenCode", "trae-cn": "TRAE CN",
}
DEFAULT_URL = "https://www.scienjus.com/japan-travel-skills/"
VISUALS = ROOT / "skills/japan-travel-visuals"
DEMO = "assets/kyoto-nara-demo.html"
DEMO_DAILY = "assets/kyoto-nara-daily.html"
DEMO_BRIEF = "assets/kyoto-nara-presentation.md"
DEMO_SLIDES = "kyoto-nara-slides.html"
DEMO_PPTX = "kyoto-nara/kyoto-nara.pptx"
LOCALES = {"en": "", "zh-CN": "zh/", "ja": "ja/"}
LANGUAGE_NAMES = {"en": "English", "zh-CN": "简体中文", "ja": "日本語"}
OG_LOCALES = {"en": "en_US", "zh-CN": "zh_CN", "ja": "ja_JP"}
VISUAL_GUIDE = "japan-itinerary-map-and-powerpoint.html"
WORKED_CASE = "hokuriku-six-days.html"
COOKBOOK = {
    "jr-pass-calculator.html": ("docs/jr-pass-calculator.md", "pass"),
    "mount-fuji-visibility.html": ("docs/mount-fuji-visibility.md", "fuji"),
    "japan-restaurant-availability.html": ("docs/japan-restaurant-availability.md", "seats"),
    "check-japan-itinerary.html": ("docs/check-japan-itinerary.md", "article0"),
}
ARTICLES = {
    "getting-started.html": ("docs/getting-started.md", "intro"),
    "skills.html": ("docs/skills.md", "catalog"),
    VISUAL_GUIDE: ("docs/japan-itinerary-map-and-powerpoint.md", "visuals"),
    "best-practices.html": ("docs/best-practices.md", "practices"),
    "japan-fuji.html": ("docs/japan-fuji.md", "view"),
    "tabelog.html": ("docs/tabelog.md", "dining"),
    WORKED_CASE: ("skills/japan-travel-planner/examples/hokuriku-six-days.md", "hokuriku"),
    **COOKBOOK,
}
NAVIGATION = {
    "home_label": "index.html", "intro": "getting-started.html", "catalog": "skills.html",
    "visuals": VISUAL_GUIDE, "practices": "best-practices.html",
}
# Each question has a localized example request and links to its supporting material.
INDIVIDUAL = {
    "fuji": [("japan-fuji.html", "home_fuji_visibility"), ("mount-fuji-visibility.html", "fuji_case")],
    "food": [("tabelog.html", "home_restaurants"), ("japan-restaurant-availability.html", "food_case")],
    "train": [("skills.html#skill-japan-transit", "train_link")],
    "weather": [("skills.html#skill-japan-weather", "weather_link")],
    "season": [("skills.html#skill-japan-seasons", "season_link")],
}
ITINERARY = {
    "plan": [("skills.html#skill-japan-travel-planner", "plan_link"), (WORKED_CASE, "case_link")],
    "hours": [("check-japan-itinerary.html", "check_link"), (WORKED_CASE, "case_link")],
    "connections": [("skills.html#skill-japan-transit", "train_link"), (WORKED_CASE, "case_link")],
}
OUTPUTS = {
    "map": [(DEMO, "home_open_the_interactive_map")],
    "slides": [(DEMO_SLIDES, "preview_slides"), (DEMO_PPTX, "download_slides")],
    "daily": [(DEMO_DAILY, "home_daily_open")],
}
RELATED = {
    "intro": ("catalog", "visuals", "practices"),
    "catalog": ("intro", "visuals", "practices"),
    "practices": ("intro", "catalog", "hokuriku"),
    "view": ("fuji", "article0"),
    "dining": ("seats", "practices"),
    "fuji": ("view", "article0"),
    "seats": ("dining", "article0"),
    "pass": ("hokuriku", "article0"),
    "article0": ("hokuriku", "visuals"),
    "visuals": ("article0", "hokuriku"),
    "hokuriku": ("pass", "seats", "visuals"),
}
TRANSLATABLE_PLAN_FIELDS = {
    "title", "notice", "name", "summary", "notes", "mode", "time", "scope", "precision",
    "open_questions",
}


def catalog(lang, filename):
    data = json.loads((SITE / "locales" / lang / filename).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or any(not isinstance(value, str) or not value.strip()
                                         for value in data.values()):
        raise ValueError("Invalid translation catalog: {} / {}".format(lang, filename))
    return data


def route(lang, page):
    return LOCALES[lang] + ("" if page == "index.html" else page)


def language_links(lang, page, label, *, compact=False):
    current_directory = (LOCALES[lang] + page).rpartition("/")[0] or "."
    links = []
    names = {"en": "EN", "zh-CN": "中文", "ja": "日本語"} if compact else LANGUAGE_NAMES
    for locale, prefix in LOCALES.items():
        relative = relpath(prefix + page, current_directory)
        current = ' aria-current="page"' if locale == lang else ""
        links.append('<a href="{}" hreflang="{}" lang="{}"{}>{}</a>'.format(
            relative, locale, locale, current, names[locale]))
    return '<nav class="language-nav" aria-label="{}">{}</nav>'.format(escape(label), " ".join(links))



def canonical_base(value):
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or parsed.query or parsed.fragment or "\\" in value
            or any(c.isspace() or ord(c) < 32 for c in value)
            or any(part in (".", "..") for part in unquote(parsed.path).split("/"))):
        raise ValueError("Site URL must be a public HTTPS base without credentials, queries or fragments")
    return value.rstrip("/") + "/"


def template(name):
    return Template((SITE / "templates" / name).read_text(encoding="utf-8"))


def article_link(href, source):
    target = urlsplit(href)
    if target.scheme == "https" and target.hostname and target.username is None:
        return href
    if target.scheme or target.netloc or not target.path:
        if not target.scheme and not target.netloc and target.fragment:
            return href
        raise ValueError("Unsupported article link in {}".format(source.name))
    path = (source.parent / unquote(target.path)).resolve()
    if ROOT not in path.parents or not path.is_file():
        raise ValueError("Unresolved article link in {}".format(source.name))
    relative = path.relative_to(ROOT).as_posix()
    # Packaged guides link to the bundled manual. The site has its own localized setup page.
    if relative == "docs/installation.md" and not target.fragment:
        return NAVIGATION["intro"]
    for page, (filename, _) in ARTICLES.items():
        if relative == filename:
            return urlunsplit(("", "", page, target.query, target.fragment))
    return REPOSITORY + "/blob/main/" + quote(relative, safe="/") + urlunsplit(
        ("", "", "", target.query, target.fragment)
    )


def render_article(source, translated, key, labels, skill_entries):
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    if key == "intro":
        # Keep the Markdown command usable on GitHub and without JavaScript.
        render_fence = md.renderer.rules["fence"]

        def install_command(tokens, index, options, env):
            command = tokens[index].content.strip()
            if command != "npx skills add ScienJus/japan-travel-skills":
                return render_fence(tokens, index, options, env)
            agents = "".join(f'<option value="{slug}">{name}</option>'
                             for slug, name in INSTALL_AGENTS.items())
            return (
                f'<label class="agent-choice" hidden>{labels["choose_agent"]} '
                f'<select><option value="">{labels["choose_later"]}</option>{agents}</select></label>'
                f'<blockquote class="request terminal" data-copy="{labels["copy_short"]}" '
                f'data-copied="{labels["copied"]}"><p aria-live="polite"><code>{command}</code></p></blockquote>'
            )

        md.renderer.rules["fence"] = install_command
    tokens = md.parse(translated.read_text(encoding="utf-8"))
    if len(tokens) < 3 or tokens[0].type != "heading_open" or tokens[0].tag != "h1":
        raise ValueError("Article needs an opening H1: {}".format(source.name))
    title = tokens[1].content
    sections = []
    columns = []
    current_skill = None
    # Keep the cell intact beside its mobile label, including inline links and emphasis.
    def open_cell(tokens, index, options, env):
        return md.renderer.renderToken(tokens, index, options, env) + "<span>"

    md.renderer.rules["td_open"] = open_cell
    md.renderer.rules["td_close"] = lambda *_: "</span></td>\n"
    for index, token in enumerate(tokens[3:], start=3):
        if token.type == "heading_open" and token.tag == "h2":
            anchor = "section-{}".format(len(sections) + 1)
            token.attrSet("id", anchor)
            sections.append((anchor, tokens[index + 1].content))
        if token.type == "blockquote_open":
            install = key == "intro" and len(sections) == 1
            token.attrSet("class", "install-prompt" if install else "request")
            token.attrSet("data-copy", labels["copy_install" if install else "copy_short"])
            token.attrSet("data-copied", labels["copied"])
        if current_skill and token.type == "inline":
            skill_entries[current_skill].extend(child.content for child in token.children if child.type == "text")
        if key == "catalog" and token.type == "list_item_close":
            current_skill = None
        if key == "catalog" and token.type == "list_item_open":
            children = tokens[index + 2].children or []
            if len(children) < 3 or children[0].type != "link_open" or children[1].type != "text":
                raise ValueError("Each skill entry must start with a linked skill name")
            current_skill = children[1].content
            token.attrSet("id", "skill-" + current_skill)
            if len(children) > 3 and children[3].type == "text":
                children[3].content = children[3].content.removeprefix(" — ")
            skill_entries[current_skill] = []
        if token.type == "table_open":
            columns = []
        elif token.type == "th_open":
            columns.append(tokens[index + 1].content)
        elif token.type == "tr_open":
            column = 0
        elif token.type == "td_open":
            token.attrSet("data-label", columns[column])
            column += 1
        for child in token.children or ():
            if child.type == "link_open":
                child.attrSet("href", article_link(child.attrGet("href"), source))
    body = tokens[3:]
    lead = ""
    if key in NAVIGATION:
        if not body or body[0].type != "paragraph_open":
            raise ValueError(f"{translated.name} needs an introductory paragraph")
        lead = md.renderer.render(body[:3], md.options, {})
        body = body[3:]
    return title, lead, md.renderer.render(body, md.options, {}), sections


def structured_data(lang, page, title, description, base):
    data = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "url": base + route(lang, page),
        "inLanguage": lang,
        "name": title,
        "description": description,
    }
    if page in ARTICLES:
        data.update({"@type": "Article", "headline": title,
                     "author": {"@type": "Person", "name": "ScienJus", "url": "https://github.com/ScienJus"}})
    else:
        data["mainEntity"] = {"@type": "SoftwareSourceCode", "name": "Japan Travel Skills",
                              "codeRepository": REPOSITORY, "programmingLanguage": "Python"}
    # JSON-LD is raw text in HTML. A literal closing script tag must never reach the parser.
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def navigation_section(page):
    if page == "index.html":
        return "home_label"
    key = ARTICLES[page][1]
    if key in NAVIGATION:
        return key
    return "practices" if page in COOKBOOK or page == WORKED_CASE else "catalog"


def analytics_ids(base):
    if base != DEFAULT_URL:
        return None
    tag = os.environ.get("GOOGLE_TAG_ID", "")
    measurement = os.environ.get("GA4_MEASUREMENT_ID", "")
    if not tag and not measurement:
        return None
    if not re.fullmatch(r"GTM-[A-Z0-9]{6,12}", tag):
        raise ValueError("Missing or invalid GOOGLE_TAG_ID")
    if not re.fullmatch(r"G-[A-Z0-9]{10,12}", measurement):
        raise ValueError("Missing or invalid GA4_MEASUREMENT_ID")
    return tag, measurement


def render_page(lang, page, title, description, base, content, labels, assets, image_alt, search_links):
    home = page == "index.html"
    section = navigation_section(page)
    current = ' aria-current="{}"'.format("page" if page == NAVIGATION[section] else "location")
    navigation = "".join('<a href="{}"{}>{}</a>'.format(
        "#top" if home and href == page else href,
        current if key == section else "", escape(labels[key]))
        for key, href in NAVIGATION.items())
    script = '\n  <script src="{}/trip.js" defer></script>'.format(assets) if home else ""
    analytics = analytics_ids(base)
    consent = ""
    policy = ""
    analytics_images = ""
    if analytics:
        tag, measurement = analytics
        script += (f'\n  <script defer data-tag="{tag}" data-id="{measurement}" '
                   f'src="{assets}/analytics.js"></script>')
        policy = (" https://www.googletagmanager.com; connect-src https://*.google-analytics.com"
                  " https://*.analytics.google.com https://www.googletagmanager.com")
        analytics_images = " https://www.googletagmanager.com"
        consent = template("analytics.html").substitute(labels)
    alternates = [
        '<link rel="alternate" hreflang="{}" href="{}">'.format(locale, escape(base + route(locale, page)))
        for locale in LOCALES
    ]
    alternates.append('<link rel="alternate" hreflang="x-default" href="{}">'.format(
        escape(base + route("en", page))))
    return template("page.html").substitute(
        title=escape(title if home else title + " | Japan Travel Skills"),
        policy=policy, analytics_images=analytics_images, consent=consent,
        description=escape(description), canonical=escape(base + route(lang, page)),
        page_type="website" if home else "article",
        og_locale=OG_LOCALES[lang], image_url=escape(base + "assets/nara-park.jpg"), image_alt=image_alt,
        structured_data=structured_data(lang, page, title, description, base),
        repository=REPOSITORY, navigation=navigation, content=content, script=script, lang=lang,
        brand_href="#top" if home else "index.html", brand_tag="h1" if home else "div",
        assets=assets, alternates="\n  ".join(alternates),
        language_nav=language_links(lang, page, labels["language_label"], compact=True),
        search_links=search_links,
        **{key: escape(value) for key, value in labels.items()},
    )


def plan_key(item, index):
    if isinstance(item, dict):
        if "id" in item:
            return item["id"]
        if "url" in item:
            return quote(item["url"], safe="")
        if "place_id" in item:
            return "{}:{}".format(index, item["place_id"])
    return str(index)


def localized_plan(plan, lang):
    translations = catalog(lang, "demo.json")
    used = set()

    def translate(value, path="", prose=False):
        if isinstance(value, dict):
            return {key: translate(item, path + "/" + key, key in TRANSLATABLE_PLAN_FIELDS)
                    for key, item in value.items()}
        if isinstance(value, list):
            return [translate(item, path + "/" + plan_key(item, index), prose)
                    for index, item in enumerate(value)]
        if isinstance(value, str) and prose:
            if path in translations:
                used.add(path)
                return translations[path]
            if lang != "zh-CN":
                raise ValueError("Missing {} demo translation at {}".format(lang, path))
        return value

    result = translate(plan)
    if used != translations.keys():
        raise ValueError("Unused {} demo translations: {}".format(lang, sorted(translations.keys() - used)))
    result["language"] = lang
    return result


def make_demo(output, example, lang, labels):
    for kind, page, peer in (("html", DEMO, DEMO_DAILY), ("daily", DEMO_DAILY, DEMO),
                              ("brief", DEMO_BRIEF, None)):
        target = output / page
        command = [sys.executable, str(VISUALS / "scripts/render_plan.py"),
                   "--input", str(example), "--output", str(target), "--format", kind]
        if peer:
            command.extend(["--peer", Path(peer).name])
        subprocess.run(command, check=True)
        if kind == "brief":
            continue
        html = target.read_text(encoding="utf-8")
        # The surrounding guides are the search landing pages for this example.
        html = html.replace("</head>", '<meta name="robots" content="noindex,follow">\n</head>', 1)
        navigation = language_links(lang, page, labels["language_label"])
        html = html.replace('<p id="revision"', navigation + '<p id="revision"', 1)
        html = html.replace("</style>", """
.language-nav { display: flex; flex-wrap: wrap; gap: .45rem 1rem; margin: 0 0 1rem; }
.language-nav a { color: #eef5e8; font-size: .84rem; }
.language-nav [aria-current="page"] { font-weight: 800; }
</style>""", 1)
        target.write_text(html, encoding="utf-8")
    if lang != "en":
        brief = output / DEMO_BRIEF
        _, marker, records = brief.read_text(encoding="utf-8").partition("\n## Plan records\n\n")
        if not marker:
            raise ValueError("Missing plan records in presentation brief")
        intro = (SITE / "locales" / lang / "presentation.md").read_text(encoding="utf-8")
        brief.write_text(intro.rstrip() + "\n\n## " + labels["plan_records"] + "\n\n" + records,
                         encoding="utf-8")


def slide_preview(lang, home, assets, slides):
    figures = []
    for number, slide in enumerate(slides, 1):
        credits = []
        for photo in slide["photos"]:
            license_name = escape(photo["license"])
            if photo.get("license_url"):
                license_name = '<a href="{}">{}</a>'.format(escape(photo["license_url"]), license_name)
            credits.append('<a href="{}">{}</a> · {}'.format(
                escape(photo["source_url"]), escape(photo["creator"]), license_name))
        url = f"{assets}/kyoto-nara/slide-{number}.webp"
        figures.append(
            f'<figure id="slide-{number}"><a href="{url}"><img lang="zh-CN" src="{url}" '
            f'width="1440" height="810" loading="lazy" alt="{escape(slide["alt"])}"></a>'
            f'<figcaption>{number} / {len(slides)}　{"　·　".join(credits)}</figcaption></figure>')
    return template("slides.html").substitute(
        lang=lang, assets=assets, download=f"{assets}/{DEMO_PPTX}", guide=VISUAL_GUIDE,
        figures="\n".join(figures), **home)


def with_setup_help(body, intro, labels):
    """Reuse the localized getting-started message beside the first example."""
    start = intro.index('<blockquote class="install-prompt"')
    end = intro.index("</blockquote>", start) + len("</blockquote>")
    before, first, after = body.partition("</blockquote>")
    if not first:
        raise ValueError("A guide with setup help needs an example request")
    return (
        f'{before}{first}\n<details class="setup-help"><summary>{labels["setup_help"]}</summary>'
        f'{intro[start:end]}<a href="{NAVIGATION["intro"]}">{labels["intro"]} →</a></details>{after}'
    )


def build_locale(output, base, lang, plan, example_path, slides):
    destination = output / LOCALES[lang]
    destination.mkdir(parents=True, exist_ok=True)
    assets = "../assets" if LOCALES[lang] else "assets"
    raw_labels = catalog(lang, "site.json")
    labels = {key: escape(value) for key, value in raw_labels.items()}
    home = {key: escape(value) for key, value in catalog(lang, "home.json").items()}
    image_alt = home["home_deer_walking_through_nara_park_among_a"]
    (destination / DEMO_SLIDES).write_text(slide_preview(lang, home, assets, slides), encoding="utf-8")
    articles = {}
    skill_entries = {}
    for page, (filename, key) in ARTICLES.items():
        source = ROOT / filename
        translated = source if lang == "en" else SITE / "locales" / lang / source.name
        articles[page] = render_article(source, translated, key, labels, skill_entries)

    by_key = {key: page for page, (_, key) in ARTICLES.items()}

    def guide_links(pages):
        return "".join('<li><a href="{}">{}</a></li>'.format(page, escape(articles[page][0]))
                       for page in pages)

    def resource_links(links):
        items = []
        for url, label in links:
            if url == DEMO_PPTX:
                items.append(f'<a href="{assets}/{url}" download>{home[label]}</a>')
            else:
                items.append(f'<a href="{url}">{home[label]}</a>')
        return '<div class="links">' + "".join(items) + '</div>'

    def questions(group):
        rows = []
        for key, links in group.items():
            rows.append((
                '<details id="ask-{0}"><summary>'
                '<svg aria-hidden="true" viewBox="0 0 32 32"><use href="#ink-{0}"/></svg>'
                '<span>{1}</span></summary>'
                '<blockquote data-copy="{2}" data-copied="{3}"><p>{4}</p></blockquote>'
                '{5}</details>'
            ).format(key, home[key + "_question"], labels["copy"], labels["copied"],
                     home[key + "_prompt"], resource_links(links)))
        return "\n      ".join(rows)

    search_links = '<li data-terms="{}"><a href="index.html#example">{}</a></li>'.format(
        home["demo_search"] + " " + home["home_apr_10_12_2027_stay_near_kyoto_station"],
        home["home_three_days_in_kansai"])
    for key in (*INDIVIDUAL, *ITINERARY, *OUTPUTS):
        terms = home[key + "_prompt"] + " " + home.get(key + "_search", "")
        search_links += '<li data-terms="{}"><a href="index.html#ask-{}">{}</a></li>'.format(
            terms, key, home[key + "_question"])
    for page, (title, _, _, sections) in articles.items():
        key = ARTICLES[page][1]
        terms = [Path(page).stem, raw_labels[key + "_description"], raw_labels[key + "_kicker"],
                 raw_labels.get(key + "_search", ""), *(name for _, name in sections)]
        if key == "intro":
            terms.extend(INSTALL_AGENTS.values())
        search_links += '<li data-terms="{}"><a href="{}">{}</a></li>'.format(
            escape(" ".join(terms)), page, escape(title))

    for name, description in skill_entries.items():
        search_links += '<li data-terms="{}"><a href="skills.html#skill-{}">{}</a></li>'.format(
            escape(" ".join(description)), quote(name, safe=""), escape(name))

    demo_links = resource_links(OUTPUTS["map"] + OUTPUTS["daily"] + OUTPUTS["slides"])
    localized = localized_plan(plan, lang)
    (destination / "index.html").write_text(render_page(
        lang, "index.html", raw_labels["home_title"], raw_labels["home_description"], base,
        template("home.html").substitute(demo_links=demo_links,
                                         motifs=template("motifs.html").substitute(),
                                         landscape=template("landscape.html").substitute(),
                                         route_map=template("route-map.html").substitute(),
                                         individual_questions=questions(INDIVIDUAL),
                                         itinerary_questions=questions(ITINERARY),
                                         output_questions=questions(OUTPUTS), visual_guide=VISUAL_GUIDE,
                                         showcase=template("showcase.html").substitute(assets=assets),
                                         worked_case=WORKED_CASE,
                                         **home),
        raw_labels, assets, image_alt, search_links,
    ), encoding="utf-8")

    for page, (title, lead, body, sections) in articles.items():
        key = ARTICLES[page][1]
        if key in {"dining", "seats", "view", "fuji", "article0", "visuals"}:
            body = with_setup_help(body, articles[NAVIGATION["intro"]][2], labels)
        if "<table>" in body:
            body = body.replace("<table>", '<div class="table-scroll" tabindex="0" role="region" '
                                'aria-label="{}"><table>'.format(labels["table_label"]))
            body = body.replace("</table>", "</table></div>")
        examples = ""
        if page == VISUAL_GUIDE:
            examples = '<div id="demo"><p>{}</p>{}</div>'.format(home["home_three_days_in_kansai"], demo_links)
        links = "".join('<a href="#{}">{}</a>'.format(anchor, escape(label))
                        for anchor, label in sections)
        if key == "hokuriku":
            body = '<p class="trip-summary">{}</p>'.format(labels["hokuriku_summary"]) + body
        if lead:
            heading = '<h1>{}</h1>{}'.format(escape(title), lead)
        else:
            parent = navigation_section(page)
            heading = (
                '<p><a href="index.html">{}</a> / <a href="{}">{}</a> / {}</p><h1>{}</h1>'
            ).format(labels["home_label"], NAVIGATION[parent], labels[parent],
                     labels[key + "_kicker"], escape(title))
        content = (
            '<div class="shell article-layout{}">'
            '<header class="article-head">{}{}</header>'
            '<details class="article-index"><summary>{}</summary>'
            '<nav aria-label="{}">{}</nav></details>'
            '<article class="prose {}">{}</article></div>'
        ).format(" primary-guide" if key in NAVIGATION else "", heading, examples, labels["contents"],
                 labels["sections"], links, key, body)
        content += (
            '<nav class="shell related" aria-labelledby="related-title">'
            '<h2 id="related-title">{}</h2><ul class="guide-links">{}</ul></nav>'
        ).format(labels["guides_label"], guide_links(by_key[item] for item in RELATED[key]))
        (destination / page).write_text(render_page(
            lang, page, title, raw_labels[key + "_description"],
            base, content, raw_labels, assets, image_alt, search_links,
        ), encoding="utf-8")

    example_path.write_text(json.dumps(localized, ensure_ascii=False), encoding="utf-8")
    make_demo(destination, example_path, lang, raw_labels)


def write_indexnow_key(output):
    key = os.environ.get("INDEXNOW_KEY")
    if key:
        if not re.fullmatch(r"[a-f0-9]{32}", key):
            raise ValueError("Expected 32 lowercase hexadecimal characters in INDEXNOW_KEY")
        (output / f"{key}.txt").write_text(key, encoding="utf-8")


def build(output, site_url):
    base = canonical_base(site_url)
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("Build output must stay outside the source checkout")
    output.mkdir(parents=True, exist_ok=False)
    (output / "assets").mkdir()
    assets = (
        "field-guide.css", "navigation.js", "trip.js", "nara-park.jpg",
        "manrope.woff2", "manrope-OFL.txt", "flight.svg",
    )
    for asset in assets:
        shutil.copyfile(SITE / "assets" / asset, output / "assets" / asset)
    if analytics_ids(base):
        shutil.copyfile(SITE / "assets/analytics.js", output / "assets/analytics.js")
    slides = json.loads((SITE / "slides.json").read_text(encoding="utf-8"))
    (output / "assets/kyoto-nara").mkdir()
    for asset in [DEMO_PPTX, *(f"kyoto-nara/slide-{i}.webp" for i in range(1, len(slides) + 1))]:
        shutil.copyfile(SITE / "assets" / asset, output / "assets" / asset)
    plan = json.loads((VISUALS / "examples/kyoto-nara-demo.json").read_text(encoding="utf-8"))
    if plan.get("demo") is not True:
        raise ValueError("The public plan must be marked as a demo")
    with TemporaryDirectory() as directory:
        example_path = Path(directory) / "sample.json"
        for lang in LOCALES:
            build_locale(output, base, lang, plan, example_path, slides)

    if base == DEFAULT_URL:
        # Never grant the upstream Search Console owner access to a fork's site.
        verification = SITE / "googlebb71d1460d486b72.html"
        shutil.copyfile(verification, output / verification.name)
        write_indexnow_key(output)
    sitemap = ElementTree.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for lang in LOCALES:
        for page in ("index.html", *ARTICLES):
            ElementTree.SubElement(ElementTree.SubElement(sitemap, "url"), "loc").text = base + route(lang, page)
    ElementTree.ElementTree(sitemap).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (output / ".nojekyll").touch()
    findings = check_root(output)
    if findings:
        print(json.dumps(findings), file=sys.stderr)
        raise ValueError("Generated site failed the privacy check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New directory outside the checkout")
    parser.add_argument("--site-url", default=DEFAULT_URL, help="Canonical HTTPS base URL")
    args = parser.parse_args()
    try:
        build(args.output, args.site_url)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, "Build failed: {}\n".format(error))
    print("Built the product site and sample trip in English, Simplified Chinese and Japanese.")


if __name__ == "__main__":
    main()
