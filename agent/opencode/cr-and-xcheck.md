# OpenCode 原生评审方案

2026-11-16 建立（v2）。结论优先。
OpenCode 写，OpenCode 挑刺，人拍板。两条通道独立：`/cr` 审**代码改动**，`/xcheck` 审**判断和方案**。

v1 曾用 cursor-agent 做外部裁判，已废弃，原因见 §6。

---

## 1. 目录即安装源

本目录是唯一事实来源，`install.sh` 同步到生效位置：

```bash
cd ~/code/ai/ai_study/agent/opencode
./install.sh            # 安装/覆盖，并清理 v1 遗留物
./install.sh --check    # 只比对，有差异退出码 1
```

| 本目录 | 生效位置 | 作用 |
|---|---|---|
| `config/agents/reviewer.md` | `~/.config/opencode/agents/reviewer.md` | 代码评审子代理：读 diff、核调用点、跑校验命令 |
| `config/agents/critic.md` | `~/.config/opencode/agents/critic.md` | 批判子代理：只挑错，不夸奖不总结 |
| `config/commands/cr.md` | `~/.config/opencode/commands/cr.md` | `/cr`：审 + 按策略修 + 复验 |
| `config/commands/xcheck.md` | `~/.config/opencode/commands/xcheck.md` | `/xcheck`：落盘 → 批判 → 裁决表 → 停 |

v1 遗留物（`agents/cr.md`、`~/.local/bin/opencode-cr`、`opencode-xcheck`）由 `install.sh` 安装时删除，备份在 `~/.local/share/opencode/backups/cursor-cr-*/`。

未改动 `opencode.jsonc`，未安装 git hook，未改 shell 配置。

命令与 agent 在启动时加载；`opencode reload` 或重开即可生效。用 `opencode debug agents` 可确认注册与权限。

---

## 2. 用法

```bash
/cr                 # 审工作区相对 HEAD 的改动（含 staged、unstaged、未跟踪）
/cr main            # 审相对 main 的改动
/cr HEAD~3          # 审最近 3 个提交
/cr src/auth/       # 只审某个目录
```

`/cr` 的修复策略写死在命令里：blocker 必须修（不修要留理由）→ major 问过再改 → minor 只汇报 → 最多复验 3 轮，出现 `NO_ISSUES` 即停。

```bash
/xcheck             # 把上一条回复逐字落盘交给 critic，出裁决表后停住
```

`/xcheck` 四步各有防守目标：逐字落盘（防转述缩水）→ 强制证据（防幻觉）→ 裁决表（防静默丢弃）→ 停在表格（防无感落盘）。

---

## 3. 关键设计决策

1. **不用外部 CLI**：v1 每次调用都是 `cursor-agent` 冷启动 + 一次性 `--mode ask`，30~60s 全阻塞，中间无法纠偏。现在走 opencode 自己的 subagent：子会话、后台执行、可复用会话。
2. **子代理必须换干净上下文**：同一个会话自审会被自己前面的推理锚定，只会复述「我已经这么写了」。子代理天然 fresh context，这是同模型自审能成立的前提。
3. **给意图，不给推理过程**：`/cr` 交给 reviewer 的是改动范围 + 需求/验收标准，不是当时的思考链。知道「要解决什么」减少误报，知道「当时怎么想」则会让它继续自我确认。
4. **强制证据**：每条问题必须带 `文件:行号` + 引文或命令输出或引用点数量；给不出证据必须标 `无证据`。这是压住幻觉的唯一杠杆。
5. **能验证，不只推理**：reviewer 有权跑 `tsc`/`lint`/测试（走 `ask` 由人点），把真实报错当证据。v1 的 `--mode ask` 是问答模式，基本只做推理。
6. **只读是硬约束**：`edit`、`webfetch`、`websearch` 全 deny；shell 白名单放行 `git diff/status/log/show/blame`、`rg`、`grep`、`cat` 等只读命令，其余 `ask`。
7. **不再有 diff 体积上限**：v1 的 80KB 闸门和 `sed 's/^/+/'` 伪 diff（无 hunk、无行号）一并去掉，子代理自己读工作区。
8. **不自动触发**：无文件监听、无 pre-commit hook。真坑多为 major 而非 blocker，强制阻塞会诱使 `--no-verify`。
9. **模型钉死为 `opencode-go/deepseek-v4.1-flash#max`**（`reviewer` 与 `critic` 同款）。评审要判断力，max 档优于默认档；要异模型做第二意见时改 frontmatter 的 `model` 即可，不必动命令。

---

## 4. 验证

已确认（`opencode debug agents`，opencode v2.3.0）：

- `reviewer` / `critic` 均以 `mode: subagent` 注册成功
- 模型解析正确：`providerID: opencode-go`、`id: deepseek-v4.1-flash`、`variant: max`
- 权限按 V2 schema 生效：`edit * -> deny`、`shell * -> ask`、`shell git diff* -> allow`
- 自定义规则排在全局 `* * -> allow` 之后，因此窄规则正确覆盖全局放行

**未做**：真实改动上的评审质量实测，见 §7。

配置格式注意：opencode v2.3.0 的 agent frontmatter 用 `permissions` 规则列表；`permission`（映射式）、`temperature`、`tools`、`maxSteps` 属废弃字段，不要再用。

---

## 5. 已知边界

- **同模型盲区**：如果模型一开始就误解了某个 API 语义或需求边界，再自审也审不出来。关键改动应加一次异模型第二意见。
- **跨仓库消费方**：只看当前工作区，改 API 字段时看不见别的服务，需人工告知或另开评审。
- **Nacos / 环境变量 / DB schema**：不在 git 内，天然盲区。
- **commit 后 diff 为空**：`/cr` 基于 `git diff HEAD`，每轮都 commit 会让下一轮直接 `NO_ISSUES`。
- **shell 白名单偏保守**：跑类型检查会弹授权，这是刻意的（reviewer 不该有任意执行权）。
- **子代理后台执行**：父会话会在子代理空闲后才收到报告，期间看不到中间过程。

---

## 6. 为什么弃用 cursor-agent（v1 归档）

| 问题 | 具体表现 |
|---|---|
| 模式错配 | `--mode ask` 是问答模式，只有 `plan` 才是只读探索；prompt 要求核调用点，它不会真去 grep |
| 无索引 | CLI 无本地索引，语义检索依赖 IDE 事先在服务端建过索引；本机 `anysphere.cursor-retrieval/` 为 0B |
| 无 LSP | 二进制里 `textDocument` 命中 0，没有语言服务器客户端，拿不到类型诊断 |
| 体积闸门 | 超 80KB 直接拒绝，伪 diff 无行号，`文件:行号` 只能猜 |
| 全阻塞 | 单次 30~60s，`!` 同步展开，无中间纠偏 |

v1 实测（当时有效，仅作归档）：临时仓库注入 4 处缺陷，`gpt-5.3-codex-low-fast` 33~43s 全命中；`grok-4.7-medium` 61s 全命中。改动只在 `svc.py`、调用方在 `api.py`/`jobs.py` 时，能自行读未改动文件并判定破坏。这说明 cursor 并非不可用，而是**代价高、约束差**；同模型子代理能覆盖大部分场景。

---

## 7. 待办

- [ ] 用真实业务改动实测 `/cr`，与 v1 记录并排对比。
- [ ] 关键改动加异模型第二意见（`kimi-k3.1-pro` / `gemini-4-argon`），验证是否能击穿同模型盲区。
- [ ] 3 轮以上循环出现「重复提已裁决项」时，给 prompt 增加「已裁决清单」参数。
- [ ] 观察 `shell * -> ask` 在实际评审中的打扰频率，必要时把 `tsc`/`mvn`/`pytest` 列入白名单。

---

## 8. 变更记录

- 2026-11-16 v2：删除 cursor-agent 版脚本与转述壳，改为 opencode 原生 `reviewer` / `critic` 子代理；`/cr`、`/xcheck` 同步改造；`install.sh` 增加遗留物清理。
- 2026-11-06 v1：建立；删除旧的 `commands/cursor-review.md`，删除全局 `designer` / `critic` 两个 agent。
