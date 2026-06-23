---
name: rhvideo
description: |
  RunningHub AI视频生成自动化工作流。
  用户上传图片路径 → 自动执行 RunningHub 工作流（上传图片、点击运行、下载latent文件、解码为MP4）→ 发送邮件通知。
  触发词：生成视频、runninghub视频、图片转视频、帮我生成视频、图生视频、视频生成
---

# RunningHub AI视频生成工作流

## 工作流程

用户说"生成视频"等触发词后，执行以下步骤：

### Step 1: 确认图片路径

用户需提供图片路径。若未提供，引导用户提供。

### Step 2: 修改脚本图片路径

编辑 `runninghub_auto.py`，将 `UPLOAD_FILE` 改为用户提供的图片路径：

```python
UPLOAD_FILE = r"用户图片路径"
```

### Step 3: 运行脚本

```powershell
python -X utf8 runninghub_auto.py
```

### Step 4: 监控执行

脚本自动完成：
1. 固定 Chrome 窗口到左半屏
2. 导航到 RunningHub 工作流页面
3. Shift+M 打开节点搜索 → 选中 Load Image 节点
4. 上传图片 → 点击运行
5. 等待生成完成 → 下载 latent 文件
6. 调用 ComfyUI 解码 latent → 生成 MP4
7. 发送邮件通知

### 脚本配置

| 配置项 | 说明 |
|--------|------|
| `UPLOAD_FILE` | 上传的图片路径 |
| `WORKFLOW_URL` | RunningHub 工作流 URL |
| `COMFYUI_WORKFLOW` | ComfyUI wandecoder 工作流路径 |
| `EMAIL_TO` | 收件人邮箱 |
| `WAIT_GENERATE` | 等待生成秒数（默认10） |

### 安全机制

- FAILSAFE = True，鼠标移到左上角紧急中止
- 运行期间请勿移动鼠标

### 触发词

- 生成视频
- 图生视频
- 帮我生成视频
- 图片转视频
- runninghub视频
- 视频生成

### 执行完成后

回复用户："视频已生成并发到邮箱"
