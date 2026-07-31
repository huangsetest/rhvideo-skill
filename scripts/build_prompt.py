#!/usr/bin/env python3
"""
脱口秀提示词生成器

根据用户给定的主题，自动生成符合 RunningHub「脱口秀爆款-LTX2.3」工作流格式的
5 段式（15 秒）时间分段提示词。

使用方式:
    python build_prompt.py <主题> [--character <角色描述>] [--style <风格>]

示例:
    python build_prompt.py "吐槽加班文化"
    python build_prompt.py "恋爱焦虑" --character "一位身穿黑色西装的年轻女性脱口秀演员"
    python build_prompt.py "相亲尴尬" --style self_deprecating
"""

import argparse
import sys
from pathlib import Path

# 修复 Windows 控制台 GBK 编码问题
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


# 5 段时间分段模板（每段的镜头/节奏/语气/画面骨架固定，台词需要填充）
SEGMENT_TEMPLATES = [
    {
        "time": "[0-3s]",
        "rhythm": "开篇抓人",
        "camera": "中景轻微推镜",
        "tone": "犀利质问",
        "scene": "轻微仰拍，舞台灯光聚焦",
        "action_template": '演员身体前倾，手指观众方向，一脸"__EMOJI__"的__EXPRESSION__表情，__OPENING__开口："__DIALOGUE__"',
    },
    {
        "time": "[3-5s]",
        "rhythm": "过渡铺垫",
        "camera": "近景，镜头微微推近",
        "tone": "自嘲调侃",
        "scene": "暖色侧光，红丝绒幕布",
        "action_template": '演员收住手势，换上一副"__TRANSITION__"的表情，眉头无奈："__DIALOGUE__"',
    },
    {
        "time": "[5-10s]",
        "rhythm": "抖包袱情绪核心",
        "camera": "近景固定",
        "tone": "夸张控诉",
        "scene": "聚光打亮，背景虚化",
        "action_template": '演员左手展开数第一点："__POINT1__"，右手握开数第二点："__POINT2__"，双手一摊散第三点："__POINT3__"',
    },
    {
        "time": "[10-12s]",
        "rhythm": "包袱释放",
        "camera": "特写快速推镜",
        "tone": "犀利质问",
        "scene": "正面打光，面部清晰",
        "action_template": '演员向前迈一步，眼神放光，脱口而出："__DIALOGUE__"',
    },
    {
        "time": "[12-15s]",
        "rhythm": "自信收尾",
        "camera": "中景固定",
        "tone": "自信笃定",
        "scene": "全身中景，舞台灯光柔化",
        "action_template": '演员身体后靠，双手抱胸，扬起下巴，对着镜头说："__DIALOGUE__"',
    },
]


# 主题 → 段子要素映射表（用户可扩展）
TOPIC_TEMPLATES = {
    "加班": {
        "hook": "最近大家都在说内卷，我今天想问问，咱们这帮打工人，到底是给老板打工，还是给咖啡机打工？",
        "transition": "我来给你算算账",
        "buildup_dialogue": "我凌晨两点下班回家，还能做一桌饭——你怎么好意思点外卖？",
        "points": [
            "你刷短视频学理财",
            "别人周末来报班学烘焙，你在家刷手机到下午六点",
            "别人花钱理财搞创业，你工资到账先还充花呗再充会员",
        ],
        "reveal": "所以不是我不努力，是这个世界的努力不值钱！",
        "close": "别人笑我太疯癫，我笑他人看不穿——不，我不是李白，我是脱口秀演员。",
    },
    "恋爱": {
        "hook": "我妈问我什么时候结婚，我说我结婚对象还没投胎呢。",
        "transition": "我来给你算算账",
        "buildup_dialogue": "我妈给我介绍对象，简历比我找工作还长——身高、体重、学历、户口、父母退休金，一个都不能少。",
        "points": [
            "你看上人家，人家看不上你",
            "你看不上人家，人家看不上你的车",
            "你看上的看不上你，看上你的你看不上——这不叫恋爱，这叫俄罗斯方块",
        ],
        "reveal": "所以不是我单身，是这届对象实在太贵！",
        "close": "别人笑我太挑剔，我笑他人太着急——不，我不是独身主义，我是在等那个能让我心甘情愿刷碗的人。",
    },
    "相亲": {
        "hook": "相亲最可怕的，不是对方不好看，是对方一上来就问我有没有房。",
        "transition": "我来给你算算账",
        "buildup_dialogue": "我自我介绍还没说完，对方已经把我的人生规划到了退休——'你打算什么时候要二胎？'我二胎连老婆都还没有呢！",
        "points": [
            "你问我月薪多少",
            "你问我有没有兄弟姐妹",
            "你问我爸妈退休金是不是双职工——叔叔阿姨，我是来相亲的，不是来面试的",
        ],
        "reveal": "所以不是相亲难，是大家把相亲过成了审计。",
        "close": "别人笑我太挑剔，我笑他人太着急——不，我不是来相亲的，我是来演小品的。",
    },
    "租房": {
        "hook": "租房最扎心的不是房东涨租，是涨完租你还觉得自己赚了。",
        "transition": "我来给你算算账",
        "buildup_dialogue": "我看房的时候中介说'南北通透，采光极佳'——我住进去才发现，南北通透是因为窗户漏风，采光极佳是因为没有窗帘。",
        "points": [
            "隔壁每天早上六点装修",
            "楼上半夜十一点练架子鼓",
            "楼下大爷遛狗，狗比你起得还早——这不叫房子，这叫交响乐现场",
        ],
        "reveal": "所以不是我想搬走，是这个房子想把我送走！",
        "close": "别人笑我太折腾，我笑他人没住过——不，我不是租客，我是流浪诗人。",
    },
    "健身": {
        "hook": "办了健身卡不去，这钱就当是给教练的心理咨询费了。",
        "transition": "我来给你算算账",
        "buildup_dialogue": "我办了年卡只去过 3 次，洗澡倒是去了 12 次——健身卡最大的作用是让我的洗澡更有仪式感。",
        "points": [
            "办卡前幻想自己能练出马甲线",
            "办卡后只学会了用储物柜",
            "教练比我还急，发了 58 条微信催我去上课",
        ],
        "reveal": "所以不是我不自律，是办卡这个动作已经耗尽了我的全部意志力！",
        "close": "别人笑我太懒散，我笑他人太天真——不，我不是不健身，我是精神上已经锻炼了。",
    },
    "外卖": {
        "hook": "我妈说我天天吃外卖不健康，我说我健康得很——因为我连早饭都不吃。",
        "transition": "我来给你算算账",
        "buildup_dialogue": "我点外卖的逻辑是这样的：先看评分，评分不行看图片，图片不行看起送价，起送价不行就换一家——永远在凑单。",
        "points": [
            "起送价 25，配送费 6，我加了一份 4 块钱的咸菜",
            "配送超时 5 分钟，骑手打电话让我别投诉",
            "我打开餐盒发现汤洒了一半，另一半在袋子里自由泳",
        ],
        "reveal": "所以不是我想做饭，是外卖让我以为我活着！",
        "close": "别人笑我太将就，我笑他人太讲究——不，我不是点外卖，我是当代神农氏，替大家以身试毒。",
    },
    "程序员": {
        "hook": "我们程序员有个不成文的规矩：能跑就行，能重启就重启，重启不行就——重启电脑。",
        "transition": "我来给你算算账",
        "buildup_dialogue": "产品经理的需求是这样的：'就改一点点'，'很简单的'，'应该很快的'——这三个词在我们行业是死亡三连。",
        "points": [
            "需求文档改了 18 版",
            "上线后用户反馈了 30 个 bug",
            "老板说'你看看别人家的 APP'——别人家的是 200 人团队做的，我一个人",
        ],
        "reveal": "所以不是程序有 bug，是这个世界的需求本身就是个 bug！",
        "close": "别人笑我秃头，我笑他人不懂——不，我不是程序员，我是在用头发换代码。",
    },
    "考试": {
        "hook": "考试最神奇的是，题目你都认识，放在一起就不认识了。",
        "transition": "我来给你算算账",
        "buildup_dialogue": "我复习了三周，考试三小时——前面一小时在挣扎，后面两小时在和自己的灵魂对话。",
        "points": [
            "选择题全靠排除法",
            "填空题全靠记忆法",
            "论述题全靠写字法——写到收卷铃响的那一刻",
        ],
        "reveal": "所以不是我不努力，是出题老师和我不在同一个宇宙！",
        "close": "别人笑我太慌张，我笑他人太优秀——不，我不是来考试的，我是来表演心理素质。",
    },
    "A股": {
        "hook": "今天A股高开！满屏红彤彤的，心脏砰砰跳！",
        "transition": "完蛋了",
        "buildup_dialogue": "我就冲进去了...满仓...对，我就是那个接盘的。",
        "points": [
            "高开一个点你觉得是机会",
            "高开两个点你觉得是命运",
            "高开三个点你直接all in！然后一根大阴线从天灵盖劈到脚后跟",
        ],
        "reveal": "高开诱多翻译过来就是——欢迎来到A股，请排队站岗。",
        "close": "明天它还会再高开一次！这次我一定不买...",
    },
    "炒股": {
        "hook": "今天A股高开！满屏红彤彤的，心脏砰砰跳！",
        "transition": "完蛋了",
        "buildup_dialogue": "我就冲进去了...满仓...对，我就是那个接盘的。",
        "points": [
            "高开一个点你觉得是机会",
            "高开两个点你觉得是命运",
            "高开三个点你直接all in！然后一根大阴线从天灵盖劈到脚后跟",
        ],
        "reveal": "高开诱多翻译过来就是——欢迎来到A股，请排队站岗。",
        "close": "明天它还会再高开一次！这次我一定不买...",
    },
}


def find_topic_template(topic: str):
    """根据用户输入的主题查找最匹配的模板"""
    for key, template in TOPIC_TEMPLATES.items():
        if key in topic:
            return key, template
    return None, None


def _fill_segment(template: dict, fields: dict) -> str:
    """根据模板与字段填充一个时间段（占位符以 __KEY__ 形式定义）"""
    action = template["action_template"]
    for k, v in fields.items():
        action = action.replace("__" + k.upper() + "__", v or "")
    return (
        f'{template["time"]} 镜头：{template["camera"]} | '
        f'{template["rhythm"]} | {action} | '
        f'语气：{template["tone"]} | 画面：{template["scene"]}'
    )


def build_prompt_from_template(topic: str, character: str = "演员") -> str:
    """从预设模板构建提示词"""
    matched_key, template = find_topic_template(topic)
    if not template:
        return None

    segments = []
    # 段 1 - 开篇钩子
    segments.append(_fill_segment(SEGMENT_TEMPLATES[0], {
        "emoji": "我忍你很久了",
        "expression": "嫌弃",
        "opening": "撅着",
        "dialogue": template["hook"],
    }))
    # 段 2 - 过渡铺垫
    segments.append(_fill_segment(SEGMENT_TEMPLATES[1], {
        "transition": template["transition"],
        "dialogue": template["buildup_dialogue"],
    }))
    # 段 3 - 包袱核心
    segments.append(_fill_segment(SEGMENT_TEMPLATES[2], {
        "point1": template["points"][0] if len(template["points"]) > 0 else "",
        "point2": template["points"][1] if len(template["points"]) > 1 else "",
        "point3": template["points"][2] if len(template["points"]) > 2 else "",
    }))
    # 段 4 - 包袱释放
    segments.append(_fill_segment(SEGMENT_TEMPLATES[3], {
        "dialogue": template["reveal"],
    }))
    # 段 5 - 自信收尾
    segments.append(_fill_segment(SEGMENT_TEMPLATES[4], {
        "dialogue": template["close"],
    }))

    return "\n\n".join(segments)


def build_skeleton_prompt(topic: str, character: str = "演员") -> str:
    """构建骨架提示词（未匹配到预设主题时使用）"""
    segments = []
    for seg in SEGMENT_TEMPLATES:
        # 使用 __KEY__ 占位符替换
        action = seg["action_template"]
        if "__POINT1__" in action:
            action = action.replace("__POINT1__", f"【关于「{topic}」的第一点对比】")
            action = action.replace("__POINT2__", f"【关于「{topic}」的第二点对比】")
            action = action.replace("__POINT3__", f"【关于「{topic}」的第三点对比】")
            action = action.replace("__DIALOGUE__", "")
        else:
            action = action.replace(
                "__DIALOGUE__",
                f"【这里填入关于「{topic}」的{seg['rhythm']}台词】"
            )
        # 清空其他占位符
        for placeholder in ["__EMOJI__", "__EXPRESSION__", "__OPENING__", "__TRANSITION__"]:
            action = action.replace(placeholder, "")
        segments.append(
            f'{seg["time"]} 镜头：{seg["camera"]} | '
            f'{seg["rhythm"]} | {action} | '
            f'语气：{seg["tone"]} | 画面：{seg["scene"]}'
        )
    return "\n\n".join(segments)


def main():
    parser = argparse.ArgumentParser(description="脱口秀提示词生成器")
    parser.add_argument("topic", help="脱口秀主题，例如：吐槽加班文化")
    parser.add_argument(
        "--character",
        default="一位身穿黑色礼服的年轻女性脱口秀演员",
        help="角色描述",
    )
    parser.add_argument(
        "--output",
        help="输出文件路径（默认打印到 stdout）",
    )
    parser.add_argument(
        "--skeleton",
        action="store_true",
        help="强制生成骨架提示词（仅含结构，不含具体段子）",
    )
    args = parser.parse_args()

    if args.skeleton:
        prompt = build_skeleton_prompt(args.topic, args.character)
        print("⚠️  骨架提示词模式（未匹配到预设主题，需要你手动填充台词）", file=sys.stderr)
    else:
        prompt = build_prompt_from_template(args.topic, args.character)
        if prompt is None:
            print(f"⚠️  未匹配到「{args.topic}」的预设主题，使用骨架提示词", file=sys.stderr)
            prompt = build_skeleton_prompt(args.topic, args.character)
        else:
            matched_key, _ = find_topic_template(args.topic)
            print(f"✅ 匹配到预设主题：{matched_key}", file=sys.stderr)

    if args.output:
        Path(args.output).write_text(prompt, encoding="utf-8")
        print(f"✅ 提示词已写入：{args.output}")
    else:
        print("\n" + "=" * 60)
        print("脱口秀提示词")
        print("=" * 60 + "\n")
        print(prompt)
        print("\n" + "=" * 60)
        print(f"角色：{args.character}")
        print("=" * 60)


if __name__ == "__main__":
    main()