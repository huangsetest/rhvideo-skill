# RunningHub Video Generation Skill for OpenClaw

Automated RunningHub AI video generation workflow for OpenClaw agents.

## Features

- 🎬 Upload image → auto-execute RunningHub workflow → generate MP4 video
- 📧 Email notification with video attachment
- 🖱️ PyAutoGUI automation for RunningHub web interface
- 🔧 ComfyUI latent decoding support

## Prerequisites

- Chrome browser (logged into RunningHub)
- ComfyUI running locally (for latent decoding)
- Python 3 with PyAutoGUI
- Node.js with nodemailer (for email notifications)

## Setup

1. Copy the `scripts/` and `references/` directories to your preferred location
2. Configure `runninghub_auto.py` with your workflow URL and paths
3. Set environment variables for email:
   ```bash
   export SMTP_HOST=smtp.163.com
   export SMTP_PORT=465
   export SMTP_USER=your@email.com
   export SMTP_PASS=your-auth-code
   ```

## Usage

Tell your OpenClaw agent:
- "生成视频"
- "图生视频"
- "runninghub视频"

Then provide an image path when prompted.

## Safety

- FAILSAFE = True — move mouse to top-left corner to emergency stop
- Do not move mouse during automation

## License

MIT
