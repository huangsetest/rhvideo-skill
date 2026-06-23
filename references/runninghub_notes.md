# RunningHub 技术笔记

## 图片下载 URL 格式

```
https://rh-images.xiaoyaoyou.com/{user_id}/output/{filename}.png
```

**重要**：RunningHub CDN 会将原始 PNG 转码为 JPEG，URL 变为：
```
https://rh-images.xiaoyaoyou.com/{user_id}/output/{filename}.png?imageMogr2/format/jpeg/ignore-error/1
```

带 `?imageMogr2/format=jpeg` 的 URL 是 CDN 转码后的 JPEG，**丢失了 LSB 水印数据**，无法用于解码。必须去掉 `?imageMogr2...` 参数获取原始 PNG。

## 判断图片是否原始

检查图片文件的 Magic Bytes：
- PNG: `89 50 4E 47`
- JPEG: `FF D8 FF`

可用以下 Node.js 代码检测：
```javascript
const fs = require('fs');
const buf = fs.readFileSync('image.png').slice(0, 4);
const isPng = buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4E && buf[3] === 0x47;
console.log(isPng ? 'PNG (original)' : 'Not PNG (CDN-transcoded)');
```

## 任务 ID（taskid）

RunningHub 每个生成任务有唯一的 taskid，格式如：`2049518237095432194`

## TT_img_dec.exe 解码器

- 水印模式: RunningHub 使用 20% 水印强度

## ComfyUI iframe 信息

- iframe id: `iframe{WORKFLOW_ID}`（如 `iframe2026998599288102914`）
- 同一域名 (runninghub.cn)，可同源访问
- 可用 `document.getElementById('iframe...').contentWindow.eval()` 执行 JS

## 工作流运行按钮

RunningHub 工作流页面中：
- "运行 Lite/Standard" — Standard 模式（比 Plus 慢）
- "运行 Plus" — Plus 模式（更快）

## 相关 API 端点（可能）

```
GET https://www.runninghub.cn/api/task/{taskid}
GET https://www.runninghub.cn/api/image/{taskid}
GET https://www.runninghub.cn/api/download/{taskid}
```

注意：这些 API 未验证，实际端点可能不同。
