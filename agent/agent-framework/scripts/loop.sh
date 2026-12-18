#!/usr/bin/env bash
# 可选的无值守循环（适配集中需求目录）。
#
# 用法：
#   PROJECT=<project> REQ=REQ-YYYYMMDD-NN AGENT_CMD="<你的 agent CLI>" ./scripts/loop.sh
#
# 前置：
#   - 项目配置存在且需求目录 state/<PROJECT>/<REQ>/plan.md 存在
#   - 项目仓库在功能分支、工作区干净
#   - 轮次日志写在本脚本目录 tmp/loop/
#
# 进展 = 本轮结束后 plan「已知缺口」之前的未勾选项变少，且 af gate 通过。
# 退出码：0 待办清空；1 前置失败；2 熔断；3 达到最大轮数；4 工作区脏/gate 未过

set -euo pipefail

FRAMEWORK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
AF="$FRAMEWORK_DIR/scripts/af"
PROJECT="${PROJECT:-}"
REQ="${REQ:-}"
AGENT_CMD="${AGENT_CMD:-}"
MAX="${MAX:-5}"
STALL="${STALL:-2}"

die() { echo "[loop] $*" >&2; exit 1; }

posint() {
  case "$2" in ''|*[!0-9]*) die "$1 必须是正整数，收到: ${2:-空}" ;; esac
  [ "$2" -ge 1 ] || die "$1 必须 >= 1"
}
posint MAX "$MAX"
posint STALL "$STALL"

[ -n "$PROJECT" ] || die "缺少 PROJECT 环境变量（如 PROJECT=<project>）"
[ -n "$REQ" ] || die "缺少 REQ 环境变量（如 REQ=REQ-YYYYMMDD-NN）"
[ -n "$AGENT_CMD" ] || die "缺少 AGENT_CMD 环境变量（填任意支持 stdin prompt 的 agent CLI）"

PLAN="$FRAMEWORK_DIR/state/$PROJECT/$REQ/plan.md"
[ -f "$PLAN" ] || die "缺少 plan: $PLAN（先用 af new 创建）"
[ -f "$FRAMEWORK_DIR/AGENTS.md" ] || die "缺少 AGENTS.md"

PROJ_ROOT="$(python3 -c '
import sys, yaml
fw, proj = sys.argv[1], sys.argv[2]
cfg = yaml.safe_load(open(fw + "/projects/" + proj + ".yml", encoding="utf-8")) or {}
print(cfg.get("git_root") or cfg.get("path") or "")
' "$FRAMEWORK_DIR" "$PROJECT")"
[ -d "$PROJ_ROOT" ] || die "无法解析项目目录，请先运行: $AF doctor $PROJECT"
cd "$PROJ_ROOT"

branch="$(git rev-parse --abbrev-ref HEAD)"
case "$branch" in main|master) die "拒绝在 $branch 上循环，请先切功能分支" ;; esac
[ -z "$(git status --porcelain)" ] || die "项目工作区不干净，先提交或 stash"

if ! grep -q '^## 已知缺口' "$PLAN"; then
  die "plan.md 缺少标题「## 已知缺口」"
fi

remaining() {
  awk '/^## 已知缺口/ { exit } /^- \[ \]/ { c++ } END { print c + 0 }' "$PLAN"
}

left="$(remaining)"
[ "$left" -gt 0 ] || { echo "[loop] 没有可执行待办（已知缺口不计），无需运行"; exit 0; }

mkdir -p "$FRAMEWORK_DIR/tmp/loop"
stalled=0

for i in $(seq 1 "$MAX"); do
  left="$(remaining)"
  if [ "$left" -eq 0 ]; then echo "[loop] 可执行待办已清空，退出"; exit 0; fi

  echo "[loop] 项目=$PROJECT 需求=$REQ 分支=$branch 待办=$left 最大轮数=$MAX 熔断=$STALL"
  log="$FRAMEWORK_DIR/tmp/loop/$PROJECT-$REQ-round-$i.log"
  prompt_file="$FRAMEWORK_DIR/tmp/loop/$PROJECT-$REQ-prompt.md"
  "$AF" prompt "$PROJECT" --req "$REQ" > "$prompt_file"

  set +e
  # shellcheck disable=SC2086
  $AGENT_CMD < "$prompt_file" 2>&1 | tee "$log"
  rc=${PIPESTATUS[0]}
  set -e
  if [ "$rc" -ne 0 ]; then echo "[loop] agent 退出码 $rc，输出见 $log"; fi

  if [ -n "$(git status --porcelain)" ]; then
    echo "[loop] 本轮有未提交改动，停止。先提交或还原，再决定要不要续跑。" >&2
    git status --porcelain >&2
    exit 4
  fi

  if ! "$AF" gate "$PROJECT" --req "$REQ" >/dev/null 2>&1; then
    echo "[loop] af gate 未通过，停止；请检查证据/范围：" >&2
    "$AF" gate "$PROJECT" --req "$REQ" >&2 || true
    exit 4
  fi

  now="$(remaining)"
  if [ "$now" -lt "$left" ]; then
    stalled=0
    echo "[loop] 本轮待办 $left → ${now}，最近提交 $(git log -1 --format='%h %s')"
  else
    stalled=$((stalled + 1))
    echo "[loop] 本轮待办没减少（仍为 ${now}，连续 $stalled 次）"
  fi
  if [ "$stalled" -ge "$STALL" ]; then
    echo "[loop] 连续 $STALL 轮待办没减少，熔断。请看 plan 和最后一条 checkpoint" >&2
    exit 2
  fi
done

echo "[loop] 达到最大轮数 ${MAX}，停止（未 push）" >&2
exit 3
