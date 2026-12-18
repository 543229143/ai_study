# 项目配置（集中管理）

每个项目一份 `<name>.yml`，放在本目录；**各项目仓库内不放框架文件**。
`scripts/af`（后续接入）按项目名读取这里：`af <command> <name>`。
项目仓库内不落任何框架/状态文件；状态集中放在 `../state/<name>/`。
同一需求跨项目时，各项目任务使用相同需求前缀 `REQ-YYYYMMDD-NN/Txx`，用 `af req <REQ-ID>` 汇总查看。

## 字段说明

| 字段 | 说明 |
| --- | --- |
| `name` | 项目名（命令里用） |
| `path` | 项目工作目录（命令默认 cwd） |
| `git_root` | git 仓库根（多模块时 `path` 可能只是子目录，如 widek-svc） |
| `profile` | 技术栈 profile（java-maven / node-vue） |
| `jdk` | 需要的 JDK 版本（仅提示/环境校验用） |
| `package_manager` | node 用 npm/yarn |
| `commands` | 各验收层命令（相对 `git_root` 执行；`{extra}` 由 `af verify --extra` 替换） |
| `forbidden_paths` | 未经人确认禁止改的路径（glob，相对 `git_root`） |
| `sensitive_paths` | 可以改但必须在 checkpoint 说明的路径 |
| `known_baseline` | 开工前已知的基线问题，避免把既有失败当新引入 |
| `state_dir` | 集中管理状态目录（plan/tasks/checkpoints，指向 `agent-framework/state/<project>`） |

## 验收层约定

- `L1` 单元：改哪个类就跑哪个测试（最快，每片必跑）
- `L2` 集成/模块回归：碰了接口/DB/序列化/模块内联动时跑
- `L3` 真实/环境：SIT 请求、日志、DB 只读查询、页面验证（按需，需显式声明）
- `L4` 全量回归：合并前跑（已知失败基线先排除或单独说明）

## 当前项目

| 项目 | 路径 | 技术栈 |
| --- | --- | --- |
| `ics` | `/Users/zhaoxin/code/inner/ics` | Java 21 / Spring Boot / Maven（`./mvnw`） |
| `css` | `/Users/zhaoxin/code/inner/css` | Java 8 / Spring / Maven 多模块 |
| `widek-svc` | `/Users/zhaoxin/code/inner/widek/widek-svc` | Java 8 / Spring / Maven（父工程在 `widek/`） |
| `web_widek` | `/Users/zhaoxin/code/inner/web_widek` | Vue 2 / Node / npm + Jest |
