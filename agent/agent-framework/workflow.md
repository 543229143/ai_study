# 一轮的完整时序

每片活都走这条线，不跳步。中断后从"读 plan + 上一条 checkpoint"恢复。

```
定向 → 选片 → 实现 → 验证 → 记录 → 闸门（人）→ 下一片
```

## 0. 定向（人）

- `scripts/af list` / `scripts/af next <project> --req <REQ-ID>`：看还剩哪些 `- [ ]`
- 读上一条 checkpoint 的"下一步"
- 决定这一片做哪条（plan 里第一条，或临时插入）

产物：一句话说明本轮目标。不写就别开工。

## 1. 选片（人 + agent）

- 从 `state/<project>/<REQ-ID>/plan.md` 取一条，按 `templates/task-card.md` 写任务卡到 `tasks/T<编号>.md`（半天以上的片才需要；1 小时内的片 plan 里那一行就是卡）。
- 确认三件事：
  - 目标能用一句话说清
  - 完成判定是**可执行的命令或可观察的现象**
  - 边界明确（哪些文件/模块不许碰，见 `projects/<project>.yml`）

**起草可以交给 agent，拍板必须是人。** 尤其「完成判定」和「禁止碰」两栏——验收标准不能由被验收方单方面定义。

**写不出完成判定的，退回重切，不要开工。**

## 2. 实现（agent）

- 用 `scripts/af prompt <project> [--req <REQ-ID>]` 生成完整上下文（规则 + 配置 + profile + plan + 任务卡）给 agent
- 若项目配置 `skills.dev`（如 `backend-service-feature-development`），开发阶段按该 skill 流程/约束执行（文档解析/预检/分支/dev SQL/Nacos/代码与测试源码），框架负责 plan/任务状态与验收证据
- 只改任务卡允许的范围；小步提交
- 遇到与任务卡冲突的现实：停下来报告，不改任务卡自说自话

产物：代码 + 提交。

## 3. 验证（agent 跑，人看结论）

写 plan 后先跑 `scripts/af lint <project> --req <REQ-ID>` 校验条目字段；若项目配置了 `skills.test`（如 `backend-service-autotest`），按该 skill 规则执行测试后用 `af record <project> <层> --req <REQ-ID> --cmd ... --log ... --exit-code ... --source <skill>` 导入证据；否则统一 CLI 执行验收，证据自动落盘到 `state/<project>/<REQ-ID>/checkpoints/`：

```bash
scripts/af verify <project> <层> --req <REQ-ID> --extra <TestClass/文件>
```

| 层级 | 例子 |
| --- | --- |
| L1 单元 | 改哪个类跑哪个测试 |
| L2 集成/模块 | 碰接口/DB/序列化时跑 |
| L4 全量回归 | 合并前跑（注意 known_baseline） |
| L5 人工 | 页面点一遍 / 看一次日志 |

测试通过必须看真实执行数量：`Tests run: 0` / `No tests found` 不算通过；多个 `@SpringBootTest` 逐类执行（`isolate_extra: true` + `--extra A,B`）；Facade/Controller/API 契约改动不能只靠 Mockito 单测，具体规则见 `AGENTS.md` 的「测试与集成验证」。

证据必须匹配层级：L1/L2 的本地测试或 mock 不能替代真实发布、外部依赖联调或面向用户的验收；没有环境/权限时在 checkpoint 标 `未验证`/`blocked`，不要用单测或构建成功冒充。设计/计划文档只描述目标，不能作为"已实现"的证据。

## 4. 记录（agent）

- 按 `templates/checkpoint.md` 写人工检查点到 `state/<project>/<REQ-ID>/checkpoints/T<编号>.md`：改了什么、怎么验的、验证边界、没做什么、风险、下一步；自动模式无法完成时用 `af block ... --reason ...` 落 blocked；
- 更新同目录 `plan.md`：`- [ ]` → `- [x]`（等人工签字后或按约定）；
- 产物：checkpoint + plan 更新 + 提交。

全部任务完成后执行 `scripts/af converge <project> --req <REQ-ID>`：对照「验收标准（AC）」逐条检查任务/通过证据/人工 checkpoint、未决问题和已知缺口；有 Gap 就补任务/修复，全部 `Converged` 才能进入最终评审。

## 5. 闸门（人）

先跑 `scripts/af gate <project...> --req <REQ-ID>` 看自动检查，再由人确认四件事：

1. 证据是否对得上任务卡的完成判定
2. 有没有偷偷放宽验收
3. 有没有超范围改动（`git diff --stat` 对一眼）
4. 剩余风险是否可以接受

结论只有三种：**通过**、**退回重做**、**降级为部分通过并记录缺口**。

**不签字不进下一片。** 这是整套框架唯一的强制点。

## 6. 下一片

- 通过 → 回到第 0 步
- 退回 → 同一条重做，不许换题
- 降级 → 缺口写进 plan 的「已知缺口」或新任务

---

## 中断恢复

1. 项目仓库 `git log --oneline -5` 看最后做了什么
2. 读 `state/<project>/<REQ-ID>/checkpoints/` 最新 checkpoint 的"下一步"
3. `scripts/af next <project> --req <REQ-ID>` 看待办
4. 确认工作区干净（`git status`），然后开工

只要这三样在，就不需要"回忆上次聊到哪"。

## 自动模式（任意 agent harness，不绑定 OpenCode）

用户给出技术方案 + REQ-ID + 项目后，当前 agent（OpenCode / Codex / Claude Code / Cursor 等，只要能读写文件并执行命令）按 `AGENTS.md` 的「自动模式」自行循环：生成 plan/任务卡 → 逐任务实现 → `af verify` → checkpoint → `af gate` → `af signoff`。不需要额外 runner；失败重试上限 2 次，仍失败标 blocked 停止；不 push，是否 commit 按用户指令。

## 什么时候可以开循环

`scripts/loop.sh` 需要同时满足：

- 手动跑过至少 3 片，节奏顺
- 每片的验证命令是确定的、秒级到分钟级
- 项目仓库干净、有测试、分支不是 main
- 有人定期看结果

```bash
PROJECT=<project> REQ=REQ-YYYYMMDD-NN AGENT_CMD="<你的 agent CLI>" scripts/loop.sh
```

否则就手动推。**循环放大的是流程质量，不是模型能力。**
