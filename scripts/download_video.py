#!/usr/bin/env python3
"""
轮询并下载 RunningHub 生成的脱口秀视频

定期检查工作流历史，找到最新生成的视频并下载到本地。

关键修正（基于实际运行验证）：
- 视频 URL 从 <video> 元素的 src 属性提取
- URL 格式（两种均见过）：
  - https://rh-images.xiaoyaoyou.com/<hash>/output/<filename>.mp4
  - https://rh-images.xiaoyaoyou.com/<hash>/<date>/<id>.mp4
- 下载用 Python urllib（aria2c 路径不存在）
- 生成约需 3 分钟（实测 03:05 ~ 03:20）
- 通过截图观察历史记录面板判断完成状态
"""

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

# 修复 Windows 控制台 GBK 编码
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

AGENT_BROWSER_CMD = "C:/Users/Administrator/AppData/Roaming/npm/agent-browser.cmd"
WORKFLOW_URL = "https://runninghub.cn/ai-detail/2072949923334676482"
DEFAULT_OUTPUT_DIR = "C:/Users/Administrator/Videos/talkshow"


def run_cmd(cmd: str, timeout: int = 30) -> tuple[int, str]:
    """执行 agent-browser 命令"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="ignore",
        )
        return result.returncode, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return -1, "TIMEOUT"
    except Exception as e:
        return -1, str(e)


def get_video_urls() -> list[str]:
    """从页面 <video> 元素提取视频 URL"""
    js_code = (
        'JSON.stringify(Array.from(new Set('
        'Array.from(document.querySelectorAll("video source, video"))'
        '.map(function(v){return v.src || v.currentSrc || "";})'
        '.filter(function(s){return s && s.indexOf("rh-images") >= 0 && s.indexOf(".mp4") >= 0;})'
        ')))'
    )
    code, out = run_cmd(f'"{AGENT_BROWSER_CMD}" eval "{js_code}"', timeout=20)
    if code != 0 or not out.strip():
        return []

    try:
        text = out.strip()
        start = text.find("[")
        end = text.rfind("]")
        if start >= 0 and end > start:
            urls = json.loads(text[start:end + 1])
            return [u for u in urls if u]
    except Exception:
        pass
    return []


def get_generation_status() -> dict:
    """获取当前生成状态"""
    js_code = (
        '(function(){'
        'var s={running:false,progress:"",taskId:"",videoReady:false,videoUrls:[]};'
        'var t=document.body.innerText;'
        'if(t.indexOf("生成中")>=0){s.running=true;'
        'var m=t.match(/生成中\\s*(\\d+:\\d+)/);if(m)s.progress=m[1];}'
        'var m2=t.match(/taskId[:：]\\s*(\\d+)/);if(m2)s.taskId=m2[1];'
        'var v=document.querySelectorAll("video");'
        'if(v.length>0){s.videoReady=true;'
        'v.forEach(function(e){if(e.src)s.videoUrls.push(e.src);if(e.currentSrc)s.videoUrls.push(e.currentSrc);});}'
        'return JSON.stringify(s);'
        '})()'
    )
    code, out = run_cmd(f'"{AGENT_BROWSER_CMD}" eval "{js_code}"', timeout=20)
    if code != 0 or not out.strip():
        return {"running": True, "progress": "?", "taskId": "", "videoReady": False, "videoUrls": []}
    try:
        text = out.strip()
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
    except Exception:
        pass
    return {"running": True, "progress": "?", "taskId": "", "videoReady": False, "videoUrls": []}


def take_screenshot(output_path: str) -> bool:
    """截图（直接传路径）"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    code, out = run_cmd(f'"{AGENT_BROWSER_CMD}" screenshot "{output_path}"', timeout=15)
    return code == 0


def download_file(url: str, output_path: str) -> bool:
    """使用 Python urllib 下载文件"""
    abs_path = os.path.abspath(output_path)
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)

    print(f"→ 下载视频: {url}")
    print(f"→ 保存到: {abs_path}")

    try:
        # 添加 User-Agent 避免被拒
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        with urllib.request.urlopen(req, timeout=120) as response:
            total = int(response.headers.get("Content-Length", 0))
            downloaded = 0
            with open(abs_path, "wb") as f:
                while True:
                    chunk = response.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        pct = downloaded * 100 // total
                        print(f"\r  下载进度: {downloaded // 1024}KB / {total // 1024}KB ({pct}%)", end="", flush=True)
            print()  # 换行

        if os.path.exists(abs_path) and os.path.getsize(abs_path) > 1024:
            size_mb = os.path.getsize(abs_path) / (1024 * 1024)
            print(f"✅ 下载完成: {abs_path} ({size_mb:.1f} MB)")
            return True
        print(f"❌ 下载文件过小: {os.path.getsize(abs_path)} bytes")
        return False
    except Exception as e:
        print(f"❌ 下载失败: {e}")
        # 退而求其次用 PowerShell
        print("→ 尝试用 PowerShell 下载...")
        ps_cmd = f'powershell -Command "Invoke-WebRequest -Uri \'{url}\' -OutFile \'{abs_path}\' -UseBasicParsing"'
        code, out = run_cmd(ps_cmd, timeout=180)
        if code == 0 and os.path.exists(abs_path) and os.path.getsize(abs_path) > 1024:
            size_mb = os.path.getsize(abs_path) / (1024 * 1024)
            print(f"✅ 下载完成（PowerShell）: {abs_path} ({size_mb:.1f} MB)")
            return True
        print(f"❌ PowerShell 下载也失败: {out[:200]}")
        return False


def click_history_item() -> bool:
    """点击历史记录中最新完成的任务项，加载视频到预览区"""
    # 点击第一个历史记录项
    code, out = run_cmd(
        f'"{AGENT_BROWSER_CMD}" click ".history-item:nth-of-type(1)"',
        timeout=15,
    )
    if code == 0:
        time.sleep(2)
        return True
    # 退而求其次用 JS
    js = (
        'var items=document.querySelectorAll(".history-item-model, [class*=history-item]");'
        'if(items.length>0){items[0].click();"CLICKED";}else{"NOT_FOUND";}'
    )
    code, out = run_cmd(f'"{AGENT_BROWSER_CMD}" eval "{js}"', timeout=15)
    if "CLICKED" in out:
        time.sleep(2)
        return True
    return False


def wait_and_download(
    poll_interval: int = 60,
    max_wait_minutes: int = 10,
    output_dir: str = DEFAULT_OUTPUT_DIR,
    screenshot_dir: str | None = None,
) -> str | None:
    """等待生成完成并下载视频

    Args:
        poll_interval: 轮询间隔（秒），默认 60
        max_wait_minutes: 最大等待时间（分钟），默认 10
        output_dir: 输出目录
        screenshot_dir: 截图保存目录（可选）

    Returns:
        下载的视频文件路径，失败返回 None
    """
    print("=" * 60)
    print(f"等待视频生成完成（最多 {max_wait_minutes} 分钟）...")
    print(f"输出目录: {output_dir}")
    print("=" * 60)

    os.makedirs(output_dir, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")

    max_polls = (max_wait_minutes * 60) // poll_interval
    for attempt in range(1, max_polls + 1):
        print(f"\n[{attempt}/{max_polls}] 检查状态...")
        status = get_generation_status()

        if status.get("videoReady"):
            urls = status.get("videoUrls") or []
            if not urls:
                urls = get_video_urls()
            if urls:
                print(f"✅ 视频已就绪: {urls[0]}")
                output_path = os.path.join(output_dir, f"talkshow_{timestamp}.mp4")
                if download_file(urls[0], output_path):
                    return output_path
                print("⚠️  下载失败，重试中...")
            else:
                print("⚠️  视频就绪但未找到 URL，尝试点击历史记录...")
                click_history_item()
                time.sleep(2)
                urls = get_video_urls()
                if urls:
                    output_path = os.path.join(output_dir, f"talkshow_{timestamp}.mp4")
                    if download_file(urls[0], output_path):
                        return output_path
        elif status.get("running"):
            print(f"⏳ 生成中... 已用 {status.get('progress', '?')}")
        else:
            print(f"⏳ 状态未知，尝试截图...")
            if screenshot_dir:
                take_screenshot(os.path.join(screenshot_dir, f"waiting_{attempt}.png"))

        # 每次都截图记录状态
        if screenshot_dir:
            take_screenshot(os.path.join(screenshot_dir, f"poll_{attempt:02d}.png"))

        if attempt < max_polls:
            time.sleep(poll_interval)

    print(f"❌ 超过最大等待时间 {max_wait_minutes} 分钟")
    return None


def main():
    if len(sys.argv) > 1:
        output_dir = sys.argv[1]
    else:
        output_dir = DEFAULT_OUTPUT_DIR

    if len(sys.argv) > 2:
        max_minutes = int(sys.argv[2])
    else:
        max_minutes = 10

    if len(sys.argv) > 3:
        poll_interval = int(sys.argv[3])
    else:
        poll_interval = 60

    screenshot_dir = sys.argv[4] if len(sys.argv) > 4 else None

    result = wait_and_download(poll_interval, max_minutes, output_dir, screenshot_dir)
    if result:
        print(f"\n✅ 视频已下载: {result}")
        sys.exit(0)
    else:
        print("\n❌ 未能下载视频")
        sys.exit(1)


if __name__ == "__main__":
    main()
