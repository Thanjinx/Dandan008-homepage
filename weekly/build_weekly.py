#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""周报模块 · 目录页生成器

读 weekly/issues.json，生成 weekly/index.html（周报列表页）。
每期的正文是 publish.py 拷进来的独立静态页，这里不生成。

用法：
    python weekly/build_weekly.py
"""
from datetime import date
from pathlib import Path
import html
import json

ROOT = Path(__file__).resolve().parent.parent
WK = ROOT / "weekly"
DATA = WK / "issues.json"
OUT = WK / "index.html"


def esc(v):
    return html.escape(str(v), quote=True)


def load():
    if not DATA.exists():
        return []
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get("issues", [])
    return raw or []


def day(s):
    try:
        d = date.fromisoformat(str(s))
    except ValueError:
        return str(s)
    return "{:02d}.{:02d}".format(d.month, d.day)


def no3(n):
    try:
        return "{:03d}".format(int(n))
    except (TypeError, ValueError):
        return "---"


def render(issues):
    site = json.loads((ROOT / "content.json").read_text(encoding="utf-8")).get("site", {})
    brand = esc(site.get("brand", "Dandan008"))
    dot = esc(site.get("brand_dot", "."))
    footer = esc(site.get("footer", ""))
    icon = site.get("icon") or ""
    icon_html = '<link rel="icon" href="../{}" />'.format(esc(icon)) if icon else ""

    issues = sorted(issues, key=lambda i: int(i.get("no") or 0), reverse=True)

    if issues:
        head = issues[0]
        cover = head.get("cover") or ""
        tags = "".join(
            '<span class="wk-tag">{}</span>'.format(esc(t)) for t in (head.get("tags") or [])
        )
        shot = ""
        if cover:
            shot = (
                '<a class="wk-shot" href="{href}" aria-label="{title}">'
                '<img src="{src}" alt="{title}" loading="lazy" /></a>'
            ).format(href=esc(head.get("file", "")), src=esc(cover), title=esc(head.get("title", "")))
        feature = """    <article class="wk-feature">
      {shot}
      <div class="wk-feature-body">
        <p class="wk-kicker">第 {no} 期 · {rng}</p>
        <h2>{title}</h2>
        <p class="wk-deck">{dek}</p>
        <p class="wk-tags">{tags}</p>
        <a class="btn primary" href="{href}">读这一期</a>
      </div>
    </article>""".format(
            shot=shot,
            no=esc(head.get("no", "")),
            rng=esc(head.get("range", "")),
            title=esc(head.get("title", "")),
            dek=esc(head.get("dek", "")),
            tags=tags,
            href=esc(head.get("file", "")),
        )
        total = len(issues)
        newest = esc(head.get("date", ""))
    else:
        feature = """    <div class="wk-empty">
      还没有开张。跑一次 <code>python weekly/publish.py --file 某期周报.html --no 1</code> 就有了。
    </div>"""
        total = 0
        newest = "—"

    rows = []
    for it in issues[1:]:
        rows.append(
            """        <li><a href="{href}">
          <span class="wk-num">No.{num}</span>
          <span class="wk-rowtitle">{title}</span>
          <span class="wk-rowdate">{date}</span>
          <span class="wk-arrow" aria-hidden="true">→</span>
        </a></li>""".format(
                href=esc(it.get("file", "")),
                num=no3(it.get("no")),
                title=esc(it.get("title", "")),
                date=esc(it.get("date", "")),
            )
        )
    archive = ""
    if rows:
        archive = """    <section class="wk-archive">
      <h2>往期</h2>
      <ul class="wk-list">
{rows}
      </ul>
    </section>""".format(rows="\n".join(rows))

    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>周报 · {brand}</title>
<meta name="description" content="每周一期：AI、经济、人文各挑重要的几条，附一句为什么重要。" />
{icon}
<link rel="stylesheet" href="../style.css" />
<link rel="stylesheet" href="weekly.css" />
<script defer src="https://cloud.umami.is/script.js" data-website-id="2a705168-afc9-4793-9fb2-a134ac0ae9bf"></script>
</head>
<body class="wk-page">
<!-- 本文件由 weekly/build_weekly.py 从 weekly/issues.json 生成；加一期请用 publish.py -->
<header class="nav">
  <div class="nav-inner">
    <a class="brand" href="../index.html">{brand}<span class="dot">{dot}</span></a>
    <nav>
      <a href="../index.html">首页</a>
      <a href="index.html" aria-current="page" class="on">周报</a>
    </nav>
  </div>
</header>

<main class="wk">
  <section class="wk-hero">
    <p class="eyebrow">WEEKLY · 每周一期</p>
    <h1>把一周，<br /><span class="grad">说清楚</span></h1>
    <p class="lede">AI、经济、人文各挑几条，每条附一句「为什么重要」。五分钟读完，不绕弯子。</p>
    <p class="wk-stat"><span>已出 <b>{total}</b> 期</span><span>最近更新 <b>{newest}</b></span></p>
  </section>

{feature}

{archive}
</main>

<footer><p>{footer}</p></footer>
</body>
</html>
""".format(
        brand=brand,
        dot=dot,
        icon=icon_html,
        total=total,
        newest=newest,
        feature=feature,
        archive=archive,
        footer=footer,
    )


def build():
    issues = load()
    WK.mkdir(exist_ok=True)
    OUT.write_text(render(issues), encoding="utf-8", newline="\n")
    print("已生成 weekly/index.html（{} 期）".format(len(issues)))
    return OUT


if __name__ == "__main__":
    build()
