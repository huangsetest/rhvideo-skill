#!/usr/bin/env python3
"""
脱口秀视频生成主流程

完整的端到端流程：
1. 根据主题生成结构化提示词
2. 提交到 RunningHub LTX2.3 工作流（需已登录 Chrome）
3. 等待生成完成并下载视频
4. 通过 163 邮箱发送给用户

注意：提交步骤（Step 2）建议按 SKILL.md 中的手动流程操作，
因为 submit_workflow.py 需要 Chrome 已用正确的参数启动。
WorkBuddy 主流程通常直接用 agent-browser 命令操作，不依赖此脚本。

使用方式:
    python run_talkshow.py "吐槽加班文化"
    python run_talkshow.py "恋爱焦虑" --reference "C:/path/to/face.png"
    python run_talkshow.py "AI工程师" --skeleton
"""

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# 修复 Windows 控制台 GBK 编码
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).parent
SKILL_DIR = SCRIPT_DIR.parent

EMAIL_FROM = "aistudent2077@163.com"
EMAIL_TO = "aistudent2077@163.com"


def run_script(script_name: str, *args: str) -> bool:
    """运行同目录下的 Python 脚本"""
    script_path = SCRIPT_DIR / script_name
    cmd = [sys.executable, str(script_path), *args]
    print(f"\n→ 执行: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=str(SCRIPT_DIR))
    return result.returncode == 0


def main():
    parser = argparse.ArgumentParser(description="脱口秀视频生成主流程")
    parser.add_argument("topic", help="脱口秀主题")
    parser.add_argument("--character", help="角色描述", default="一位身穿黑色礼服的年轻女性脱口秀演员")
    parser.add_argument("--reference", help="参考图路径", default=None)
    parser.add_argument("--skeleton", action="store_true", help="使用骨架提示词（无预设主题时）")
    parser.add_argument("--max-wait", type=int, default=10, help="最大等待时间（分钟），默认 10")
    parser.add_argument("--no-email", action="store_true", help="不发送邮件")
    parser.add_argument("--no-submit", action="store_true", help="不提交（仅生成提示词）")
    parser.add_argument("--output-dir", default="C:/Users/Administrator/Videos/talkshow", help="视频输出目录")
    args = parser.parse_args()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    screenshot_dir = SKILL_DIR.parent / "talkshow_logs" / timestamp

    print("=" * 70)
    print(f"🎤 脱口秀视频生成 - {args.topic}")
    print(f"⏰ 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # ===== Step 1: 生成提示词 =====
    print("\n📝 Step 1/4: 生成脱口秀提示词...")
    prompt_file = SKILL_DIR.parent / f"talkshow_prompt_{timestamp}.txt"
    prompt_args = [args.topic, "--output", str(prompt_file)]
    if args.skeleton:
        prompt_args.append("--skeleton")
    if not run_script("build_prompt.py", *prompt_args):
        print("❌ 提示词生成失败")
        sys.exit(1)

    with open(prompt_file, "r", encoding="utf-8") as f:
        prompt = f.read()
    print(f"✅ 提示词已生成 ({len(prompt)} 字符)")

    # 显示提示词让用户确认
    print("\n" + "─" * 70)
    print("生成的提示词预览：")
    print("─" * 70)
    print(prompt)
    print("─" * 70)

    if args.no_submit:
        print("\n⚠️  --no-submit 已指定，跳过提交步骤")
        print(f"💡 提示词已保存到: {prompt_file}")
        print("   你可以手动到 RunningHub 提交：")
        print(f"   https://runninghub.cn/ai-detail/2072949923334676482")
        return

    # ===== Step 2: 提交工作流 =====
    print("\n🚀 Step 2/4: 提交到 RunningHub...")
    print("⚠️  注意：submit_workflow.py 需要 Chrome 已用 --remote-debugging-port=9222 启动")
    print("   如果脚本失败，请按 SKILL.md 中的手动流程用 agent-browser 命令操作")
    submit_args = [str(prompt_file)]
    if args.reference:
        submit_args.append(args.reference)
    submit_args.append(str(screenshot_dir))
    if not run_script("submit_workflow.py", *submit_args):
        print("❌ 提交失败")
        print("💡 请按 SKILL.md 中的手动流程操作：")
        print("   1. 杀掉 Chrome 进程")
        print("   2. 用 --remote-debugging-port=9222 --user-data-dir=C:\\ChromeDebugTmp 启动 Chrome")
        print("   3. agent-browser connect 9222")
        print("   4. agent-browser upload 'input[type=\"file\"]' <参考图>")
        print("   5. 填入提示词（用 native setter）")
        print("   6. agent-browser click '.run-cell--standard'")
        sys.exit(1)

    # ===== Step 3: 等待并下载 =====
    print("\n⏳ Step 3/4: 等待视频生成（预计约 3 分钟）...")
    video_path = None
    if run_script(
        "download_video.py",
        args.output_dir,
        str(args.max_wait),
        "60",
        str(screenshot_dir),
    ):
        # 找到最新下载的视频
        output_dir = Path(args.output_dir)
        videos = sorted(output_dir.glob("talkshow_*.mp4"), key=lambda p: p.stat().st_mtime)
        if videos:
            video_path = str(videos[-1])
            print(f"✅ 视频已下载: {video_path}")

    if not video_path:
        print("❌ 视频下载失败")
        print(f"💡 请手动检查 RunningHub 历史: {screenshot_dir}")
        sys.exit(1)

    # ===== Step 4: 发送邮件 =====
    if args.no_email:
        print("\n⚠️  --no-email 已指定，跳过邮件发送")
        print(f"💡 视频文件: {video_path}")
        return

    print("\n📧 Step 4/4: 发送邮件...")
    subject = f"脱口秀视频 - {args.topic} - {datetime.now().strftime('%Y-%m-%d')}"
    body = f"""你的脱口秀视频已生成完成！

主题: {args.topic}
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
视频文件: {os.path.basename(video_path)}

附件中为生成的 15 秒脱口秀视频。

—— WorkBuddy 脱口秀视频生成器
"""
    if run_script("send_email.py", video_path, subject, body):
        print("\n" + "=" * 70)
        print("✅ 完成！脱口秀视频已通过邮件发送")
        print(f"📹 视频: {video_path}")
        print(f"📧 邮件已发送至: {EMAIL_TO}")
        print("=" * 70)
    else:
        print("❌ 邮件发送失败")
        print(f"💡 视频仍保存到: {video_path}")
        sys.exit(1)


if __name__ == "__main__":
    main()
