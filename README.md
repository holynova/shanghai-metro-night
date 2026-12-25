<p align="right"><a href="README.en.md">English</a></p>

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="末班之后 · 上海地铁首末班时间地图示例">
</p>

<p align="center">
  <a href="https://xiaosang.cc/shanghai-metro-night/">▶ 在线体验（上海）</a>
  ·
  <a href="https://xiaosang.cc/shanghai-metro-night/?city=beijing">▶ 北京地铁</a>
  ·
  <a href="https://xiaosang.cc/shanghai-metro-night/?city=guangzhou">▶ 广州地铁</a>
  ·
  <a href="https://github.com/holynova/shanghai-metro-night">GitHub 仓库</a>
  ·
  <a href="./UPDATE_PROMPT.md">AI 更新数据提示词</a>
</p>

**末班之后**是一张覆盖**上海地铁**（14 条线路、338 站、836 个乘车方向，采集于 `2026-11-16`）、**北京地铁**（27 条线路、411 站含 1 座施工封闭站、1,001 个乘车方向，采集于 `2026-12-22`）与**广州地铁**（23 条线路含广佛线与佛山 2 号线、333 站含 1 座暂停服务站、790 个乘车方向，采集于 `2026-12-25`）的双向首末班时间地图。全屏示意图搭配极简悬浮胶囊与 Canvas 2D 列车波前扫光动画，一眼看清每个车站、每个方向在当前时刻还能不能上车。

## 早晚两段变化演示

全天运营状态仅在**早间开线**（最早发车至全网全开）与**夜间收车**（首段停运至全网收车）两段明显变化，中间 15 小时以上保持不变。「放映」会自动快进跳过白天平稳时段，重点呈现一头一尾两段演化：

<p align="center">
  <img src="./assets/demo-transitions.gif" width="100%" alt="早间开线与夜间收车两段变化演示">
</p>

<p align="center">
  <a href="./assets/demo-transitions.mp4">观看高清 1280×800 演示视频 (MP4)</a>
  ·
  <a href="./assets/guangzhou-original-60fps.mp4">广州地铁早晚原始录屏（1080×1920，60 fps，32.3 秒）</a>
</p>

## 截图预览

<p align="center">
  <img src="./assets/readme/screenshot-desktop.png" width="100%" alt="桌面端上海深色全图：极简胶囊 HUD、站名开关与右下缩放胶囊">
</p>

| 北京地铁全图（27 线 · 411 站） | 广州地铁放映与线路日志 |
| --- | --- |
| ![北京地铁全图](./assets/screenshot-beijing.png) | ![重点放映](./assets/screenshot-cinema.png) |

<p align="center">
  <img src="./assets/readme/screenshot-mobile.png" width="260" alt="移动端精简胶囊界面：内置早间/夜间/全天预设、站名开关与双指缩放">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="./assets/qr.png" width="150" alt="扫码打开末班之后">
</p>

## 功能亮点

- **沪京穗三城官方时刻表与线网布局**：上海（14 线 / 338 站 / 836 方向）、北京（27 线 / 411 站 / 1,001 方向）与广州（23 线 / 333 站 / 790 方向），保留环线内外圈、短线半程终点、上海 2/10 号线加班车、北京首都机场线单向环以及八角游乐园、广州机场南暂停服务提示。
- **列车波前扫光动画**：线路层由视口级 Canvas 2D 驱动，开线沿真实弯曲轨道向前扫亮、收车沿始发方向退去，兼顾 60fps 流畅度与像素级站名对齐。
- **极简胶囊 HUD 与站名开关**：大屏与移动端统一采用无大卡片的轻透明胶囊；右上「站名」一键切换站名显示/隐藏（默认显示）；按 `Z` 或点击「禅」进入纯净禅模式。
- **自然缩放与全图自适应**：打开与切换城市自动适配全网；支持双指捏合、`Ctrl+滚轮`、双击地图、键盘 `+`/`-`/`0` 以及右下角 `− 全图 +` 微胶囊缩放。
- **两段变化预设与快进放映**：大屏与移动端均提供「早间 / 夜间 / 全天」预设及「回现在」按钮；「放映」自动跳过白天的平稳时段。
- **线路日志与弹幕**：播放时在右上角切换显示方式，或点击 × 隐藏提示。每条记录标明时间、线路和开线或收车状态，色点与地图配色一致。
- **数据采集核验与一键 AI 更新**：界面展示数据采集日期，说明面板与 [UPDATE_PROMPT.md](./UPDATE_PROMPT.md) 内置完整提示词，一键复制交给 AI 即可拉取最新官网数据。

## 数据说明

- 首末班时刻来自上海地铁、北京地铁、广州地铁官方公开页面/接口（快照保存在 `sources/`、`sources/beijing/`、`sources/guangzhou/`）；广州线网布局参考高德地图示意图，不含临时运营调整。
- 灰色只表示该方向当前无后续班次可上车，不代表轨道上没有列车，也不保证换乘成功。
- 本项目为独立作品，不隶属于上海地铁、北京地铁或广州地铁；详细来源见站内 `sources.html`。

## 本地运行

需要 Node.js 与 Python 3：

```bash
pnpm test     # 52 项测试，全部通过
pnpm run build
pnpm run dev  # 打开 http://localhost:5179（?city=beijing / ?city=guangzhou）
```

## 技术结构

纯原生 ES 模块 + Canvas 2D 线路扫光 + SVG 矢量站名，零运行时前端框架依赖：

```
dist/index.html        入口：全屏地图 + 极简胶囊 HUD
dist/app.mjs           交互状态、缩放手势、放映循环与站名开关
dist/route-canvas.mjs  视口级 Canvas 2D 线路渲染与列车波前扫光
dist/cities.mjs        上海 / 北京 / 广州城市注册表
dist/map-data.mjs      上海 338 站坐标与 836 条路径
dist/official-data.mjs 上海 14 线官方首末班时刻表
dist/beijing-data.mjs  北京 27 线 411 站坐标、路径与时刻表
dist/guangzhou-data.mjs 广州 23 线 333 站坐标、路径与时刻表
dist/schedule.mjs      时刻、跨日延时、环线与短线计算
dist/show-plan.mjs     早间开线 / 夜间收车变化段检测与放映编排
tests/                 52 项自动化测试
```
