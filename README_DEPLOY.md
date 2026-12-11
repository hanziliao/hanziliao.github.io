# GitHub Pages 免费上线指南（推荐平台）

你已同时具备 **Google Sites** 和 **GitHub** 账号，综合新版设计的需求，**强烈推荐直接使用 GitHub Pages 托管 `website/` 整站**（同样 0 服务器成本、永久免费、支持绑定个人域名）：

### 为什么选 GitHub Pages 而不是 Google Sites？
1. **CV 页面原生内嵌 PDF**：可直接显示可滚动的 PDF 预览并支持新标签打开，不受 Google Drive 权限与预览框限制。
2. **About Me 3 秒渐入音乐 + 右下角音符悬浮窗**：点击导航栏 `About Me` 属于同域顶层用户交互，浏览器允许 3 秒后平滑渐入轻柔背景音乐，右下角 `♪` 悬浮开关全局可控；Google Sites 的第三方 `<iframe>` 沙盒往往拦截自动播放且无法做整页悬浮窗。
3. **版式克制纯净**：完整保留深蓝/天空蓝点缀、纯白留白、`Newsreader + Inter` 学者字体、斜体隐形生物学彩蛋与个人相册灯箱，无平台多余顶栏与边距限制。

---

## 3 分钟发布步骤（GitHub Pages）

1. 登录 GitHub，点击右上角 **+** → **New repository**。
2. **Repository name** 填写 `<你的GitHub用户名>.github.io`（例如 `hanziliao.github.io`），可见性选 **Public**，点击 **Create repository**。
3. 将 `C:\Users\Wizard\Desktop\PhD\website\` 目录中的以下文件上传到该仓库根目录（注意：不要上传 `9ce28a4e194a82e2261a4d961bf583c.jpg` 原文件重复副本、`google-sites/` 目录或有版权风险的商业 MP3）：
   - `index.html`
   - `style.css`
   - `app.js`
   - `favicon.svg`
   - `.nojekyll`
   - `files/CV_Hanzi_Liao.pdf`
   - `images/portrait.jpg`
   - `images/moment-archery.jpg`、`images/moment-staircase.jpg`、`images/moment-mountain.jpg`、`images/moment-cubes.jpg`、`images/moment-tibet.jpg`（以及你后续添加的个人照片）
4. 打开仓库 **Settings → Pages**：
   - **Source** 选 `Deploy from a branch`
   - **Branch** 选 `main` / `/ (root)`，点击 **Save**。
5. 等待 1–2 分钟，访问 `https://<你的GitHub用户名>.github.io` 即可上线。

---

## 音乐版权说明与替换方式

- 默认使用内置的 **原创柔音钢琴氛围和弦（Web Audio API，Bm–G–D–A 进行）**：不复制任何受版权保护的录音或原曲主旋律，**零版权风险、零加载体积**，进入 `About Me` 后 3 秒平滑渐入（柔和音量 16%），单击右下角 `♪` 随时开关。
- **不建议将 `C:\CloudMusic` 中的商业订阅下载音乐（MP3/FLAC）直接上传到公开 GitHub 仓库**：订阅许可仅限个人离线收听，不包含互联网公开传播权，且公开 GitHub 仓库可能触发版权下架（DMCA）。
- 若你后续获得**明确免版税 / CC0 / CC BY-NC 授权**的钢琴版 MP3（建议压缩至 2–5 MB 以内），只需将其保存为 `website/audio/piano.mp3`，并在 `app.js` 顶部把 `CUSTOM_AUDIO_URL` 改为 `'audio/piano.mp3'` 即可无缝沿用同一 3 秒渐入与悬浮音符开关逻辑。
