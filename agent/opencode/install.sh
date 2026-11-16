#!/usr/bin/env bash
# 从本目录同步到实际生效位置
#   ./install.sh          安装/覆盖
#   ./install.sh --check  只比对，不写入
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mode="${1:-}"

targets=(
  "config/agents/reviewer.md|$HOME/.config/opencode/agents/reviewer.md|644"
  "config/agents/critic.md|$HOME/.config/opencode/agents/critic.md|644"
  "config/commands/cr.md|$HOME/.config/opencode/commands/cr.md|644"
  "config/commands/xcheck.md|$HOME/.config/opencode/commands/xcheck.md|644"
)

# v1（cursor-agent 版）遗留物，安装时清理
obsolete=(
  "$HOME/.config/opencode/agents/cr.md"
  "$HOME/.local/bin/opencode-cr"
  "$HOME/.local/bin/opencode-xcheck"
)

dirty=0
for item in "${targets[@]}"; do
  IFS='|' read -r src dst perm <<<"$item"
  src="$here/$src"
  if [[ "$mode" == "--check" ]]; then
    if [[ -f "$dst" ]] && cmp -s "$src" "$dst"; then
      echo "same    $dst"
    else
      echo "differ  $dst"
      dirty=1
    fi
  else
    mkdir -p "$(dirname "$dst")"
    install -m "$perm" "$src" "$dst"
    echo "wrote   $dst"
  fi
done

for f in "${obsolete[@]}"; do
  if [[ "$mode" == "--check" ]]; then
    [[ -e "$f" ]] && { echo "leftover $f"; dirty=1; }
  else
    [[ -e "$f" ]] && { rm -f "$f"; echo "removed $f"; }
  fi
done

if [[ "$mode" == "--check" ]]; then
  [[ $dirty -eq 0 ]] || { echo; echo "有差异：跑 ./install.sh 覆盖，或先确认线上改动是否要回流到本目录。"; exit 1; }
  echo; echo "全部一致。"
else
  echo
  echo "完成。重开 opencode（或 opencode reload）后 /cr、/xcheck 生效。"
fi
