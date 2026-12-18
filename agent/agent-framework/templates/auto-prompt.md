# 自动模式提示词模板（通用 agent harness）

把下面几行贴给任意 agent 会话（OpenCode / Codex / Claude Code / Cursor 等，替换尖括号内容）即可，不需要另写 runner：

```text
按 /Users/zhaoxin/code/ai/ai_study/agent/agent-framework/AGENTS.md 的「自动模式」执行：
技术方案：<方案文档绝对路径或仓库相对路径>
需求 ID：<REQ-YYYYMMDD-NN，如 REQ-20261219-01>
涉及项目：<project1> <project2>
是否 commit：否（默认不提交，不 push）
```

要求：
- 当前会话需要能读到上述 `AGENTS.md`（绝对路径已在提示里给出）；若 harness 不能读框架目录，可在提示词前附上 `scripts/af prompt <project> --req <REQ-ID>` 的输出；
- harness 权限需允许写文件 + 执行命令（`af`、mvn/npm 等）；
- 若方案涉及跨项目契约，先改 api/契约再改消费端，并在两个项目都 `af verify`；
- 自动模式结束时必须输出：改动摘要、证据路径、blocked/未完成项。
