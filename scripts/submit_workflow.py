#!/usr/bin/env python3
"""
提交脱口秀提示词到 RunningHub LTX2.3 工作流

通过已登录的 Chrome（远程调试端口 9222）+ agent-browser 自动化提交。

关键修正（基于实际运行验证）：
- 不用 agent-browser launch/open，而是用 --remote-debugging-port=9222 --user-data-dir=C:\\ChromeDebugTmp 启动已登录的 Chrome
- agent-browser connect 9222 连接
- screenshot 直接传路径（不是 --output）
- upload 需要 CSS 选择器
- textarea 用 native setter 填充（React 兼容）
- 「立即运行」按钮是 .run-cell--standard div，不是 button
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

# 修复 Windows 控制台 GBK 编码
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

AGENT_BROWSER_CMD = "C:/Users/Administrator/AppData/Roaming/npm/agent-browser.cmd"
CHROME_PATH = "C:/Users/Administrator/AppData/Local/Google/Chrome/Bin/chrome.exe"
CHROME_USER_DATA_DIR = "C:/ChromeDebugTmp"  # 已登录 RunningHub 的 Chrome profile
CDP_PORT = 9222
WORKFLOW_URL = "https://runninghub.cn/ai-detail/2072949923334676482"


def run_cmd(cmd: str, timeout: int = 60) -> tuple[int, str]:
    """执行命令，返回 (exit_code, output)"""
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


def kill_chrome() -> bool:
    """杀掉所有 Chrome 进程"""
    print("→ 关闭所有 Chrome 进程...")
    run_cmd('taskkill /F /IM chrome.exe 2>nul', timeout=15)
    time.sleep(3)
    # 确认已全部关闭
    code, out = run_cmd('tasklist | findstr /I chrome', timeout=10)
    if "chrome" in out.lower():
        print("⚠️  仍有 Chrome 进程残留，再等 3 秒...")
        time.sleep(3)
    print("✅ Chrome 进程已清理")
    return True


def launch_chrome_logged_in(url: str = WORKFLOW_URL) -> bool:
    """启动已登录 RunningHub 的 Chrome（远程调试端口 9222）"""
    print(f"→ 启动 Chrome（已登录 profile: {CHROME_USER_DATA_DIR}）...")
    # 用 PowerShell Start-Process 启动（避免 Git Bash 路径转换问题）
    ps_cmd = (
        f'Start-Process -FilePath "{CHROME_PATH}" '
        f'-ArgumentList "--remote-debugging-port={CDP_PORT}",'
        f'"--user-data-dir={CHROME_USER_DATA_DIR}",'
        f'"{url}"'
    )
    run_cmd(f'powershell -Command "{ps_cmd}"', timeout=15)
    time.sleep(5)  # 等待 Chrome 启动

    # 验证 CDP 端口可用
    code, out = run_cmd(f'curl -s http://localhost:{CDP_PORT}/json/version', timeout=10)
    if code == 0 and "Browser" in out:
        print(f"✅ Chrome CDP 端口 {CDP_PORT} 可用")
        return True
    print(f"⚠️  CDP 端口不可用，再等 3 秒...")
    time.sleep(3)
    code, out = run_cmd(f'curl -s http://localhost:{CDP_PORT}/json/version', timeout=10)
    if "Browser" in out:
        print(f"✅ Chrome CDP 端口 {CDP_PORT} 可用")
        return True
    print(f"❌ Chrome CDP 端口不可用: {out[:200]}")
    return False


def connect_agent_browser() -> bool:
    """连接 agent-browser 到 Chrome CDP"""
    print("→ 连接 agent-browser...")
    # 先关闭旧的连接
    run_cmd(f'"{AGENT_BROWSER_CMD}" close --all', timeout=10)
    time.sleep(1)
    code, out = run_cmd(f'"{AGENT_BROWSER_CMD}" connect {CDP_PORT}', timeout=15)
    if code == 0:
        print("✅ agent-browser 已连接")
        return True
    print(f"❌ 连接失败: {out}")
    return False


def verify_login() -> bool:
    """验证 RunningHub 登录状态"""
    print("→ 验证 RunningHub 登录状态...")
    js = (
        'JSON.stringify({userId: document.cookie.match(/userId=([^;]+)/)?.[1], '
        'nickName: JSON.parse(localStorage.getItem("userInfo")||"{}").nickName, '
        'virtualCoin: JSON.parse(localStorage.getItem("userInfo")||"{}").virtualCoin})'
    )
    code, out = run_cmd(f'"{AGENT_BROWSER_CMD}" eval "{js}"', timeout=15)
    if code != 0:
        print(f"❌ 验证失败: {out}")
        return False

    # 解析结果
    try:
        text = out.strip()
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            info = json.loads(text[start:end + 1])
            user_id = info.get("userId")
            nick = info.get("nickName")
            coin = info.get("virtualCoin")
            if user_id and user_id != "null":
                print(f"✅ 已登录: userId={user_id}, nickName={nick}, 余额={coin}")
                return True
            print(f"❌ 未登录（userId={user_id}），需要用户手动在浏览器中登录 RunningHub")
            return False
    except Exception as e:
        print(f"❌ 解析登录状态失败: {e}")
    print(f"❌ 登录验证失败: {out[:200]}")
    return False


def upload_reference_image(image_path: str) -> bool:
    """上传参考图到第一个 file input"""
    if not os.path.exists(image_path):
        print(f"⚠️  参考图不存在: {image_path}")
        return False

    print(f"→ 上传参考图: {image_path}")
    # agent-browser upload 需要 CSS 选择器 + 文件路径
    code, out = run_cmd(
        f'"{AGENT_BROWSER_CMD}" upload \'input[type="file"]\' "{image_path}"',
        timeout=30,
    )
    if code != 0:
        print(f"⚠️  上传参考图失败: {out}")
        return False
    print("✅ 参考图已上传")
    time.sleep(2)  # 等待上传完成
    return True


def fill_prompt(prompt_text: str) -> bool:
    """填入提示词到 textarea（用 native setter 兼容 React）"""
    print(f"→ 填入提示词 ({len(prompt_text)} 字符)...")

    # 将提示词编码为 JSON 字符串，安全嵌入 JS
    prompt_json = json.dumps(prompt_text, ensure_ascii=False)

    # 构造 JS 代码（IIFE 形式，可压缩为单行）
    js_code = f"""(function(){{var t={prompt_json};var ta=document.querySelectorAll('textarea')[0];if(!ta)return 'NO_TEXTAREA';var ns=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;ns.call(ta,t);ta.dispatchEvent(new Event('input',{{bubbles:true}}));ta.dispatchEvent(new Event('change',{{bubbles:true}}));return 'OK len='+ta.value.length;}})()"""

    # 写入临时文件避免 shell 转义问题
    js_file = os.path.join(os.environ.get("TEMP", "/tmp"), "fill_prompt.js")
    with open(js_file, "w", encoding="utf-8") as f:
        f.write(js_code)

    # 读取并用 tr 去掉换行
    code, out = run_cmd(
        f'"{AGENT_BROWSER_CMD}" eval "$(cat \'{js_file}\' | tr \'\\n\' \' \')"',
        timeout=20,
    )
    if code != 0:
        print(f"❌ 填入提示词失败: {out}")
        return False
    if "OK" in out:
        print(f"✅ 提示词已填入: {out.strip()[:100]}")
        return True
    print(f"❌ 填入提示词失败: {out}")
    return False


def click_run_button() -> bool:
    """点击「立即运行」按钮（.run-cell--standard div）"""
    print("→ 点击「立即运行」...")
    # 「立即运行」按钮是 .run-cell--standard div，不是 button
    code, out = run_cmd(
        f'"{AGENT_BROWSER_CMD}" click ".run-cell--standard"',
        timeout=15,
    )
    if code != 0:
        # 退而求其次：用 JS 点击
        print("⚠️  CSS 选择器点击失败，尝试 JS 点击...")
        js = (
            'var btns=document.querySelectorAll("*");'
            'for(var i=0;i<btns.length;i++){'
            'var el=btns[i];'
            'if(el.children.length===0&&el.textContent.trim()==="立即运行"){'
            'var p=el;'
            'while(p&&p.tagName!=="BUTTON"&&!p.classList.contains("run-cell")&&!p.onclick){p=p.parentElement;if(p===document.body)break;}'
            'p.click();'
            'return "CLICKED";'
            '}'
            '}'
            '"NOT_FOUND"'
        )
        code, out = run_cmd(f'"{AGENT_BROWSER_CMD}" eval "{js}"', timeout=15)
        if "CLICKED" in out:
            print("✅ 已点击「立即运行」（JS 方式）")
            return True
        print(f"❌ 点击运行按钮失败: {out}")
        return False
    print("✅ 已点击「立即运行」")
    return True


def take_screenshot(output_path: str) -> bool:
    """截图（直接传路径，不用 --output）"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    code, out = run_cmd(
        f'"{AGENT_BROWSER_CMD}" screenshot "{output_path}"',
        timeout=15,
    )
    return code == 0


def submit_talkshow_workflow(
    prompt: str,
    reference_image: str | None = None,
    screenshot_dir: str | None = None,
) -> bool:
    """提交脱口秀工作流

    Args:
        prompt: 脱口秀提示词文本
        reference_image: 参考图路径（可选）
        screenshot_dir: 截图保存目录（可选）

    Returns:
        是否成功提交
    """
    print("=" * 60)
    print("提交脱口秀工作流")
    print("=" * 60)

    # 1. 杀掉 Chrome
    if not kill_chrome():
        return False

    # 2. 启动已登录的 Chrome
    if not launch_chrome_logged_in():
        return False

    # 3. 连接 agent-browser
    if not connect_agent_browser():
        return False

    # 4. 等待页面加载
    print("→ 等待页面加载...")
    time.sleep(5)

    # 5. 验证登录
    if not verify_login():
        print("❌ RunningHub 未登录，请用户手动登录后重试")
        return False

    # 6. 截图初始状态
    if screenshot_dir:
        os.makedirs(screenshot_dir, exist_ok=True)
        take_screenshot(os.path.join(screenshot_dir, "01_loaded.png"))

    # 7. 上传参考图
    if reference_image:
        if upload_reference_image(reference_image):
            if screenshot_dir:
                take_screenshot(os.path.join(screenshot_dir, "02_image_uploaded.png"))

    # 8. 填入提示词
    if not fill_prompt(prompt):
        return False

    if screenshot_dir:
        take_screenshot(os.path.join(screenshot_dir, "03_prompt_filled.png"))

    # 9. 点击运行
    if not click_run_button():
        return False

    if screenshot_dir:
        time.sleep(3)
        take_screenshot(os.path.join(screenshot_dir, "04_submitted.png"))

    print("=" * 60)
    print("✅ 提交完成，等待生成中...")
    print("=" * 60)
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python submit_workflow.py <prompt_file_or_text> [reference_image] [screenshot_dir]")
        sys.exit(1)

    prompt_arg = sys.argv[1]
    if os.path.exists(prompt_arg):
        with open(prompt_arg, "r", encoding="utf-8") as f:
            prompt_text = f.read()
    else:
        prompt_text = prompt_arg

    reference = sys.argv[2] if len(sys.argv) > 2 else None
    screenshot_dir = sys.argv[3] if len(sys.argv) > 3 else None

    success = submit_talkshow_workflow(prompt_text, reference, screenshot_dir)
    sys.exit(0 if success else 1)
