# 三闸法（SEG）· 集中管理版

一套让 AI 编码代理**长期、稳定、可审计**地改代码的框架：**规则**（`AGENTS.md`）、**需求计划**（`state/<project>/<REQ-ID>/plan.md`）、**证据**（`checkpoints/`），加一个统一 CLI `scripts/af`。

> 框架、项目配置、状态都集中在本目录，**不在各项目仓库里放任何框架文件**。
> 每片活都要能切、能验、能签字。

## 目录

| 路径 | 用途 |
| --- | --- |
| `AGENTS.md` | 给 AI 代理的通用守则（所有项目共用） |
| `projects/<project>.yml` | 项目差异：路径、JDK、验收命令、禁止/敏感路径、已知基线 |
| `state/<project>/<REQ-ID>/` | 需求级状态：`plan.md`、`tasks/`、`checkpoints/` |
| `templates/plan.md` | 需求计划模板（`af new` 复制它） |
| `templates/task-card.md` / `checkpoint.md` | 任务卡与人工 checkpoint 模板 |
| `scripts/af` | 统一 CLI：list/new/next/prompt/verify/gate/req/doctor |
| `scripts/loop.sh` | 可选的无值守循环（按 PROJECT/REQ 指定） |
| `workflow.md` | 一轮的完整时序 |
| `PROMPT.md` | 循环模式下每轮喂给 agent 的提示词 |
| `failure-modes.md` | 十种典型翻车与对策 |

## 状态层级

```
state/
└── <project>/
    └── <REQ-ID>/              # 如 REQ-20261218-01
        ├── plan.md            # 该需求在该项目的任务与验收
        ├── tasks/             # 任务卡 T01.md ...
        └── checkpoints/       # T01-L1-<时间>.md/.log（af verify）+ T01.md（人工 checkpoint）
```

- 同一需求跨项目时，各项目下使用**相同的 `<REQ-ID>` 目录名**；`af req <REQ-ID>` 可跨项目汇总；
- 不同需求目录隔离，`plan.md` 不滚动复用、不互相覆盖；
- 状态不在项目 git 里；需要留档时把 checkpoint/证据摘要贴进提交说明或 PR。

## 常用命令

```bash
cd /Users/zhaoxin/code/ai/ai_study/agent/agent-framework

scripts/af list                                  # 各项目下的需求与当前任务
scripts/af new REQ-20261218-01 ics css           # 创建需求目录（从 templates/plan.md 复制）
scripts/af doctor ics css                        # 预检路径/状态/命令/JDK
scripts/af next ics --req REQ-20261218-01        # 当前任务
scripts/af prompt ics css --req REQ-20261218-01  # 生成给 AI 的提示词
scripts/af verify ics L1 --req REQ-20261218-01 --extra ReplyAppServiceRegenerateTest
scripts/af gate ics css --req REQ-20261218-01    # 门禁：证据通过 + 未触碰禁止路径
scripts/af req REQ-20261218-01                   # 跨项目查看任务/任务卡/证据
scripts/af signoff ics css --req REQ-20261218-01 # 自动模式：gate 通过后勾选 - [x]（部分通过需 --allow-partial）
scripts/af lint ics --req REQ-20261218-01        # 校验任务条目的判定证据/只改/依据
scripts/af block ics --req REQ-20261218-01 --reason "等待 SIT 环境"
python3 -m unittest discover -s tests -v         # agent-framework 自身 CLI 测试
```

`af verify` 会写 `checkpoints/T<编号>-<层>-<时间>.md`（摘要）+ `.log`（完整输出）；按项目配置的 `jdk` 自动切换 `JAVA_HOME`，命令里用 `{extra}` 接收 `--extra`。

## 一轮流程

```
定向 → 选片 → 实现 → 验证 → 记录 → 闸门（人签字）→ 下一片
```

详见 `workflow.md`。四问：证据对得上吗？跳过测试了吗？超范围了吗？下一步具体吗？

## 自动模式（任意 agent harness）

不需要单独写 runner，也不绑定 OpenCode：在任意支持读写文件 + 执行命令的 agent harness（OpenCode / Codex / Claude Code / Cursor 等）里，给出「技术方案路径 + 需求 ID + 涉及项目」，让 agent 按 `AGENTS.md` 的「自动模式」执行即可（模板见 `templates/auto-prompt.md`）。agent 会自动 `af new` → 生成 plan → 逐任务实现 → `af verify` → 写 checkpoint → `af gate` → `af signoff` 勾选，失败有重试上限与 blocked 停止。

## 真实性与安全

- 设计/计划只是目标，**测试/真实环境/部署证据**才证明已实现；不得把计划或未跑通的实现写成完成；
- 本地单测/mock 只能证明本地逻辑；涉及发布、迁移、外部依赖、跨项目联调必须有真实环境证据，没有就标 `blocked`/`未验证`；
- 授权/范围校验放在服务端/执行边界，不信任模型或文档声明；
- 同一文件/目录一个写者，不覆盖用户改动；动手前先搜代码；
- 凭证、真实用户数据、原始客户/模型日志不入 Git；证据 `.log` 分享/入库前先脱敏或截断。

## 取舍与注意

- `af gate` 已检查：必需验收层（`required_layers`，默认 L1）、证据新鲜度（改晚于证据需重跑）、人工 checkpoint 存在与否、`forbidden_paths`/`sensitive_paths` 范围；
- 仍没有 CI 门禁，测试是否跑全靠 `af verify` 留证据；证据 `.log` 为原始输出，注意不要包含凭证/真实用户敏感信息；
- `af verify` 子命令不再经过 shell，支持 `--timeout`（默认 1800s），`--extra` 仅允许安全字符。
