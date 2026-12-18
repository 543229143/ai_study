# 项目配置（集中管理）

每个项目一份 `<name>.yml`，放在本目录；**各项目仓库内不放框架文件**。
`scripts/af` 按项目名读取这里：`af <command> <project>`。
项目仓库内不落任何框架/状态文件；状态集中放在 `../state/<name>/`。
同一需求跨项目时，各项目使用相同的 `state/<project>/<REQ-ID>/` 目录名，用 `af req <REQ-ID>` 汇总查看。

## 字段说明

| 字段 | 说明 |
| --- | --- |
| `name` | 项目名（命令里用） |
| `path` | 项目工作目录（命令默认 cwd） |
| `git_root` | git 仓库根（多模块时 `path` 可能只是子目录） |
| `skills.dev` | 可选：开发阶段外部 skill（如 `backend-service-feature-development`），af prompt/doctor 会带入校验；按它的流程生成代码/测试源码与 dev SQL/Nacos |
| `skills.test` | 可选：测试执行/验收集成的外部 skill（如 `backend-service-autotest`），af prompt 会带入；应用其命令后用 `af record` 落证据 |
| `profile` | 对应 `profiles/<profile>.md`，`af prompt` 自动注入技术栈规则（如 `java-spring` / `node-vue`） |
| `commit.mode` | `manual`（默认）/ `per_task`（signoff 通过后自动 commit）/ `end` |
| `jdk` | 需要的 JDK 版本（仅提示/环境校验用） |
| `package_manager` | node 用 npm/yarn |
| `isolate_extra` | 为 true 时 `--extra A,B` 会逐类执行（用于 `@SpringBootTest` 逐类要求） |
| `allow_zero_tests` | 默认 false：`Tests run: 0`/`No tests found` 按失败（确需无测试时可设 true） |
| `required_layers` | `af gate` 要求必须通过的验收层（默认 `[L1]`） |
| `commands` | 各验收层命令（相对 `git_root` 执行；`{extra}` 由 `af verify --extra` 替换） |
| `forbidden_paths` | 未经人确认禁止改的路径（glob，相对 `git_root`） |
| `sensitive_paths` | 可以改但必须在 checkpoint 说明的路径 |
| `known_baseline` | 开工前已知的基线问题，避免把既有失败当新引入 |
| `state_dir` | 集中管理状态目录（plan/tasks/checkpoints，指向 `agent-framework/state/<project>`） |

## 常用命令

```bash
scripts/af list
scripts/af doctor <project...>                       # 预检配置/路径/状态/命令/profile/skills/JDK
scripts/af new REQ-YYYYMMDD-NN <project-a> <project-b>
scripts/af next <project> --req REQ-YYYYMMDD-NN
scripts/af prompt <project...> --req REQ-YYYYMMDD-NN
scripts/af lint <project> --req REQ-YYYYMMDD-NN
scripts/af verify <project> L1 --req REQ-YYYYMMDD-NN --extra <Test>
scripts/af record <project> L2 --req REQ-YYYYMMDD-NN --cmd "..." --log <file> --exit-code 0 --source <skill>
scripts/af gate <project...> --req REQ-YYYYMMDD-NN
scripts/af signoff <project...> --req REQ-YYYYMMDD-NN
scripts/af converge <project...> --req REQ-YYYYMMDD-NN
scripts/af block <project> --req REQ-YYYYMMDD-NN --reason "..."
scripts/af req REQ-YYYYMMDD-NN
scripts/af clean [--days 30] [--dry-run]
```

## 验收层约定

- `L1` 单元：改哪个类就跑哪个测试（最快，每片必跑）
- `L2` 集成/模块回归：碰了接口/DB/序列化/模块内联动时跑
- `L4` 全量回归：合并前跑（已知失败基线先排除或单独说明）

## 当前项目

由本目录 `projects/*.yml` 自动发现；执行 `scripts/af list` 查看当前已配置项目与需求状态。
