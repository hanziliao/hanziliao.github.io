# 个人学术网站部署指南（Google Sites & 免费托管方案）

本目录提供了两套**零服务器成本**的上线方案：
- **方案 A（Google Sites）**：直接匹配你目前使用 Google Sites 的计划，通过原生顶部导航 + 嵌入我们的自定义交互组件完成部署。
- **方案 B（GitHub Pages 免费托管整站）**：同样不需要个人服务器且永久免费，可直接发布 `website/` 中的完整定制网页（100% 保留全部排版、动效、CV 下载与音乐彩蛋）。

---

## 方案 A：Google Sites 搭建与嵌入步骤（约 10 分钟）

### 1. 全局外观设置（还原 Song + Bai 极简学者风格）
1. 打开 [sites.google.com](https://sites.google.com/) 新建空白站点，站点标题填 **`Hanzi(Bruce) LIAO 廖晗滋`**。
2. 点击右上角 **设置（齿轮图标）→ 导航**：
   - 模式选择 **顶部（Top）**，颜色选择 **白色（White）**。
3. 右侧面板点击 **主题（Themes）→ 自定义（Custom）**：
   - **主强调色**：`#1B5E63`（深青墨色）
   - **主文本色**：`#161B22`
   - **次级背景块（Style 2）**：`#F5F7F8`（浅石灰色）
   - **标题字体**：`Newsreader`（或 `Merriweather`）
   - **正文字体**：`Inter`（或 `Lato`）

### 2. 创建 4 个顶部导航页面
在右侧 **页面（Pages）** 中依次创建：
1. **`Home`**（主页）
2. **`Research`**
3. **`CV`**
4. **`About Me`**

### 3. 各页面内容配置
- **Home**：
  - 上半区（白色背景，两栏布局）：左侧插入 `images/portrait.jpg`（证件照）；右侧填入职称、导师（Professor Endong Yang and Professor Sili Zhou）、研究方向、办公室地址、邮箱与 Google Drive 托管的 `CV_Hanzi_Liao.pdf` 链接。
  - 下半区（浅石灰色背景，参考 Yan Bai 主页）：左栏粘贴 `index.html` 中的两段英文 Biography；右栏放置 Recent Updates。
- **Research**：
  - 点击右侧 **插入（Insert）→ 嵌入（Embed）→ 嵌入代码（Embed Code）**，直接全选复制粘贴 `google-sites/research_widget.html` 的全部代码并拉宽至整栏，即可获得**论文标题无超链接 + 会议报告直挂论文下方 + 可展开 Abstract** 的极简排布。
  - 下方可用原生文本框补充 `Workshops & Summer Schools` 列表。
- **CV**：
  - 上传 `files/CV_Hanzi_Liao.pdf` 到 Google Drive（权限设为“知道链接的任何人可查看”），点击 **插入 → 云端硬盘（Drive）** 嵌入 PDF 预览，并在顶部加一个 `Download CV (PDF)` 按钮。
- **About Me**：
  - 点击 **插入 → 嵌入 → 嵌入代码**，全选复制粘贴 `google-sites/about_me_widget.html` 的全部代码（包含 **China Biology Olympiad 二等奖互动菌落彩蛋 + 低音量 Avicii 风格柔音钢琴播放器 + 键盘输入 `avicii` 隐藏彩蛋**）。
  - 下方参考 Angus Chu 教授的 `Personal Pictures`，直接用 Google Sites 原生 **插入 → 图片** 放上你的个人生活照（目前可先放 `images/gallery-botanical.jpg` 与 `images/gallery-piano.jpg`，随时替换为自己的照片）。

---

## 方案 B：GitHub Pages 免费托管整站（同样无需个人服务器）

如果希望呈现与本地预览 100% 一致的完整自定义体验：
1. 在 GitHub 新建公开仓库 `<你的用户名>.github.io`。
2. 将 `C:\Users\Wizard\Desktop\PhD\website\` 目录下的 `index.html`、`style.css`、`app.js`、`favicon.svg`、`images/`、`files/`（以及后续的 `audio/`）上传至仓库根目录。
3. 进入仓库 **Settings → Pages → Branch 选择 `main`** 保存，1 分钟后即可通过 `https://<你的用户名>.github.io` 访问。

---

## 如何替换为你的 Avicii 钢琴版 MP3 文件

由于 Avicii 原曲受版权保护，公开网络中并无官方公有领域（Public Domain）直链 MP3；目前播放器内置了**柔音钢琴合成器（Web Audio API，默认 20% 轻音量）**，并附带了经核实的 Rousseau 版 *Wake Me Up* YouTube 钢琴演奏链接。

如果你后续准备好自己的钢琴版 MP3 文件，只需一步即可无缝切换（仍保持柔和低音量 20% 默认值）：
1. **整站版（`website/`）**：
   - 将文件保存为 `website/audio/avicii-piano.mp3`，在 `app.js` 顶部将 `CUSTOM_AUDIO_URL` 改为 `'audio/avicii-piano.mp3'`；或在页面右下角点击 **Load local MP3** 即时试听。
2. **Google Sites 嵌入版（`google-sites/about_me_widget.html`）**：
   - 将 MP3 托管到 GitHub 仓库 raw 链接或其他 HTTPS 外链，填入 `about_me_widget.html` 脚本顶部的 `var CUSTOM_AUDIO_URL = '你的HTTPS直链';` 即可。
