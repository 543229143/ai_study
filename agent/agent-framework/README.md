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
| `profiles/<profile>.md` | 技术栈规则（如 `java-spring`、`node-vue`），`af prompt` 按 `projects/*.yml` 的 `profile` 自动注入 |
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
    └── <REQ-ID>/              # 如 REQ-YYYYMMDD-NN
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
scripts/af new REQ-YYYYMMDD-NN <project-a> <project-b>           # 创建需求目录（从 templates/plan.md 复制）
scripts/af doctor <project-a> <project-b>                        # 预检路径/状态/命令/JDK
scripts/af next <project> --req REQ-YYYYMMDD-NN        # 当前任务
scripts/af prompt <project-a> <project-b> --req REQ-YYYYMMDD-NN  # 生成给 AI 的提示词
scripts/af verify <project> L1 --req REQ-... --extra <TestClass>
scripts/af gate <project-a> <project-b> --req REQ-YYYYMMDD-NN    # 门禁：证据通过 + 未触碰禁止路径
scripts/af req REQ-YYYYMMDD-NN                   # 跨项目查看任务/任务卡/证据
scripts/af signoff <project-a> <project-b> --req REQ-YYYYMMDD-NN # 自动模式：gate 通过后勾选 - [x]（部分通过需 --allow-partial）
scripts/af lint <project> --req REQ-YYYYMMDD-NN        # 校验任务条目的判定证据/只改/依据
scripts/af block <project> --req REQ-YYYYMMDD-NN --reason "等待 SIT 环境"
scripts/af record <project> L2 --req REQ-... --cmd "<autotest 实际命令>" --log <日志文件> --exit-code 0 --source backend-service-autotest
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

## 验收标准 AC 与 converge

- `plan.md` 顶部写「## 验收标准（AC）」（`- **AC1** ...`），每条任务关联 AC（`满足：AC1`）；`## 假设与未决问题` 未勾选的 `- [ ]` 会阻塞 gate；
- `af lint` 校验 AC 存在、任务关联 AC、任务字段完整；`af converge` 输出每个 AC 是否被已勾选任务+通过证据覆盖，并汇总未决问题/已知缺口，全部覆盖才 `Converged`。

## Profile 与集成测试

- `projects/<project>.yml` 的 `profile` 指向 `profiles/<profile>.md`；`af prompt` 自动按 profile 加载技术栈规则（`java-spring`、`node-vue`）。全局 `AGENTS.md` 只保留通用原则，不再混入 Spring 细节；
- Spring 项目的测试类型/逐类执行/argLine/禁止绕过细节见 `profiles/java-spring.md`；`isolate_extra: true` 时 `af verify ... --extra A,B` 自动逐类执行；
- 0 个测试（`Tests run: 0` / `No tests found`）按失败处理；`af verify`/`af record` 自动检测；
- `commit.mode: manual | per_task | end`（`af signoff` 时 `per_task` 会提交本次任务改动，默认 `manual` 不自动提交）；
- `af clean [--days 30] [--dry-run]` 清理过期自动证据（保留人工 checkpoint）。

## 测试 skill 接入与部署边界

- 后端项目可在 `projects/<project>.yml` 配：
  ```yaml
  skills:
    test: backend-service-autotest
  ```
  `af prompt` 会把该配置带入提示词；自动模式执行测试时按该 skill 的规则/命令执行，再用 `af record <project> <层> --req <REQ-ID> --cmd "..." --log <输出文件> --exit-code <码> --source backend-service-autotest` 把真实命令/日志/结论写入同一份 checkpoints 证据，之后照常 `af gate`/`af signoff`。
- 未配置 `skills.test` 时用 `af verify` 跑 `projects/<project>.yml` 的 commands。
- 自动模式只负责需求拆解、代码/测试源码生成、测试证据导入与 `af gate` 验收；**不接入自动部署 skill（autodeploy）**，部署、发版、ETTI、SIT 同步不在自动闭环内，需要时标 blocked 交给人；
- 项目已有的开发流程/规则可作为 agent 开发阶段参考，但工程证据统一由 `af verify`/`af gate` 产出。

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
