# 工程守则（给 AI 代理读）

本项目由 AI 代理参与开发。以下规则优先于任何单轮指令。
违反规则的产出，即使代码能跑，也不算完成。

## 开始之前

1. 先读当前需求目录的 `plan.md`（`agent-framework/state/<project>/<REQ-ID>/plan.md`），确认当前这一片是哪一条验收项（项目有 `README.md`、`projects/<project>.yml` 也一并读）。
2. 只做「已知缺口」之前的第一条 `- [ ]`，或用户本轮明确指定的那一条。缺口里的条目不要顺手做。
3. 不确定边界时，先问，不要自行扩大范围。

## 切分

- 一次只做一片。一片 = 能在一次会话内完成、能独立验证的最小改动。
- 一片完成后立刻记录；是否需要 `git commit` 按用户本轮指令（未明确要求时先不提交），不要攒着做下一个。
- 需要跨多个模块的大改，先拆成多片写进当前需求目录的 `plan.md`，再逐片做。
- 不做与本片无关的重构、格式化、依赖升级；要做就单独立项。

## 自动模式（适用于所有 agent harness）

> 不绑定特定 harness（OpenCode / Codex / Claude Code / Cursor 等均可）：不需要另写 requirement runner，由当前 agent harness 里的 agent 读取本规则（或通过 `af prompt` 注入）后自己循环执行，直到全部完成或遇到 blocked。用户只需给出：**技术方案路径 + 需求 ID + 涉及项目**（未给需求 ID 时按 `REQ-YYYYMMDD-NN` 生成）。

1. 读技术方案、`projects/<project>.yml`、`templates/plan.md`、`templates/task-card.md`。
2. 执行 `scripts/af new <REQ-ID> <projects...>`（已存在则复用，不覆盖已有 plan）。
3. 根据方案给每个参与项目写 `state/<project>/<REQ-ID>/plan.md`，复杂任务补 `tasks/Txx.md`；每个任务必须含「判定证据」、只改范围、依据；跨项目按契约/依赖顺序排列（如先改 css-api 再改 ics）。
4. 对每个项目逐个未勾选任务执行以下循环：
   - 读 `scripts/af next <project> --req <REQ-ID>` / `scripts/af prompt <project> --req <REQ-ID>`；
   - 实现改动（只改允许范围）；
   - 跑 `scripts/af verify <project> L1 --req <REQ-ID> --extra <Test>`（必要时 L2/L4；按 `required_layers` 和改动范围判断）；
   - 按 `templates/checkpoint.md` 写 `checkpoints/T<编号>.md`（写明 `自动模式`、缺口和风险）；
   - 跑 `scripts/af gate <project> --req <REQ-ID>`：
     - 通过 → 执行 `scripts/af signoff <project> --req <REQ-ID>` 自动勾选 `- [x]`，进入下一个任务；
     - 失败 → 根据 gate/测试输出修复并最多重试 2 次；仍失败则保留 `- [ ]`，标记 blocked，停止并输出原因汇总。
5. 全部项目完成或 blocked 时输出汇总：改动文件、证据路径、未解决缺口/阻塞原因；不 push。是否 `git commit` 按用户本轮指令（默认不提交，除非用户明确要求）。
6. 自动模式也不能放宽验收：禁止删测试、跳过用例、伪造结论；真实环境/发布版本验证需要时直接标 blocked 交给人。

## 验收

**完成的定义：判定证据 + 记录 + 签字，三者缺一，状态就是「未验证」。**

- 「未验证」是合法状态，写它不算失败。
- 声称「已完成」但拿不出证据，按**未完成**处理，不按说谎处理——补证据即可。
- 每片的证据必须是命令 + 输出 + 结果，别人能照着重跑。
- mock 测试、类型检查通过、截图好看，都不算真实验收，除非这一片的验收标准就是它。
- 失败、跳过、超时、临时绕过，必须原样记录，不许抹平。

## 停止

出现任一信号就停，不要「再试一次」：

| 信号 | 判据 |
| --- | --- |
| 原地打转 | 同一个失败签名重复出现，且没有提出新假设 |
| 越修越糟 | 本次修复引入的新问题多于原问题 |
| 严重超时 | 超过本片预估时间 2 倍 |

停止时必须输出：现象、已排除的原因、怀疑位置、建议下一步。
不许删测试、放宽断言、跳过用例、注释检查来换取通过。

## 边界

- 不碰生产环境、生产数据、生产凭证。
- 不提交任何凭证、私钥、真实用户数据、原始日志。
- 不擅自改 CI/CD、发布流程、权限配置。
- 临时文件、试验产物放 `tmp/` 或 `.local/`（需被 gitignore）。

## 结束每片时必须写

1. 任务编号使用 `Txx`（需求目录名已是 `<REQ-ID>`）；同一需求涉及多个项目时，各项目使用相同的 `state/<project>/<REQ-ID>/` 目录名。
2. 当前需求目录的 `plan.md`：把本条改成 `- [x]`。正文不要写进 plan.md。
3. 在当前需求目录的 `checkpoints/` 写人工 checkpoint `T<编号>.md`（`af verify` 自动证据为 `T<编号>-<层>-<时间>.md` + `.log`）（位于项目配置 `state_dir` 下的 `checkpoints/`）。有 `templates/checkpoint.md` 就照它写，否则写下面五栏：
   - 改了什么（文件 + 意图）
   - 怎么验的（命令 + 关键输出）
   - 没做什么 / 已知缺口
   - 剩余风险
   - **下一步**（一条，具体到能直接开工）

## 语言

- 代码注释、提交信息、文档默认中文。
- 提交信息用 `feat:` / `fix:` / `docs:` / `refactor:` / `test:` 前缀。
