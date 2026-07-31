---
name: talkshow-video-gen
description: |
  通过 RunningHub 云端 LTX2.3 工作流生成单段脱口秀视频。
  本 skill 接收用户的中文脱口秀主题/题材描述，自动生成符合「时间分段+镜头+台词+语气」结构的多镜头提示词，提交到 RunningHub 工作流，下载生成的视频，并通过 163 邮箱发送成品。
  触发场景：「生成一段关于 X 的脱口秀」「用这个参考人物说一段脱口秀」「帮我做一个单口喜剧片段」。
agent_created: true
---

# Talkshow Video Gen

通过 RunningHub 云端 LTX2.3 数字人脱口秀工作流，根据用户的主题描述自动生成单段脱口秀视频。

## 工作原理

1. **接收主题**：用户提供脱口秀题材（例如"吐槽加班文化"、"恋爱焦虑"、"相亲尴尬瞬间"）。
2. **生成结构化提示词**：使用内置的脱口秀节奏公式，将主题拆分为 5 段（开篇钩子 → 铺垫 → 包袱核心 → 释放 → 收尾），每段带时间戳、镜头、台词、语气、画面。
3. **提交到 RunningHub**：使用已登录的 Chrome（远程调试端口 9222），通过 agent-browser 自动化填入参数、上传参考图、粘贴提示词、点击运行。
4. **下载并发送邮件**：视频生成完毕后（约 3 分钟），下载到本地，通过 163 邮箱发给用户。

## 关键学习（来自参考视频 workbuddy参考视频.mp4 + 实际运行验证）

参考视频揭示了 RunningHub「脱口秀爆款-LTX2.3 极速文图生视频工作流」的标准用法：

- **工作流地址**：`https://runninghub.cn/ai-detail/2072949923334676482`
- **可调参数**：时长（默认 15s，可改为 30s，实测 30s 正常）、帧率 24 fps、竖屏 9:16（宽 704-720、高 1280，分辨率可能微调）
- **消耗**：约 40-60 RH 算力（15s 实测 40 RH，30s 实测 71 RH，时长翻倍消耗约翻倍）
- **生成耗时**：约 3 分钟（15s 实测 03:05，30s 实测 05:55）
- **必需输入**：
  1. **提示词**：按 `[时间区间] 镜头 | 节奏 | 演员动作+表情+台词 | 语气 | 画面` 结构写（**必填**）
  2. **参看图**（参考形象图）：一张角色图（**可选**，不上传则使用上次或默认数字人形象）

## Chrome 浏览器启动（关键！已登录 RunningHub）

**绝对不要用 `agent-browser launch` 或 `agent-browser open` 启动新浏览器** — 那样会打开一个未登录的 Chrome 实例。

正确流程：

1. **杀掉所有 Chrome 进程**：
   ```powershell
   Stop-Process -Name chrome -Force -ErrorAction SilentlyContinue
   Start-Sleep -Seconds 3
   ```

2. **用桌面快捷方式启动已登录的 Chrome**（路径来自 `C:\Users\Administrator\Desktop\chrome.exe.lnk`）：
   ```powershell
   Start-Process -FilePath "C:\Users\Administrator\AppData\Local\Google\Chrome\Bin\chrome.exe" `
     -ArgumentList "--remote-debugging-port=9222", "--user-data-dir=C:\ChromeDebugTmp", "https://runninghub.cn/ai-detail/2072949923334676482"
   Start-Sleep -Seconds 5
   ```
   这个 Chrome 配置目录 `C:\ChromeDebugTmp` 已登录 RunningHub（userId: `1949861721846046721`，nickName: `user_wrbnnfj9`）。

3. **连接 agent-browser 到 CDP 端口**：
   ```bash
   agent-browser connect 9222
   ```

4. **验证登录状态**：
   ```bash
   agent-browser eval "JSON.stringify({userId: document.cookie.match(/userId=([^;]+)/)?.[1], nickName: JSON.parse(localStorage.getItem('userInfo')||'{}').nickName})"
   ```
   如果 `userId` 为 `null` 或不存在，说明未登录，需要用户手动在浏览器中登录 RunningHub。

## agent-browser 命令速查（实测可用语法）

| 操作 | 正确命令 | 注意 |
|------|---------|------|
| 连接 CDP | `agent-browser connect 9222` | Chrome 必须已用 `--remote-debugging-port=9222` 启动 |
| 执行 JS | `agent-browser eval "<js_code>"` | JS 代码要压缩成一行（用 `tr '\n' ' '` 或直接写一行） |
| 截图 | `agent-browser screenshot <输出路径>` | **直接传路径**，不要用 `--output` |
| 上传文件 | `agent-browser upload "<css_selector>" <文件路径>` | **必须带 CSS 选择器**，如 `input[type="file"]` |
| 点击 | `agent-browser click "<css_selector>"` | 用 CSS 选择器，如 `.run-cell--standard` |
| 按键 | `agent-browser press <key>` | 如 `Escape`、`Enter` |

**注意**：`agent-browser eval` 执行多行 JS 时，需要把换行符替换为空格，或者把 JS 写成 IIFE 单行形式。

## 脱口秀提示词结构（核心知识）

详细结构与示例见 `references/prompt_structure.md`。

每个时间段的固定写法：

```
[0-3s] 镜头：中景轻微推镜 | 开篇抓人 | 演员身体前倾，手指观众方向，一脸"我忍你很久了"的嫌弃表情，撅着开口："XXX" | 语气：犀利质问 | 画面：轻微仰拍，舞台灯光聚焦
```

时间分段默认为 5 段（适配 15 秒视频）：

| 时间 | 节奏标签 | 作用 |
|------|---------|------|
| [0-3s] | 开篇抓人 | 用挑衅性/反差感问题钩住观众 |
| [3-5s] | 过渡铺垫 | 用一句调侃建立对比/委屈感 |
| [5-10s] | 抖包袱情绪核心 | 列出 3-4 个对比点（"第一点...第二点...第三点..."） |
| [10-12s] | 包袱释放 | 抛出金句/反转结论 |
| [12-15s] | 自信收尾 | 回归自信表情，给一句总结或反问 |

**30 秒版本（6 段）**：将抖包袱核心拆成两段、[3-5s] 铺垫延长到 [3-7s]、在 22-27s 处加包袱释放：

| 时间 | 节奏标签 | 作用 |
|------|---------|------|
| [0-3s] | 开篇钩子 | 单句反问或悬念 |
| [3-7s] | 铺垫 | 自问自答，建立反差 |
| [7-15s] | 抖包袱核心A | 3 个并列点（"我看好你 → 你反正不敢走"） |
| [15-22s] | 抖包袱核心B | 翻译梗（"加班给你机会 → 白嫖你不给钱"） |
| [22-27s] | 包袱释放 | 双面反问（辞职是白眼狼/留下来是老板好） |
| [27-30s] | 收尾定格 | 竖拇指或反讽定格 |

更多喜剧节奏公式与镜头词汇表见 `references/talkshow_formulas.md`。

## 标准操作流程

### 第 1 步：生成脱口秀提示词

调用 `scripts/build_prompt.py`，传入用户主题，输出可直接粘贴到 RunningHub 的完整提示词。

```bash
python scripts/build_prompt.py "吐槽加班文化" --output prompt.txt
```

脚本内置 10 个预设主题（加班、恋爱、相亲、租房、健身、外卖、程序员、考试、A股、炒股），未匹配的主题会生成骨架提示词。WorkBuddy 也可以直接手写提示词（参考 `references/prompt_structure.md` 的格式），不依赖脚本。

**特定风格（如呼兰风格）建议手写**：预设模板偏通用，如需呼兰风格（语速飞快、自嘲、"对不对？是不是？"反问结尾），建议 WorkBuddy 直接按格式手写 5 段式提示词，效果更好。参考 `references/examples.md` 中 A股高开诱多的实际呼兰风格提示词。

### 第 2 步：启动已登录的 Chrome 并提交到 RunningHub

**不要用 `submit_workflow.py` 脚本**（它使用旧版 API，有 bug）。直接用 agent-browser 命令操作：

1. 杀掉所有 Chrome 进程
2. 用 `--remote-debugging-port=9222 --user-data-dir=C:\ChromeDebugTmp` 启动 Chrome（已登录 RunningHub）
3. `agent-browser connect 9222` 连接
4. 验证登录状态（检查 `userId` cookie）
5. 等待页面加载（sleep 3-5 秒）
6. （可选）**改时长**：用 native setter 改 第一个可见的 `<input type="number">` 为目标时长（如 30）。默认 15s
7. （可选）上传参考图：`agent-browser upload 'input[type="file"]' <图片路径>` — 不上传则使用上次/默认形象
8. 填入提示词到 textarea（用 native setter 方法，见下方代码）
9. 截图确认
10. 点击「立即运行」按钮：`agent-browser click '.run-cell--standard'`
11. 截图记录提交状态和 taskId

**textarea 填充的关键代码**（React 状态更新必须用 native setter）：

```javascript
(function(){
  var promptText = <JSON编码的提示词字符串>;
  var ta = document.querySelectorAll('textarea')[0];
  if(!ta) return 'NO_TEXTAREA';
  var nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  nativeSetter.call(ta, promptText);
  ta.dispatchEvent(new Event('input', {bubbles:true}));
  ta.dispatchEvent(new Event('change', {bubbles:true}));
  return 'OK len=' + ta.value.length;
})()
```

**提示词传入 JS 的安全方式**：用 Python `json.dumps()` 将提示词编码为 JSON 字符串，写入临时 `.js` 文件，再用 `agent-browser eval "$(cat file.js | tr '\n' ' ')"` 执行。

**参考图（可选）**：不需要每次都上传。如果不上传参考图，工作流会使用上次上传的形象或默认数字人。仅在需要更换角色形象时上传。要求：
- 真人照片（不能用二次元/卡通）
- 半身或全身，光线均匀
- 如用户未提供且需要更换，可用 ImageGen 工具生成一张

### 第 3 步：等待生成并下载

视频生成约需 3 分钟。等待方式：

1. 每 60-90 秒截图一次，观察右侧「历史记录」面板
2. 当看到视频缩略图出现（不再是"生成中 00:xx"倒计时），说明完成
3. 点击历史记录中完成的任务项，视频会加载到主预览区
4. 从 `<video>` 元素提取视频 URL：
   ```javascript
   document.querySelectorAll('video source, video').map(function(v){return v.src || v.currentSrc;})
   ```
5. 用 Python `urllib` 或 PowerShell `Invoke-WebRequest` 下载

视频 URL 格式示例（两种均见过）：
- `https://rh-images.xiaoyaoyou.com/<hash>/output/<filename>.mp4`
- `https://rh-images.xiaoyaoyou.com/<hash>/<date>/<id>.mp4`

### 第 4 步：发送邮件

调用 `scripts/send_email.py`，将视频作为附件发送到 `aistudent2077@163.com`。

```bash
python scripts/send_email.py <视频路径> "脱口秀视频 - <主题> - <日期>"
```

## 用户偏好（来自 USER.md）

- 邮箱：`aistudent2077@163.com`
- 邮箱授权码：`QNHe638SL6yzZxmq`
- Chrome 路径：`C:\Users\Administrator\AppData\Local\Google\Chrome\Bin\chrome.exe`
- Chrome 桌面快捷方式：`C:\Users\Administrator\Desktop\chrome.exe.lnk`（已配置 `--remote-debugging-port=9222 --user-data-dir=C:\ChromeDebugTmp`，已登录 RunningHub）
- agent-browser：`C:\Users\Administrator\AppData\Roaming\npm\agent-browser.cmd`
- Python：`C:\Users\Administrator\.workbuddy\binaries\python\versions\3.13.12\python.exe`

## 注意事项

1. **Chrome 启动**：必须用 `--remote-debugging-port=9222 --user-data-dir=C:\ChromeDebugTmp` 启动，这个 profile 已登录 RunningHub。**绝对不要**用 agent-browser 自带的 Chrome 或 `--user-data-dir` 指向默认 `User Data` 目录（会导致 profile 锁冲突）。
2. **textarea 填充**：RunningHub 使用 React，直接 `ta.value = 'xxx'` 不会触发状态更新。必须用 `Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set` native setter + `dispatchEvent`。
3. **「立即运行」按钮**：不是 `<button>` 元素，而是 `.run-cell--standard` 的 div。用 `agent-browser click '.run-cell--standard'` 点击。
4. **上传参考图（可选）**：用 `agent-browser upload 'input[type="file"]' <文件路径>`，必须带 CSS 选择器。不上传则使用上次/默认形象。
5. **视频 URL 提取**：从 `<video>` 元素的 `src` 属性获取，不需要点击下载按钮。
6. **aria2c 不可用**：USER.md 中记录的 aria2c 路径实际不存在，视频下载用 Python urllib 或 PowerShell。
7. **历史记录查询**：视频生成状态在右侧「历史记录」面板，通过观察 `生成中 00:xx` 倒计时判断进度。完成后会显示视频缩略图。
8. **参考图（可选）**：不必每次上传，不上传时使用上次/默认形象。仅在需更换角色时上传，必须是清晰的人像（无遮挡），全身或半身最佳；不要使用二次元/卡通形象。
9. **费用**：每次生成约 40-60 RH（15s），30s 约 70-80 RH，运行前确认余额充足。
10. **JS 执行**：`agent-browser eval` 执行多行 JS 时，需将换行替换为空格（`tr '\n' ' '`），或写成 IIFE 单行形式。
11. **视频分辨率**：非固定 720×1280，实测也有 704×1280，不影响生成质量。
12. **邮件发送**：用 `from email import encoders` + `encoders.encode_base64(part)`，不要用 `from email.utils import encodebytes`（后者会报错）。

## 触发场景示例

- "生成一段关于 35 岁危机的脱口秀"
- "用我这张照片做一个吐槽相亲的脱口秀"
- "参考这个人物说一段单口喜剧，主题是租房"
- "我想看一段关于程序员脱发的脱口秀视频"
- "帮我做一个吐槽 X 的脱口秀"
- "生成一个关于今天 A股高开诱多的呼兰风格 15s 视频"
- "做一个炒股亏钱的脱口秀"
- "用我这张照片做一段李雪琴风格 30s 老板PUA员工的脱口秀"

## 资源目录

- `scripts/build_prompt.py` — 脱口秀提示词生成器（核心，内置 10 个预设主题）
- `scripts/submit_workflow.py` — RunningHub 浏览器自动化提交（旧版，建议参考 SKILL.md 手动操作）
- `scripts/download_video.py` — 视频下载与状态轮询
- `scripts/send_email.py` — 邮件发送（视频附件）
- `scripts/run_talkshow.py` — 端到端主流程脚本
- `references/prompt_structure.md` — 提示词结构详解
- `references/talkshow_formulas.md` — 喜剧节奏公式与镜头词汇
- `references/examples.md` — 完整示例（提示词+生成的视频特征）

## 端到端使用示例

```bash
# 仅生成提示词
python scripts/build_prompt.py "吐槽加班文化" --output prompt.txt

# 生成提示词（骨架模式，无预设主题）
python scripts/build_prompt.py "AI工程师" --skeleton --output prompt.txt

# 发送邮件
python scripts/send_email.py "C:/path/to/video.mp4" "脱口秀视频 - 吐槽加班 - 2026-07-31"
```

**注意**：提交到 RunningHub 的步骤建议按 SKILL.md 中「标准操作流程 → 第 2 步」手动用 agent-browser 命令操作，而非依赖 `submit_workflow.py` 脚本（该脚本使用旧版 API）。
