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

1. 读技术方案、`projects/<project>.yml`、`templates/plan.md`、`templates/task-card.md`。若项目配置了 `skills.dev`（如 `backend-service-feature-development`），开发阶段按其流程约束执行：技术文档解析/预检、建特性分支、仅上线前 SQL、dev Nacos、按文档生成代码与测试源码、POM/api 发布等；不得违背其硬约束（只做 dev、上线后 SQL 不执行、不跑 skill 禁止的命令、写操作按 skill 要求先确认）。测试执行仍按 `skills.test` 或 `af verify` 留证据，两者不混用。
2. 执行 `scripts/af new <REQ-ID> <projects...>`（已存在则复用，不覆盖已有 plan）。
3. 根据方案给每个参与项目写 `state/<project>/<REQ-ID>/plan.md`：先写「## 验收标准（AC）」列出可验证 AC，再写任务（每个任务必须含「判定证据」、只改范围、依据，并关联 AC，如 `满足：AC1`）；假设/未决问题写到「## 假设与未决问题」（有未决时用 `- [ ]`，解决后改 `[x]`）；复杂任务补 `tasks/Txx.md`；跨项目按契约/依赖顺序排列（如先改共享契约/公共库，再改依赖方）。写完执行 `scripts/af lint <project> --req <REQ-ID>`，不通过先修 plan 再开工。
4. 对每个项目逐个未勾选任务执行以下循环：
   - 读 `scripts/af next <project> --req <REQ-ID>` / `scripts/af prompt <project> --req <REQ-ID>`；
   - 实现改动（只改允许范围）；
   - 跑测试并落证据：若项目配置有 `skills.test`（如 `backend-service-autotest`），按该 skill 的规则/命令执行（测试源码由开发阶段生成；执行参数、本地启动、探针等以其输出为准），
     再用 `scripts/af record <project> <L1|L2|L4> --req <REQ-ID> --cmd "<实际命令>" --log <输出文件> --exit-code <码> --source <skill>` 写入证据；
     未配置 `skills.test` 时用 `scripts/af verify <project> L1 --req <REQ-ID> --extra <Test>`（必要时 L2/L4；按 `required_layers` 和改动范围判断）；
     不绕开已配置的测试 skill 自造跑法；skill 报缺测试或源码失败按失败处理，修复后重跑；
   - 按 `templates/checkpoint.md` 写 `checkpoints/T<编号>.md`（写明 `自动模式`、缺口和风险）；
   - 跑 `scripts/af gate <project> --req <REQ-ID>`：
     - 通过 → 执行 `scripts/af signoff <project> --req <REQ-ID>` 自动勾选 `- [x]`，进入下一个任务；
     - 失败 → 根据 gate/测试输出修复并最多重试 2 次；仍失败则保留 `- [ ]`，执行 `scripts/af block <project> --req <REQ-ID> --reason "<阻塞原因>"` 落盘，停止并输出原因汇总。
5. 全部任务完成后对每个项目执行 `scripts/af converge <project> --req <REQ-ID>`：必须输出 `Converged`（所有 AC 被已勾选任务+通过证据覆盖，无未决问题/未关闭已知缺口）；有 Gap 就按缺口补任务/修复并重跑，仍无法收敛则 `af block` 并停止报告。
6. 全部项目 converge 通过或 blocked 时输出汇总：改动文件、证据路径、未解决缺口/阻塞原因；不 push。`git commit` 按项目配置 `commit.mode` 与用户本轮指令：`manual` 默认不提交；`per_task` 时 `af signoff` 会自动提交本次任务改动；`end` 留到最后人工/统一提交。
7. 自动模式也不能放宽验收：禁止删测试、跳过用例、伪造结论；真实环境/发布版本验证需要时直接标 blocked 交给人。
8. 测试执行与验收统一留证据到 `checkpoints/`：项目配置了 `skills.test`（如 `backend-service-autotest`）时按其规则执行并用 `af record` 导入结果；否则用 `af verify`；最终都经 `af gate` 验收。`skills.dev`（如 `backend-service-feature-development`）负责开发阶段流程与代码/测试源码生成，其产出的测试由 `skills.test` 或 `af verify` 执行验收。自动部署/ETTI/SIT 同步等不自动做（`autodeploy` 不接入），需要时标 blocked。

## 真实性与边界

- **设计文档/计划只是目标，不是实现**：不得把计划、未合并代码或未跑通的方案说成已实现/已修复；报告只按实际证据写。
- **证据要匹配层级**：单测/mock 只证明本地逻辑；涉及发布、数据库迁移、外部依赖/下游服务/模型调用、跨项目联调或面向用户的改动，必须有对应真实环境的命令/日志/只读查询/页面证据；没有环境或权限时标 `blocked`/`未验证`，不能拿单测、mock、截图或构建成功冒充真实验收。
- **授权与校验放在执行边界**：不信任模型输出或文档声明；服务端/接口/查询层自己校验用户、项目、会话、对象归属和范围。
- **一写者原则**：同一文件/目录同一时间只允许一个写者；不覆盖用户未提交改动、既有文件或其他会话状态；动手前先搜代码，别重复造已有功能。
- **安全交付**：凭证、密钥、真实用户数据、原始客户/模型日志不入 Git；证据 `.log` 分享或贴报告前先脱敏/截断；临时产物放 ignored 的 `tmp/` 或 `.local/`。
- **改动必带测试**：新增/修改行为补针对性测试；非阻塞的小修批量处理，不为纯样式/非功能问题反复试错。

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

## 测试与集成验证（通用）

- **技术栈规则由 profile 注入**：每个项目 `projects/<project>.yml` 的 `profile` 指向 `profiles/<profile>.md`，`af prompt` 会自动加载（如 Java/Spring 的测试类型、逐类执行、argLine、MockBean 规则在 `profiles/java-spring.md`；前端在 `profiles/node-vue.md`）。没有 profile 的项目按项目 README/既有测试约定执行。
- **测试类型齐全**：单元/集成/契约测试按 profile 和改动范围补齐；涉及接口/Facade/Controller/API 契约的改动必须有集成或 HTTP/契约测试，不能仅用 mock 单测替代。
- **不得绕过测试**：不通过改构建/测试配置、新增局部覆盖配置、删测试、放宽断言、跳过用例换通过；具体禁止项见项目 profile。
- **0 个测试不算通过**：`Tests run: 0`、`No tests found`、`No tests to run` 等一律按失败处理（`af verify` / `af record` 会自动检测并标未通过）。
- **失败分类处理**：跑法/参数问题（缺隔离/参数/类名错）只改命令重跑；源码问题（断言失败、缺 mock/依赖配置、业务行为与用例不符）停下记录并 `af block`，不改测试换通过；具体分类见 profile。
- **报告**：checkpoint 的「怎么验的」写清每批命令（或证据路径）、`Tests run / Failures / Errors`、探针/页面状态（如有）；不能只写「测试通过」。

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
