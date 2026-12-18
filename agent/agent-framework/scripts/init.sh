#!/usr/bin/env bash
# 框架已改为集中管理：不再向项目目录复制任何文件。
# 请使用统一 CLI：scripts/af
set -euo pipefail
cat <<'EOF'
init.sh 已废弃：agent-framework 现在集中管理，不会向项目目录写入文件。

新建需求目录：
  scripts/af new REQ-YYYYMMDD-NN <project...>

查看配置/状态：
  scripts/af list
  scripts/af doctor <project...>
EOF
