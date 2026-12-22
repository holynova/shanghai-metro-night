# 末班之后 / Shanghai & Beijing Metro Night

全屏地铁线路时间地图，覆盖**上海地铁**（14 条线路、338 站、836 个乘车方向，采集于 `2026-11-16`）与**北京地铁**（27 条线路、411 站含 1 座施工封闭站、1001 个乘车方向，采集于 `2026-12-22`）。

全天地铁运营状态仅在**早间开线**（最早班次发车至全网全开）与**夜间收车**（第一段停运至全网收车）两个窗口产生明显变化，中间长达 15 小时以上全网保持不变。点击**放映**自动快进跳过平稳白天，重点展示一头一尾两段变化；支持**早间开线 / 夜间收车**预设、**全图自适应**、**回到现在**、**移动端精简视图**、**纯净禅模式（快捷键 `Z`）**，以及**一键复制 AI 更新数据提示词**。

Explore first and last boarding times across **Shanghai** (14 lines, 338 stations, 836 directed segments; collected `2026-11-16`) and **Beijing** (27 lines, 411 stations, 1,001 directed segments; collected `2026-12-22`) on official schematic layouts. Playback presets isolate the **morning opening** and **evening closing** transition windows, while **film mode** fast-forwards across the static daytime plateau. Includes auto-fit full-network zoom, one-click return to current time, a clutter-free mobile layout, **Zen mode** (`Z`), visible collection dates, and a copyable AI data-update prompt.

![早间开线与夜间收车两段变化演示 / Morning opening and evening closing transitions](assets/demo-transitions.gif)

- [观看高清演示视频 / Watch 1280×800 MP4](assets/demo-transitions.mp4)
- [在线体验 / Live](https://xiaosang.cc/shanghai-metro-night/)
- [北京地铁直达 / Beijing view](https://xiaosang.cc/shanghai-metro-night/?city=beijing)
- [GitHub Repo](https://github.com/holynova/shanghai-metro-night)
- [AI 数据更新提示词 / AI Update Prompt](UPDATE_PROMPT.md)

## 功能亮点 / Highlights

- **京沪双城官方时刻表与官方图布局**：上海（14 线 / 338 站 / 836 方向）与北京（27 线 / 411 站 / 1001 方向），保留环线内外圈、短线半程终点、上海 2/10 号线加班车、北京首都机场线单向环以及八角游乐园施工封闭提示。
- **两段变化预设与快进放映**：时间轴直接提供「早间开线」「夜间收车」动态区间按钮；「放映」从早班前 5 分钟播至末班后 5 分钟，自动快速跳过中间 15 小时无变化白天。
- **纯净禅模式与精简移动端**：移动端精简次要按钮与冗余刻度；点工具栏「禅」或按 `Z` 进入全屏纯净地图视图。
- **全图自适应与回到现在**：打开页面与切换城市时自动缩放完整展示全网线路（缩放自适应窗口变化）；「回到现在」在任意播放/放映状态下均可一键切回实时。
- **数据采集核验与一键 AI 更新**：界面直接展示数据采集日期；说明面板与来源页均内置完整采集更新提示词，点击即可复制交给 AI 助手拉取最新官方数据。

## 界面预览 / Previews

| 上海浅色全图 / Shanghai Light | 北京浅色全图 / Beijing Light |
| --- | --- |
| ![上海浅色全图](assets/screenshot.png) | ![北京浅色全图](assets/screenshot-beijing.png) |

| 禅模式深色 / Zen Dark | 重点放映 / Transitions Film |
| --- | --- |
| ![禅模式深色](assets/screenshot-zen.png) | ![重点放映](assets/screenshot-cinema.png) |

<p align="center">
  <img src="assets/screenshot-mobile.png" width="240" alt="移动端精简界面 / Compact mobile layout">
  &nbsp;&nbsp;&nbsp;
  <img src="assets/qr.png" width="160" alt="扫码打开末班之后 / Open the metro map">
</p>

## 本地运行 / Run locally

```bash
pnpm test
pnpm run build
pnpm run dev
```

Requires Node.js and Python 3. Open http://localhost:5179 (`?city=beijing` for Beijing).

## 发布 / Deploy

```bash
pnpm run deploy:check
pnpm run deploy -- /path/to/holynova.github.io
```

Shared Worker `xiaosang-portfolio` · `xiaosang.cc/shanghai-metro-night/` · v1.1.0

源码与部署配置统一在 main；本地手动发布，不使用自动部署分支或 workflow。
Source and deployment configuration share main. Deploy manually from the committed production build.

官方数据与地图来源保存在 `sources/`（上海）与 `sources/beijing/`（北京）；本项目不隶属于上海地铁或北京地铁。详细规则见站内数据来源页。
Official source snapshots are retained in `sources/` and `sources/beijing/`. This independent project is not affiliated with Shanghai Metro or Beijing Subway.
