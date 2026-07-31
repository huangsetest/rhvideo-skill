#!/usr/bin/env python3
"""
发送邮件工具 - 脱口秀视频生成后发送邮件

支持发送视频文件（MP4）作为附件。
"""
import os
import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# 修复 Windows 控制台 GBK 编码
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# 163 邮箱配置
SMTP_HOST = "smtp.163.com"
SMTP_PORT = 465
FROM_EMAIL = "aistudent2077@163.com"
AUTH_CODE = "QNHe638SL6yzZxmq"


def send_video_email(
    video_path: str,
    subject: str,
    body: str,
    to_email: str = FROM_EMAIL,
) -> None:
    """发送带视频附件的邮件

    Args:
        video_path: 视频文件绝对路径
        subject: 邮件主题
        body: 邮件正文
        to_email: 收件人邮箱（默认发给本人）
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"视频文件不存在: {video_path}")

    msg = MIMEMultipart()
    msg["From"] = FROM_EMAIL
    msg["To"] = to_email
    msg["Subject"] = subject

    msg.attach(MIMEText(body, "plain", "utf-8"))

    # 添加视频附件
    filename = os.path.basename(video_path)
    with open(video_path, "rb") as f:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(f.read())
    encoders.encode_base64(part)
    part.add_header(
        "Content-Disposition",
        f'attachment; filename="{filename}"',
    )
    msg.attach(part)

    server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT)
    server.login(FROM_EMAIL, AUTH_CODE)
    server.sendmail(FROM_EMAIL, to_email, msg.as_string())
    server.quit()
    print(f"✅ 邮件已发送至 {to_email}：{subject}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python send_email.py <video_path> <subject> [body]")
        sys.exit(1)

    video_path = sys.argv[1]
    subject = sys.argv[2]
    body = sys.argv[3] if len(sys.argv) > 3 else "脱口秀视频已生成"

    send_video_email(video_path, subject, body)