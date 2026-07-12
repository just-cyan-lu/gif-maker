# animate-gif-meme

版本：`1.0.0`

把一张角色图片扩展为动作连贯、主体稳定的 GIF 表情包动画。用户只需提供原图、动作描述和帧数，AI Agent 会规划动作节奏，生成连续帧，并输出 N 宫格、单帧图片和循环 GIF。

这个 Skill 特别关注以下问题：

- 锁定人物锚点，减少头部、躯干和画面的漂移与抖动；
- 按动作逻辑生成关键姿势和中间帧，避免机械地逐句匹配提示词；
- 将星星、火焰、子弹等特效与人物分层处理；
- 限制每帧内容在自己的宫格内，避免跨格污染；
- 对手指、四肢、脸部、动作连续性和循环衔接进行检查。

## 目录结构

```text
animate-gif-meme/
├── SKILL.md
├── LICENSE
├── VERSION
├── agents/
├── examples/
├── references/
└── scripts/
```

`SKILL.md` 是入口文件。请复制整个 `animate-gif-meme` 文件夹，不要只复制 `SKILL.md`，因为运行流程还会用到 `references/` 和 `scripts/`。

## 安装

### Codex

个人安装，对所有项目生效：

```bash
mkdir -p ~/.codex/skills
cp -R animate-gif-meme ~/.codex/skills/animate-gif-meme
```

如果目标目录已经存在，请先自行备份或删除旧版本，再复制新版本。安装后重新启动 Codex，以便稳定发现新 Skill。

### Claude Code

个人安装，对所有项目生效：

```bash
mkdir -p ~/.claude/skills
cp -R animate-gif-meme ~/.claude/skills/animate-gif-meme
```

只在某个项目中使用：

```bash
mkdir -p /path/to/project/.claude/skills
cp -R animate-gif-meme /path/to/project/.claude/skills/animate-gif-meme
```

注意：不是直接放进 `~/.claude/` 根目录，而是放到 `~/.claude/skills/animate-gif-meme/`。如果 `~/.claude/skills/` 是本次会话中新建的顶层目录，重启一次 Claude Code。

## 从 GitHub 安装

这个文件夹可以直接作为一个独立 GitHub 仓库发布，仓库根目录就是当前目录，不需要再套一层文件夹：

```text
GitHub repository root
├── SKILL.md
├── README.md
├── LICENSE
├── VERSION
├── agents/
├── examples/
├── references/
└── scripts/
```

使用者可以克隆后复制：

```bash
git clone https://github.com/OWNER/animate-gif-meme.git
cp -R animate-gif-meme ~/.codex/skills/animate-gif-meme
```

Claude Code 用户把最后一条命令中的目标目录改成 `~/.claude/skills/animate-gif-meme`。

建议发布 Git tag 和 GitHub Release：

```bash
git tag v1.0.0
git push origin v1.0.0
```

## 使用方法

在支持 Agent Skills 的 AI Agent 终端中，附上图片并直接描述需求，不需要自己运行 Python 脚本。

最小输入包括：

- 一张 PNG、JPEG 或 WebP 图片；
- 想要发生的动作；
- 帧数。

如果没有特别说明，Skill 会优先生成循环动画，并自动选择接近正方形的 N 宫格布局。最后一行不足时靠左排列，未使用宫格保持透明。

## 示例提示词

```text
用这张图做一个 GIF 表情包。动作：抬手比枪，手臂向前打出，出现星星特效，略带后坐力，然后自然回弹。9 帧。人物位置和大小必须稳定，输出 N 宫格、单帧和循环 GIF。
```

```text
把这只角色做成开心挥手的循环表情：先抬起前臂，连续挥手两次，再回到初始姿势。8 帧。身体和脚底不要移动，手掌和手指要自然，动作不要突然跳变。
```

```text
基于这张头像生成一个惊讶后恢复平静的表情动画，共 7 帧。主要变化是眼睛、眉毛和嘴型，头部轮廓、发型和肩膀位置保持不变。最后一帧要能自然接回第一帧。
```

## 示例输出

`examples/finger-gun/` 收录了 1.0.0 的完整示例：

- `input.png`：输入角色图；
- `sprite-sheet.png`：9 帧 N 宫格；
- `animation.gif`：循环动画；
- `prompt.txt`：对应的自然语言需求。

![比枪动作 N 宫格](examples/finger-gun/sprite-sheet.png)

![比枪动作 GIF](examples/finger-gun/animation.gif)

## 许可

本项目采用 [MIT License](LICENSE)。示例素材随本仓库用于演示和测试；将 Skill 用于其他图片时，使用者仍需自行确认输入素材和生成结果的使用权。
