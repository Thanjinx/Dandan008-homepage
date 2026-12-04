# weekly/ · 周报模块

网站上的「周报」栏目：一个目录页 + 每期一个独立页面。
和首页那套 `content.json → build.py` 是分开的，互不干扰。

- 线上：https://dandan008.top/weekly/
- 本地：`D:\dshtools\个人网站\weekly\`

## 文件

| 文件 | 干什么 | 能不能手改 |
|---|---|---|
| `issues.json` | 期数清单（唯一数据源：期号/标题/摘要/标签/封面/日期） | 可以，但用 publish.py 更省事 |
| `build_weekly.py` | 读 issues.json → 生成 `index.html` | 可以（改版式才动） |
| `publish.py` | 装一期：拷文件、加浮标、更新清单、重建、提交、推送 | 可以 |
| `weekly.css` | 目录页样式，变量全部复用 `../style.css` | 可以 |
| `index.html` | **构建产物**，别手改 | ❌ 会被覆盖 |
| `<年>-w<期号>/` | 每期正文 + `assets/` 图片 | 正文是拷贝来的，改了下次会被覆盖 |
| `config.json` | 可选：微信 webhook | 可以（不进 git） |

## 每周发一期

1. 先把这一期写成一份独立 HTML（就像 `D:\周报\本周周报.html`），图片放在同目录的 `assets/` 里。
2. 在网站根目录跑：

```bash
python weekly/publish.py --file "D:\周报\本周周报.html" --no 50 \
  --range "12.07 — 12.13" --title "标题" --dek "一句话摘要" --tags "AI,经济,人文"
```

3. 等 30 秒～1 分钟，打开 https://dandan008.top/weekly/ 按 Ctrl+F5。

常用参数：

- `--cover assets/xxx.jpg` 目录页封面图，不填就取正文第一张图
- `--date 2026-12-11` 发布日期，默认今天
- `--no-push` 只装本地、不推 GitHub
- `--dry-run` 只打印会做什么

同一个期号再跑一次会**覆盖**那一期（正文和图片都换新），清单里不会重复。

## 微信推送

默认只打印一段文案（在 `weekly/.last-wechat.txt` 里也留一份），由 DSH 侧发送。
想让它自己推，就在 `weekly/config.json` 里填企业微信机器人地址：

```json
{ "wechat_webhook": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=..." }
```

## 注意

- 别手改 `index.html`，`publish.py` 每次都会重建。
- 正文页会在 `</body>` 前注入一个「← 周报目录」的浮标，原报告的排版不动。
- 图片是**复制**进每期的 `assets/`，不是引用原路径，所以原文件删了也不影响线上。
- 超过 160KB 的 jpg/png 会自动转成 WebP（宽 ≤1600）并改写正文引用，手机上加载快很多；没装 Pillow 就跳过，照原样复制。
- GitHub Pages 会跳过 `_` / `.` 开头的文件，图片名别带下划线开头。
