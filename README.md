# Talkshow Video Generation Skill for WorkBuddy

Automated RunningHub AI talkshow video generation workflow — CDP browser automation + prompt structure system.

## Features

- CDP-based Chrome automation (agent-browser, no PyAutoGUI mouse dependency)
- 5-segment / 6-segment prompt structure system (15s / 30s)
- 10 built-in topic templates (overtime, dating, renting, A-shares, etc.)
- Custom comedian style support (呼兰, 李雪琴, etc.)
- Adjustable video duration (15s default, 30s supported)
- Auto download video from `<video>` element src
- Email notification with video attachment (163 SMTP)

## Architecture

```
build_prompt.py     → Generate 5-segment prompt from topic template
submit_workflow.py  → Chrome CDP: upload image + fill prompt + click run
download_video.py   → Extract video URL from <video> element + urllib download
send_email.py       → Send video as email attachment
run_talkshow.py     → End-to-end orchestration
```

## Prerequisites

- Chrome browser with `--remote-debugging-port=9222 --user-data-dir=C:\ChromeDebugTmp`
- RunningHub account logged in (workflow: `2072949923334676482`)
- WorkBuddy with agent-browser skill
- Python 3.10+
- 163 email account (SMTP access)

## Usage

Tell your WorkBuddy agent:

- "生成一段关于加班的脱口秀"
- "做一个吐槽A股高开诱多的呼兰风格15s视频"
- "用这张照片生成李雪琴风格老板PUA员工的30s脱口秀"

## Prompt Structure (15s / 5 segments)

| Time | Segment | Purpose |
|------|---------|---------|
| [0-3s] | Hook | Provocative question / contrast |
| [3-5s] | Transition | Setup / self-deprecation |
| [5-10s] | Buildup | 3-4 contrast points |
| [10-12s] | Reveal | Punchline / twist |
| [12-15s] | Close | Confident closing line |

## Prompt Structure (30s / 6 segments)

| Time | Segment | Purpose |
|------|---------|---------|
| [0-3s] | Hook | Provocative question |
| [3-7s] | Transition | Setup context |
| [7-15s] | Buildup A | 3 contrast points |
| [15-22s] | Buildup B | 2-3 more contrast points |
| [22-27s] | Reveal | Punchline / twist |
| [27-30s] | Close | Confident closing |

## Workflow Parameters

| Parameter | Default | Notes |
|-----------|---------|-------|
| Duration | 15s | Adjustable (30s tested) |
| FPS | 24 | |
| Resolution | 704-720 x 1280 | Portrait 9:16 |
| RH cost | 40-71 RH | 15s ~40RH, 30s ~71RH |
| Gen time | ~3min (15s) / ~6min (30s) | |

## Video Download

Video URL extracted from `<video>` element's `src` attribute:
```
https://rh-images.xiaoyaoyou.com/<hash>/output/<filename>.mp4
https://rh-images.xiaoyaoyou.com/<hash>/<date>/<id>.mp4
```
Downloaded via Python `urllib.request`.

## Files

```
SKILL.md                          → Main skill documentation
scripts/build_prompt.py           → Prompt generator (10 topics)
scripts/submit_workflow.py        → Chrome CDP automation
scripts/download_video.py         → Video URL extraction + download
scripts/send_email.py             → 163 SMTP email sender
scripts/run_talkshow.py            → End-to-end runner
references/prompt_structure.md    → Prompt structure deep-dive
references/talkshow_formulas.md   → Comedy rhythm formulas
references/examples.md             → Complete examples + run logs
```

## License

MIT
