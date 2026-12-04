#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把一期周报装进个人网站的 weekly/ 模块，并发布到 dandan008.top。

它会做四件事：
  1. 把这一期的 HTML 和它引用的 assets/ 拷进 weekly/<年>-w<期号>/
  2. 在页面里加一句「回周报目录」的浮标（不改原报告的排版）
  3. 更新 weekly/issues.json，重建 weekly/index.html
  4. git add / commit / push，并打印一段可以直接发微信的文案

用法：
    python weekly/publish.py --file "D:\\周报\\本周周报.html" --no 49 \
        --range "11.30 — 12.06" --title "AI 开始算账" \
        --dek "一句话摘要" --tags "AI,经济,人文" --cover assets/xiamen.jpg

    # 只装本地、不推 GitHub
    python weekly/publish.py --file ... --no 50 --no-push

    # 只看看会做什么
    python weekly/publish.py --file ... --no 50 --dry-run

微信：默认只打印文案（由 DSH 侧发送）；想让它自己推，就在
weekly/config.json 里填 {"wechat_webhook": "企业微信机器人地址"}。
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WK = ROOT / "weekly"
DATA = WK / "issues.json"
CONFIG = WK / "config.json"
SITE_URL = "https://dandan008.top"

BACK_BAR = """<a class="wk-back" href="../index.html">← 周报目录</a>
<style>
.wk-back{position:fixed;top:14px;right:14px;z-index:90;display:inline-flex;align-items:center;
padding:8px 13px;background:rgba(6,8,12,.78);border:1px solid rgba(88,166,255,.38);color:#eaf2ff;
font:600 12px/1 "Microsoft YaHei UI","Microsoft YaHei",sans-serif;letter-spacing:.06em;
text-decoration:none;backdrop-filter:blur(8px);box-shadow:0 8px 24px rgba(0,0,0,.4);
transition:color .2s,border-color .2s,box-shadow .2s}
.wk-back:hover{color:#58a6ff;border-color:#58a6ff;box-shadow:0 0 18px rgba(88,166,255,.28)}
@media print{.wk-back{display:none}}
</style>
"""

ASSET_RE = re.compile(r"assets/([A-Za-z0-9_\-.]+\.(?:jpe?g|png|webp|gif|svg|avif))", re.I)


def load_issues():
    if not DATA.exists():
        return []
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get("issues", [])
    return raw or []


def text_only(fragment):
    return re.sub(r"<[^>]+>", "", fragment).replace("\n", " ").strip()


def guess_dek(src):
    m = re.search(r'class="dek"[^>]*>(.*?)</p>', src, re.S | re.I)
    return re.sub(r"\s+", " ", text_only(m.group(1))) if m else ""


def decorate(src, dek):
    out = src
    if 'name="description"' not in out:
        desc = html.escape(re.sub(r"\s+", " ", dek)[:150], quote=True)
        out = re.sub(
            r'(<meta name="viewport"[^>]*>)',
            r'\1\n<meta name="description" content="{}" />'.format(desc),
            out,
            count=1,
            flags=re.I,
        )
    if "wk-back" not in out:
        out = re.sub(r"</body>", BACK_BAR + "</body>", out, count=1, flags=re.I)
    return out


def copy_assets(src_html, src_dir, dest_dir):
    dest_assets = dest_dir / "assets"
    copied, missing = [], []
    for name in sorted(set(ASSET_RE.findall(src_html))):
        s = src_dir / "assets" / name
        if not s.is_file():
            missing.append(name)
            continue
        dest_assets.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s, dest_assets / name)
        copied.append(name)
    return copied, missing


def git(*args, stdin_text=None, timeout=120):
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def push_wechat(text):
    if not CONFIG.exists():
        return "未配置 webhook，跳过（文案在下面，直接复制）"
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return "config.json 不是合法 JSON，跳过"
    url = (cfg.get("wechat_webhook") or "").strip()
    if not url:
        return "config.json 里没有 wechat_webhook，跳过"
    body = json.dumps(
        {"msgtype": "text", "text": {"content": text}}, ensure_ascii=False
    ).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return "已推送到微信 webhook（HTTP {}）".format(r.status)
    except (urllib.error.URLError, TimeoutError) as e:
        return "微信 webhook 推送失败：{}".format(e)


def main():
    ap = argparse.ArgumentParser(description="把一期周报装进网站并发布")
    ap.add_argument("--file", required=True, help="周报 HTML 路径")
    ap.add_argument("--no", type=int, required=True, dest="no", help="期号，例如 49")
    ap.add_argument("--title", default="", help="标题，默认取 <title>")
    ap.add_argument("--dek", default="", help="摘要，默认从报告的 .dek 里抽")
    ap.add_argument("--range", dest="rng", default="", help="日期范围，例如 11.30 — 12.06")
    ap.add_argument("--tags", default="", help="标签，逗号分隔，例如 AI,经济,人文")
    ap.add_argument("--cover", default="", help="封面图（相对源文件），默认取第一张图")
    ap.add_argument("--date", default=date.today().isoformat(), help="发布日期 YYYY-MM-DD")
    ap.add_argument("--no-push", action="store_true", help="不执行 git push")
    ap.add_argument("--dry-run", action="store_true", help="只打印，不写文件")
    args = ap.parse_args()

    src = Path(args.file).expanduser().resolve()
    if not src.is_file():
        sys.exit("找不到文件：{}".format(src))
    raw = src.read_text(encoding="utf-8")

    m = re.search(r"<title>(.*?)</title>", raw, re.S | re.I)
    title = args.title.strip() or (text_only(m.group(1)) if m else "第 {} 期".format(args.no))
    dek = args.dek.strip() or guess_dek(raw)
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    year = date.fromisoformat(args.date).year
    slug = "{}-w{:02d}".format(year, args.no)
    dest = WK / slug
    rel = "{}/index.html".format(slug)

    cover = args.cover.strip()
    if not cover:
        found = ASSET_RE.findall(raw)
        cover = "assets/" + found[0] if found else ""
    # 目录页要的是「从 weekly/ 出发」的路径，正文页里仍是 assets/xxx
    cover_rel = slug + "/" + cover if cover.startswith("assets/") else cover

    print("期号  第 {} 期（{}）".format(args.no, slug))
    print("标题  {}".format(title))
    print("摘要  {}".format(dek[:70] + ("…" if len(dek) > 70 else "")))
    print("封面  {}".format(cover_rel or "（无）"))

    if args.dry_run:
        print("\n[dry-run] 会写到 {}".format(dest))
        return

    # 1. 拷正文 + 图片
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text(decorate(raw, dek), encoding="utf-8", newline="\n")
    copied, missing = copy_assets(raw, src.parent, dest)
    print("图片  {} 张{}".format(len(copied), "，缺：" + ", ".join(missing) if missing else ""))

    # 2. 记进 issues.json
    issues = [i for i in load_issues() if i.get("id") != slug]
    issues.insert(
        0,
        {
            "id": slug,
            "no": args.no,
            "date": args.date,
            "range": args.rng,
            "title": title,
            "dek": dek,
            "tags": tags,
            "cover": cover_rel,
            "file": rel,
            "source": str(src),
        },
    )
    issues.sort(key=lambda i: int(i.get("no") or 0), reverse=True)
    DATA.write_text(
        json.dumps({"issues": issues}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("清单  weekly/issues.json（共 {} 期）".format(len(issues)))

    # 3. 重建目录页
    r = subprocess.run(
        [sys.executable, str(WK / "build_weekly.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    print((r.stdout or r.stderr).strip())
    if r.returncode != 0:
        sys.exit("目录页生成失败，先不发布")

    # 4. 微信文案
    public = "{}/weekly/{}".format(SITE_URL, rel)
    wechat = "【周报 · 第 {} 期】{}\n{}\n{}".format(args.no, title, dek, public)

    # 5. git
    add = git("add", "-A")
    if add.returncode != 0:
        sys.exit("git add 失败：\n" + add.stderr)
    staged = git("diff", "--cached", "--name-only")
    changed = [x for x in staged.stdout.splitlines() if x.strip()]
    if not changed:
        print("git   没有新改动，不提交")
    else:
        commit = git("commit", "-F", "-", stdin_text="周报 第 {} 期：{}".format(args.no, title))
        if commit.returncode != 0:
            sys.exit("git commit 失败：\n" + commit.stderr)
        print("git   已提交 {} 个文件".format(len(changed)))
        if args.no_push:
            print("git   跳过 push（--no-push）")
        else:
            p = git("push", timeout=150)
            if p.returncode != 0:
                print("git   push 失败，本地已提交，手动跑一次 git push：\n" + p.stderr.strip())
            else:
                print("git   已推送到 GitHub，等 30 秒～1 分钟生效")

    # 6. 微信
    open(WK / ".last-wechat.txt", "w", encoding="utf-8").write(wechat + "\n")
    print("微信  " + push_wechat(wechat))
    print("\n" + "-" * 46)
    print(wechat)
    print("-" * 46)


if __name__ == "__main__":
    main()
