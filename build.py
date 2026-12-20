#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 content.json 渲染成 index.html。

只改文字就改 content.json（或用 编辑.bat 打开编辑页），不要手改 index.html——
手改的内容下次渲染会被覆盖。

用法：
    python build.py          # 生成 index.html
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content.json"
OUTPUT = ROOT / "index.html"


def esc(text):
    """HTML 转义，避免手滑写出标签把页面搞坏。"""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


DEFAULT_ICON = ("data:image/svg+xml,"
                "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
                "%3Crect width='64' height='64' rx='12' fill='%230b0e14'/%3E"
                "%3Crect x='14' y='14' width='10' height='36' fill='%235b9dff'/%3E"
                "%3Crect x='30' y='26' width='20' height='10' fill='%237ef0c8'/%3E"
                "%3C/svg%3E")


def icon_href(site, prefix=""):
    """站点图标：填了就用填的，没填就用内置的 SVG。"""
    icon = str(site.get("icon") or "").strip()
    if not icon:
        return DEFAULT_ICON
    if icon.startswith("data:") or icon.startswith("http"):
        return icon
    return prefix + ("" if icon.startswith("/") else "") + icon


def latest_issue():
    """读 weekly/issues.json，取期号最大的一期；没有就返回 None。"""
    path = ROOT / "weekly" / "issues.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    issues = data.get("issues", data) if isinstance(data, dict) else data
    if not issues:
        return None
    try:
        return max(issues, key=lambda i: int(i.get("no") or 0))
    except (TypeError, ValueError):
        return None


def weekly_entry():
    """首页顶部那条「最新一期周报」，期号与标题自动跟着 issues.json 走。"""
    it = latest_issue()
    if not it:
        return ""
    href = "weekly/" + str(it.get("file") or "")
    href = href.rsplit("index.html", 1)[0] or "weekly/"
    return (
        '  <a class="wk-strip" data-piece href="{}">\n'
        '    <span class="wk-strip-k">WEEKLY / 每周一期</span>\n'
        '    <span class="wk-strip-t"><b>第 {} 期</b> · {}</span>\n'
        '    <span class="wk-strip-go">读这一期 <span class="ar">→</span></span>\n'
        '  </a>'
    ).format(esc(href), esc(it.get("no")), esc(it.get("title", "")))


def render(data):
    site = data.get("site", {})
    hero = data.get("hero", {})
    about = data.get("about", {})
    work = data.get("work", {})
    links = data.get("links", {})

    nav_html = "\n".join(
        (
            '      <a class="nav-cta" href="{}">{}<span class="nav-cta-dot" aria-hidden="true"></span></a>'
            if i.get("cta")
            else '      <a href="{}">{}</a>'
        ).format(esc(i.get("href", "#")), esc(i.get("label", "")))
        for i in data.get("nav", [])
    )

    buttons_html = "\n".join(
        '      <a class="btn {}" href="{}">{}</a>'.format(
            esc(b.get("style", "ghost")), esc(b.get("href", "#")), esc(b.get("label", ""))
        )
        for b in hero.get("buttons", [])
    )

    paragraphs_html = "\n".join(
        "    <p data-piece>{}</p>".format(esc(p)) for p in about.get("paragraphs", [])
    )

    facts_html = "\n".join(
        "      <li data-piece><b>{}</b> {}</li>".format(esc(f.get("key", "")), esc(f.get("value", "")))
        for f in about.get("facts", [])
    )

    card_parts = []
    for c in work.get("cards", []):
        inner = (
            '        <div class="tag">{}</div>\n'
            '        <h3>{}</h3>\n'
            '        <p>{}</p>'
        ).format(esc(c.get("tag", "")), esc(c.get("title", "")), esc(c.get("desc", "")))
        if c.get("page"):
            card_parts.append(
                '      <a class="card" data-piece href="p/{}.html">\n{}\n'
                '        <span class="more">看详情 →</span>\n      </a>'.format(esc(c["page"]), inner)
            )
        else:
            card_parts.append(
                '      <article class="card" data-piece>\n{}\n      </article>'.format(inner)
            )
    cards_html = "\n".join(card_parts)

    link_rows = []
    for item in links.get("items", []):
        if item.get("copy"):
            link_rows.append(
                '      <li data-piece><button type="button" class="link-copy" data-copy="{}">{} '
                '<span class="hint">复制</span></button></li>'.format(
                    esc(item["copy"]), esc(item.get("label", ""))
                )
            )
            continue
        target = ' target="_blank" rel="noreferrer"' if item.get("external") else ""
        link_rows.append(
            '      <li data-piece><a href="{}"{}>{} <span>→</span></a></li>'.format(
                esc(item.get("href", "#")), target, esc(item.get("label", ""))
            )
        )
    links_html = "\n".join(link_rows)

    weekly_html = weekly_entry()

    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title}</title>
<link rel="icon" href="{icon}" />
<link rel="stylesheet" href="style.css" />
<script defer src="https://cloud.umami.is/script.js" data-website-id="2a705168-afc9-4793-9fb2-a134ac0ae9bf"></script>
</head>
<body>
<!-- 本文件由 build.py 从 content.json 生成；改文字请用 编辑.bat -->
<!-- 动态鼠标画布：所有光标、拖拽选框都画在这里 -->
<canvas id="fx" aria-hidden="true"></canvas>

<header class="nav">
  <div class="nav-inner">
    <div class="brand">{brand}<span class="dot">{dot}</span></div>
    <nav>
{nav}
    </nav>
  </div>
</header>

<main>
  <section class="hero" id="top">
    <p class="eyebrow" data-piece>{eyebrow}</p>
    <h1 data-piece>{t1}<br /><span class="grad">{t2}</span></h1>
    <p class="lede" data-piece>
      {lede}
    </p>
    <div class="actions" data-piece>
{buttons}
    </div>
  </section>

  <div class="wk-doodle" aria-hidden="true">
    <svg viewBox="0 0 330 300" fill="none">
      <path class="sketch" d="M96 236C58 186 66 116 134 76c28-18 50-30 66-48"/>
      <path class="ink" d="M96 236C58 186 66 116 134 76c28-18 50-30 66-48"/>
      <path class="ink" d="M200 28 166 34"/>
      <path class="ink" d="M200 28 188 68"/>
      <path class="ink thin" d="M176 258c14-4 26-8 38-13"/>
      <path class="ink thin" d="M186 280c14-3 26-4 40-2"/>
    </svg>
    <span class="wk-doodle-tag">周报在这</span>
  </div>

{weekly}

  <section id="about">
    <h2 data-piece>{about_title}</h2>
{paragraphs}
    <ul class="facts">
{facts}
    </ul>
  </section>

  <section id="work">
    <h2 data-piece>{work_title}</h2>
    <div class="cards">
{cards}
    </div>
  </section>

  <section id="links">
    <h2 data-piece>{links_title}</h2>
    <ul class="links">
{links}
    </ul>
  </section>
</main>

<footer>
  <p>{footer}</p>
</footer>

<!-- 右下角：时钟 + 自动漫游开关 -->
<div class="hud" id="hud">
  <span class="hud-time" id="hudTime">--:--:--</span>
  <button type="button" class="hud-btn" id="hudBtn" aria-pressed="true"
          title="关掉后光标会飞到三个角上待着；再点一次继续">
    <span class="led"></span><span class="hud-label">光标动画</span>
  </button>
</div>

<script>
// 点一下就复制（Email 之类不想跳走的链接）
document.addEventListener('click', function (e) {{
  const btn = e.target.closest('.link-copy');
  if (!btn) return;
  const text = btn.dataset.copy || '';
  const hint = btn.querySelector('.hint');
  const done = () => {{
    const old = hint.textContent;
    btn.classList.add('copied');
    hint.textContent = '已复制';
    setTimeout(() => {{ btn.classList.remove('copied'); hint.textContent = old; }}, 1600);
  }};
  if (navigator.clipboard && navigator.clipboard.writeText) {{
    navigator.clipboard.writeText(text).then(done, () => legacyCopy(text, done));
  }} else {{
    legacyCopy(text, done);
  }}
}});

function legacyCopy(text, done) {{
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.style.cssText = 'position:fixed;left:-9999px;top:0';
  document.body.appendChild(ta);
  ta.select();
  try {{ document.execCommand('copy'); done(); }} catch (err) {{ alert('复制失败，手动选一下：' + text); }}
  ta.remove();
}}
</script>
<!-- 侧边抽屉：Pleiades 监视塔（照原作设定图重画的细线版） -->
<div class="tower" id="tower" aria-hidden="true">
<svg viewBox="0 0 76 476" preserveAspectRatio="none">
    <defs>
      <radialGradient id="gateGlow" cx="50%" cy="100%" r="90%">
        <stop offset="0%" stop-color="#f2cb7c" stop-opacity=".70"/>
        <stop offset="55%" stop-color="#f2cb7c" stop-opacity=".18"/>
        <stop offset="100%" stop-color="#f2cb7c" stop-opacity="0"/>
      </radialGradient>
      <clipPath id="shaftClip"><rect x="0" y="120" width="76" height="330"/></clipPath>
    </defs>
    <path class="tw-wing" d="M10 446 C 3 320, 10 168, 31 60"/>
    <path class="tw-wing" d="M66 446 C 73 320, 66 168, 45 60"/>
    <g class="tw-minis"><g class="tw-mini" style="animation-delay:-1.5s"><path class="tw-mini-dome" d="M33.8 116 L33.8 110 A4.2 4.2 0 0 1 42.2 110 L42.2 116"/><path d="M33.8 116 L36.236 196 L39.764 196 L42.2 116 Z"/><path class="tw-mini-hair" d="M34.64 142 L41.36 142"/><path class="tw-mini-hair" d="M35.396 172 L40.604 172"/><path class="tw-mini-hair" d="M35.9 200 L40.1 200"/></g></g>
    <path class="tw-body" d="M32 132 L32 300 L14 430 L8 436 L8 448 L68 448 L68 436 L62 430 L44 300 L44 132 Z"/>
    <g class="tw-minis"><g class="tw-mini" style="animation-delay:.0s"><path class="tw-mini-dome" d="M22.0 132 L22.0 126 A4.0 4.0 0 0 1 30.0 126 L30.0 132"/><path d="M22.0 132 L24.0 244 L28.0 244 L30.0 132 Z"/><path class="tw-mini-hair" d="M22.88 158 L29.12 158"/><path class="tw-mini-hair" d="M23.52 188 L28.48 188"/></g><g class="tw-mini" style="animation-delay:-3.2s"><path class="tw-mini-dome" d="M46.0 132 L46.0 126 A4.0 4.0 0 0 1 54.0 126 L54.0 132"/><path d="M46.0 132 L48.0 244 L52.0 244 L54.0 132 Z"/><path class="tw-mini-hair" d="M46.88 158 L53.12 158"/><path class="tw-mini-hair" d="M47.52 188 L52.48 188"/></g></g>
    <path class="tw-dome" d="M33 132 L33 118 A5 5 0 0 1 43 118 L43 132"/>
    <path class="tw-dome" d="M26 132 L26 123 A3.5 3.5 0 0 1 33 123 L33 132"/>
    <path class="tw-dome" d="M43 132 L43 123 A3.5 3.5 0 0 1 50 123 L50 132"/>
    <path class="tw-dome" d="M21 132 L21 126.5 A2.5 2.5 0 0 1 26 126.5 L26 132"/>
    <path class="tw-dome" d="M50 132 L50 126.5 A2.5 2.5 0 0 1 55 126.5 L55 132"/>
    <path class="tw-spire-line" d="M38 4 L36 96 L40 96 Z"/>
    <circle class="tw-tip" cx="38" cy="3" r="2"/>
    <path class="tw-hair" d="M26.3 341 L49.7 341"/>
    <path class="tw-hair" d="M22.2 371 L53.8 371"/>
    <path class="tw-hair" d="M18.0 401 L58.0 401"/>
    <path class="tw-body" d="M25 300 L51 300"/>
    <path class="tw-hair" d="M27 294 L27 300"/>
    <path class="tw-hair" d="M31 294 L31 300"/>
    <path class="tw-hair" d="M35 294 L35 300"/>
    <path class="tw-hair" d="M39 294 L39 300"/>
    <path class="tw-hair" d="M43 294 L43 300"/>
    <path class="tw-hair" d="M47 294 L47 300"/>
    <path class="tw-body" d="M26 432 L38 424 L50 432"/>
    <path class="tw-hair" d="M29 432 L29 449"/>
    <path class="tw-hair" d="M33 432 L33 449"/>
    <path class="tw-hair" d="M43 432 L43 449"/>
    <path class="tw-hair" d="M47 432 L47 449"/>
    <path class="tw-hair" d="M8 449 L68 449"/>
    <path class="tw-hair" d="M8 452.5 L68 452.5"/>
    <path class="tw-hair" d="M8 456 L68 456"/>
    <path class="tw-dash" d="M10 464 L34 464 M42 464 L66 464"/>
    <path class="tw-dash" d="M14 470 L30 470 M46 470 L62 470"/>
    <g class="gate" clip-path="url(#shaftClip)">
      <path class="lite" d="M31 449 L31 434 A7 7 0 0 1 45 434 L45 449 Z"/>
      <path class="leaf" d="M31 449 L31 434 A7 7 0 0 1 45 434 L45 449 Z"/>
    </g>
  </svg>
</div>
<div class="tower-slit" aria-hidden="true"></div>

<script src="fx.js"></script>
</body>
</html>
""".format(
        title=esc(site.get("title", "个人主页")),
        icon=esc(icon_href(site)),
        brand=esc(site.get("brand", "")),
        dot=esc(site.get("brand_dot", ".")),
        nav=nav_html,
        eyebrow=esc(hero.get("eyebrow", "")),
        t1=esc(hero.get("title_1", "")),
        t2=esc(hero.get("title_2", "")),
        lede=esc(hero.get("lede", "")),
        buttons=buttons_html,
        weekly=weekly_html,
        about_title=esc(about.get("title", "")),
        paragraphs=paragraphs_html,
        facts=facts_html,
        work_title=esc(work.get("title", "")),
        cards=cards_html,
        links_title=esc(links.get("title", "")),
        links=links_html,
        footer=esc(site.get("footer", "")),
    )


def shelf_html(notes):
    """随手记页面的书架：书脊 + 图片板 + 下方阅读区。"""
    items = (notes or {}).get("items") or []
    if not items:
        return ""
    cells, panels = [], []
    for i, it in enumerate(items):
        kind = str(it.get("kind") or "text").strip()
        title = esc(it.get("title", ""))
        date = esc(it.get("date", ""))
        summary = esc(it.get("summary", ""))
        img = esc(it.get("image", "")).strip()
        h = 150 + (i * 17) % 58
        if kind == "image" and img:
            cells.append(
                '      <li class="shelf-item is-plate"><button class="plate" data-i="%d" aria-label="%s">'
                '<img src="../%s" alt="%s" loading="lazy" /></button>'
                '<span class="plate-base"><span class="cap-cap"></span>'
                '<span class="cap-die"><span class="plate-cap">%s</span></span>'
                '<span class="cap-foot"></span></span></li>' % (i, title, img, title, title)
            )
        else:
            cells.append(
                '      <li class="shelf-item"><button class="spine" data-i="%d" style="--h:%dpx">'
                '<span class="spine-t">%s</span><span class="spine-d">%s</span></button></li>' % (i, h, title, date)
            )
        body_txt = str(it.get("body", ""))
        paras = ""
        parts = [t for t in body_txt.split(chr(10)) if t.strip()]
        if parts:
            paras = chr(10).join("        <p>" + esc(t) + "</p>" for t in parts)
        pic = ""
        if img:
            pic = '        <figure><img src="../%s" alt="%s" loading="lazy" /></figure>' % (img, title) + chr(10)
        tag = "图片" if kind == "image" else "随笔"
        panels.append(
            '      <article class="note" data-i="%d" hidden>' % i + chr(10)
            + '        <p class="note-meta">%s · %s</p>' % (date, tag) + chr(10)
            + '        <h2>%s</h2>' % title + chr(10)
            + '        <p class="note-sum">%s</p>' % summary + chr(10)
            + pic + paras + chr(10)
            + "      </article>"
        )
    cells_s = chr(10).join(cells)
    panels_s = chr(10).join(panels)
    ntitle = esc((notes or {}).get("title", ""))
    nlede = esc((notes or {}).get("lede", ""))
    js = """<script>
  (function () {
    var buttons = [].slice.call(document.querySelectorAll(".shelf [data-i]"));
    var notes = [].slice.call(document.querySelectorAll(".reader .note"));
    function open(i, scroll) {
      buttons.forEach(function (b) { b.classList.toggle("is-active", b.dataset.i === i); });
      notes.forEach(function (n) { n.hidden = n.dataset.i !== i; });
      if (scroll) {
        var r = document.getElementById("reader");
        if (r) r.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    }
    buttons.forEach(function (b) { b.addEventListener("click", function () { open(b.dataset.i, true); }); });
    if (buttons.length) open(buttons[0].dataset.i, false);
  })();
</script>"""
    head = (
        '  <section class="shelf-wrap">' + chr(10)
        + '    <h2 class="shelf-title">' + ntitle + "</h2>" + chr(10)
        + '    <p class="shelf-lede">' + nlede + "</p>" + chr(10)
        + '    <div class="shelf">' + chr(10)
        + '      <ul class="shelf-row">' + chr(10)
        + cells_s + chr(10)
        + "      </ul>" + chr(10)
        + '      <div class="shelf-board"></div>' + chr(10)
        + "    </div>" + chr(10)
        + '    <div class="reader" id="reader">' + chr(10)
        + panels_s + chr(10)
        + "    </div>" + chr(10)
        + "  </section>" + chr(10)
    )
    return head + js


def render_page(site, page, notes=None):
    """单个详情页：复用 style.css，不带光标动画，读起来干净。"""
    paras = "\n".join(
        "  <p>{}</p>".format(esc(t)) for t in str(page.get("body", "")).split("\n") if t.strip()
    )
    page_links = "\n".join(
        '  <p><a class="btn primary" href="{}" target="_blank" rel="noopener noreferrer">{}</a></p>'.format(
            esc(item["href"]), esc(item["label"])
        )
        for item in (page.get("links") or [])
        if item.get("href", "").startswith("https://") and item.get("label")
    )
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title} · {brand}</title>
<link rel="icon" href="{icon}" />
<link rel="stylesheet" href="../style.css" />
<script defer src="https://cloud.umami.is/script.js" data-website-id="2a705168-afc9-4793-9fb2-a134ac0ae9bf"></script>
</head>
<body>
<header class="nav">
  <div class="nav-inner">
    <a class="brand" href="../index.html">{brand}<span class="dot">{dot}</span></a>
    <nav><a href="../index.html">返回首页</a></nav>
  </div>
</header>
<main class="article">
  <p class="eyebrow">{tag}</p>
  <h1>{title}</h1>
  <p class="lede">{lede}</p>
{paras}{page_links}
  <p class="back"><a class="btn ghost" href="../index.html">返回首页</a></p>
{shelf}
</main>
<footer><p>{footer}</p></footer>
</body>
</html>
""".format(
        title=esc(page.get("title", "")),
        icon=esc(icon_href(site, "../")),
        brand=esc(site.get("brand", "")),
        dot=esc(site.get("brand_dot", ".")),
        tag=esc(page.get("tag", "")),
        lede=esc(page.get("lede", "")),
        paras=paras,
        page_links=page_links,
        shelf=shelf_html(notes) if page.get("id") == "notes" else "",
        footer=esc(site.get("footer", "")),
    )


def build():
    data = json.loads(CONTENT.read_text(encoding="utf-8"))
    OUTPUT.write_text(render(data), encoding="utf-8", newline="\n")

    out_dir = ROOT / "p"
    out_dir.mkdir(exist_ok=True)
    site = data.get("site", {})
    written = []
    for page in (data.get("pages") or {}).get("items", []):
        pid = str(page.get("id", "")).strip()
        if not pid:
            continue
        target = out_dir / (pid + ".html")
        target.write_text(render_page(site, page, data.get("notes")), encoding="utf-8", newline="\n")
        written.append(target)
    return OUTPUT, written


if __name__ == "__main__":
    path, pages = build()
    pieces = path.read_text(encoding="utf-8").count("data-piece")
    print("已生成 {} （{} 个可动块，{} 个详情页）".format(path.name, pieces, len(pages)))
