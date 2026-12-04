# Dandan008 个人主页 · 开发说明

> 给下一位接手的人（或 AI）看的。先读这份，再动代码。
> 最后更新：2026-12-04

## 0. 一句话

一个零框架的静态个人主页：**内容全在 `content.json` 里，`build.py` 生成 HTML，`editor.py` 提供可视化编辑 + 一键发布到 GitHub Pages**。
页面上的"三个光标自己拉框把内容框出来"是纯 Canvas 手写动画，没有用任何库。

- 线上：https://dandan008.top/ （GitHub Pages + 自定义域名）
- 仓库：https://github.com/Thanjinx/Dandan008-homepage
- 本地目录：`D:\dshtools\个人网站\`

## 1. 文件职责

| 文件 | 干什么 | 能不能手改 |
|---|---|---|
| `content.json` | 全部文案与结构（唯一数据源） | 可以，但建议用编辑页 |
| `build.py` | 读 json → 写 `index.html` 和 `p/<id>.html` | 可以（改模板/结构才动） |
| `editor.py` | 本地编辑服务（127.0.0.1:8772 起，被占用自动 +1~+9） | 可以 |
| `fx.js` | 光标动画、滚动揭示、塔收放、卡片转场 | 可以 |
| `style.css` | 全部样式（电子风） | 可以 |
| `index.html` | **构建产物**，别手改 | ❌ 会被覆盖 |
| `p/*.html` | 详情页，**构建产物** | ❌ 会被覆盖 |
| `media/` | 上传的图片 | 可以 |
| `CNAME` | 自定义域名 `dandan008.top` | ❌ 删了域名就掉 |
| `.nojekyll` | 让 GitHub Pages 别跑 Jekyll | ❌ 删了 `_` 开头的文件会 404 |
| `编辑.bat` | 双击起编辑页 | — |

## 2. 数据流

```
content.json  ──build.py──▶  index.html + p/<id>.html
      ▲                            ▲
      │                   editor.py 改完 json 自动重建 + 刷新预览
   编辑页(浏览器)
```

`build.py` 入口：

- `render(data)` → 首页 HTML 字符串
- `render_page(site, page, notes)` → 单个详情页
- `shelf_html(notes)` → 书架区块
- `build()` → 写文件，返回 `(index.html, [详情页路径...])`
- `esc()` 做 HTML 转义；模板用 `str.format()`，**里面写 JS 时花括号要写成 `{{ }}`**

## 3. content.json 结构

```jsonc
{
  "site":  { "title":…, "brand":…, "brand_dot":…, "footer":…, "icon": "media/xx.png" 或空 },
  "nav":   [ { "label":"关于", "href":"#about" } ],
  "hero":  { "eyebrow":…, "title_1":…, "title_2":…, "lede":…, "buttons":[{ "label":…, "href":…, "style":"primary|ghost" }] },
  "about": { "title":…, "paragraphs":[…], "facts":[{ "k":…, "v":… }] },
  "work":  { "title":…, "cards":[{ "tag":…, "title":…, "desc":…, "page":"详情页 id（可选）" }] },
  "links": { "title":…, "items":[{ "label":…, "href":…, "external":true } 或 { "label":"Email", "copy":"邮箱" }] },
  "pages": { "title":…, "items":[{ "id":"cursor-canvas", "tag":…, "title":…, "lede":…, "body":["一段","一段"] }] },
  "notes": { "title":"书架", "lede":…, "items":[{ "id":…, "title":…, "kind":"text|image", "date":…, "summary":…, "body":[…], "image":"media/xx.png" }] }
}
```

- `pages.items[].id` 决定详情页路径 `p/<id>.html`，卡片靠 `card.page` 关联
- `notes.items[].kind === "image"` 时走图片板分支（带古典底座，`build.py` 里只有这一条分支，别另写样式）
- `body` 是"一行一段"的字符串数组

## 4. 设计语言（电子风）

CSS 变量在 `style.css` 顶部：

- 底色 `--bg:#06080c`，正文 `--txt:#f2f7ff`，次要 `--dim:#a8b6c9`，强调 `--accent:#58a6ff`，青色 `#7ef0c8`，金色 `#e0b96a`
- 44px 细网格底纹（`body::before`，`z-index:-1`），顶部一道冷光
- 全站**直角**（`border-radius: 0`），卡片四角有 10px 直角括号
- 按钮等宽大写 + `▸`，主按钮描边发光不填充
- `h2::before` 一根 34px 发光短线；`.eyebrow` 左侧 2px 竖条
- 字体：`"Microsoft YaHei UI"` 优先，等宽用 `ui-monospace, Consolas`

## 5. fx.js：光标系统

- `PALETTE`：三个光标 `夏乌拉 #ff8f3a` / `Dandan008 #00adef` / `大肥鱼 #4d6bfe`
- 每个元素带 `data-piece` 就是"可以被框出来"的块；`pieces` 在页面加载时收集
- `pickJob(c)`：从上往下领活，`top <= H*1.6` 提前建，`bottom < -120` 直接显示
- `assign()`：一次一对随机对角，任务链 `move → press → drag → release`；**只有 release 时才 `el.classList.add('in')`**（"框一合上就蹦出来"）
- 文字类元素用 `Range.getBoundingClientRect()` 取紧贴文字的框，避免通栏大框
- 状态机：`auto`（在外面干活）/ `away`（收进塔里）/ `busy`（演出中忽略连点）
- 右下角 HUD：`#hudTime` 时钟 + `#hudBtn` 开关（文案现在叫「光标动画」）
- 塔：`stowAway()` / `letOut()` 里用 `setTimeout` 排时序；**`fly` 的 `t0` 必须是 `performance.now() + 已有延迟` 的差值，写 `0` 会瞬移**
- `gatePoint()` 量的是 `.gate .lite`（门洞本体），别量整组 `.gate`——门扇会滑下去
- 卡片转场 `cardTransition(link)`：先 `stopMoves(); frames.length=0; floaters.length=0;`（否则会把框拉满屏），三只光标飞到卡片三个角，克隆卡片成 `.page-zoom` 覆盖层，用 `transform: translate+scale` 放大（改 width/height 在无头浏览器里不同步），600ms 后 `location.href`

## 6. editor.py：编辑页

- 标准库 `ThreadingHTTPServer`，`PORT_BASE = 8772`，被占用就 +1 试到 +9
- 路由：
  - `GET /` 编辑页（左表单 + 右 iframe 预览）
  - `GET /api/content` 读 content.json
  - `GET /files/*` 静态文件（预览 iframe、图片缩略图都走这条，**没有 `/media/` 路由**）
  - `POST /api/save` 写 json → `rebuild()` → 返回 `{"ok":true}`
  - `POST /api/upload?name=xxx` 存 `media/`，返回 `{"ok":true,"path":"media/xxx.png"}`
  - `POST /api/publish` `git add -A` → 有改动才 `commit -F -`（提交信息走 stdin 的 UTF-8）→ `git push`
- `rebuild()` 里必须 `importlib.reload(builder)`，否则改完 `build.py` 模板，保存时还在用内存里的旧模板（**"保存后塔没了"就是这么来的**）
- 前端 `SPEC` 数组驱动表单：分区 → 字段 / 列表字段；标签页由 `buildTabs()/showTab()` 生成；`renderPick()` 管书架的选书、挪位、增删
- 保存成功后 `refreshPreview()` 用时间戳刷新 iframe
- 发布结果用 `showLog(title, text, autoHideMs)` 显示：成功 8 秒自动收，失败常驻

## 7. 部署

- GitHub Pages，分支 `main`，根目录；`CNAME` = `dandan008.top`
- DNS（腾讯云 DNSPod，免费版只有 2 条记录）：
  - `@` A → `185.199.108.153`
  - `www` CNAME → `thanjinx.github.io`
- 根目录 `.nojekyll` 必须存在
- 日常发布：编辑页点「保存」→「发布」（填一句说明）
- 推完等 30 秒～1 分钟，`Ctrl+F5`

## 8. 硬坑清单（踩过的，别再踩）

| 症状 | 原因 | 修法 |
|---|---|---|
| 编辑页左边空白 | JS 在元素出现前就 `getElementById(...).addEventListener`，null 抛错整段脚本中断 | 元素放 `<script>` 之前，或判空 |
| 保存后塔/新结构没了 | `editor.py` 用旧 `build` 模块 | `importlib.reload` |
| 线上图片 404，本地正常 | GitHub Pages 跑 Jekyll，跳过 `_` / `.` 开头文件 | `.nojekyll` + 文件名净化（`lstrip('._-')`） |
| 编辑器缩略图破图 | 用了 `/media/...`，但只暴露 `/files/*` | `/files/` + 去掉前导斜杠 |
| 提交信息中文乱码 | Windows 命令行参数编码 | `git commit -F -` 走 stdin 的 UTF-8 字节 |
| `SyntaxError: unterminated string literal` | 用 heredoc/JSON 层给 Python 传 `\n` 被吃掉 | 用 `chr(10)` 拼 |
| 光标瞬移到角落 | `fly` 的 `t0: 0` | `t0: performance.now()` (+延迟) |
| 点卡片时框拉满屏 | 转场时旧框没清 | 转场开头 `stopMoves(); frames.length = 0` |
| 编辑页数据少了东西 | 浏览器开着旧页面，保存把旧数据写回去 | 改前先 F5 |
| 塔的线条互相穿插 | 没有遮挡 | `build.py` 里控制绘制顺序 + 体块不透明填充 |

## 9. 常见改动怎么做

- **改文案**：编辑页 → 对应标签页 → 改 → 保存
- **加一篇文章**：编辑页「随手记」→ `+ 加一本书` → 填 id/书名/类型/日期/正文 → 保存
- **加一张图**：类型选 `image`，点「选图片」上传，路径会写进 `image` 字段 → 保存（会自动生成底座）
- **加一个详情页**：编辑页「详情页」→ 加一项 → 填 id/tag/title/lede/body；再回「作品」里把卡片的「关联详情页」选上
- **改颜色/字体**：`style.css` 顶部的变量
- **加一个会动的新板块**：在 `build.py` 模板里给元素加 `data-piece`，它会自动被光标框出来

## 10. 别做的事

- 别手改 `index.html` / `p/*.html`（下次 build 就没了）
- 别删 `CNAME`、`.nojekyll`
- 别把临时截图、构建产物丢到项目根目录
- 别在没跑 `build.py` 的情况下直接改 json 然后推（页面不会更新）

## 11. 本地验证

```bash
cd /d/dshtools/个人网站
python build.py                # 重建，看输出"已生成 index.html（N 个可动块，M 个详情页）"
python editor.py --no-browser  # 起编辑页（改了 editor.py 需要重启）
```

截图验证（无头 Chromium + CDP）：`D:\dshworking\shaula\_shot.mjs`
```bash
node _shot.mjs "<url>" "<out.png>" [waitMs] [expr] [preExpr] [preWait]
# 例：node _shot.mjs "file:///D:/dshtools/个人网站/index.html" "D:/x.png" 3000
# HOVER="x,y" 环境变量可以在截图前把鼠标悬停到某点
```
