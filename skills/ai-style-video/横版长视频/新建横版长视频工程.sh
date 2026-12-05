#!/usr/bin/env bash
# 建一个横版长视频工程：目录 + 渲染器骨架 + 示例场景表。
# 用法：bash 新建横版长视频工程.sh <选题名> [目标父目录]
set -euo pipefail

NAME="${1:?用法: bash 新建横版长视频工程.sh <选题名> [目标父目录]}"
ROOT="${2:-$PWD}"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TPL_DIR="$SKILL_DIR/横版长视频"
DIR="$ROOT/$NAME"

if [ -e "$DIR" ]; then
  echo "目录已存在：$DIR" >&2
  exit 1
fi

mkdir -p "$DIR/素材" "$DIR/剪辑过程" "$DIR/发布包" \
         "$DIR/剪辑过程/mograph-task-01/assets" \
         "$DIR/剪辑过程/mograph-task-01/src" \
         "$DIR/剪辑过程/mograph-task-01/输出/校验帧"

WORK="$DIR/剪辑过程/mograph-task-01"
cp "$TPL_DIR/render_longform.py" "$WORK/src/render_longform.py"
cp "$TPL_DIR/scenes.example.json" "$WORK/scenes.json"

cat > "$DIR/选题说明.md" <<'EOF'
# 选题说明

- 分类：晚枫AI动画 · 分类 2（横版长视频，不露脸）
- 画幅：16:9 / 1920×1080 / 30fps
- 声音：复用原声（是否删减：待确认；是否响度归一：默认不做）
- 字幕：待定（有无现成 SRT / 是否需要重定时）
- 封面：横版一套（其他套数待确认）

## 素材落点

- 原片 / 底片：`剪辑过程/`
- 重定时字幕与 cues：`剪辑过程/`
- 工程：`剪辑过程/mograph-task-*/`
- 发布：`发布包/`
EOF

echo "工程已建立：$DIR"
echo "下一步："
echo "  1. 把原片与字幕放进 $DIR/剪辑过程/，完成授权后删减并重定时"
echo "  2. 改 $WORK/scenes.json（按字幕逐句分场，首尾相接）"
echo "  3. cd \"$WORK\" && python3 src/render_longform.py plan"
echo "  4. python3 src/render_longform.py stills 0.3,5.0,12.0   # 先读图"
echo "  5. python3 src/render_longform.py full"
echo "  6. python3 src/render_longform.py audit 输出/成片.mp4"
