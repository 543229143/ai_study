# LLM 网关学习计划

> 目标：从「会配 LiteLLM」到「能讲清原理、能动手接工具、能手写一个迷你网关」
> 主线：**LiteLLM**（LLM 推理网关，概念最全、认知度最高）
> 专题：**MCP 网关**（工具/上下文流量，业务开发直接用到）
> 副攻：**Bifrost**（Go 单二进制，理解另一套架构取舍）
> 了解即可：Agent Router（原 Envoy AI Gateway，K8s/Envoy 体系）、A2A、One API / New API / Portkey / Magpie
> 周期：**5 周 LLM 网关 + 1 周 MCP 网关专题 + 1 周副攻与安全 + 2 周项目**，每天 1–2 小时
> 环境：Python 3.11+、uv、Docker、Postgres、一个可用的大模型 API Key（可加一个本地 Ollama）

---

## 0. 为什么这样选

| 项目 | 角色 | 理由 |
|---|---|---|
| **LiteLLM** | 主线 | 约 65k stars，事实标准；路由/虚拟密钥/预算/fallback/缓存/护栏全覆盖；Python 易读；文档和社区最完整 |
| **MCP 网关** | 独立专题 | 另一类流量（Agent ↔ 工具），鉴权、按需加载、审计、权限隔离都和模型网关不同；业务开发接工具的第一步 |
| **Bifrost** | 副攻 | Go 单二进制，性能/低开销/语义缓存，用来理解「Python 重代理 vs Go 单二进制」的取舍 |
| **Agent Router**（`envoyproxy/ai-gateway`） | 了解 | Go + Envoy + K8s Gateway API；适合平台/基础设施团队，业务开发读 README 和架构图即可 |
| **Higress** | 备选了解 | 国内云原生/K8s 场景常用，自带 MCP 托管能力 |
| **Portkey** | 只看设计 | 护栏与路由规则设计值得学；2026-05 被 Palo Alto 收购后开源仓停更 |
| **One API / New API** | 了解 | 国内「Token 中转站」玩法，技术深度集中在计费分发 |
| **Magpie** | 了解 | 个人桌面多 Agent 订阅池、配置改写、粘性路由，设计思路有趣 |

> 核心判断：**学的不是某个产品，而是三类流量网关的通用能力**
> - 模型流量：协议转换、路由容错、上下文与状态、配额计费、可观测与安全、流式性能
> - 工具流量（MCP）：协议理解、工具聚合与按需加载、鉴权、权限与审计
> - （了解）Agent 流量（A2A）：发现、任务委派、长任务生命周期

---

## 总览

| 周 | 主题 | 核心产出 |
|---|---|---|
| Week 1 | 心智模型 + 跑通 LiteLLM | 本地代理接入 2 家供应商 + 架构图 |
| Week 2 | 路由、fallback、重试、熔断 | 故障注入实验报告 |
| Week 3 | 多协议转换与流式/tool call | 手写转换器 + 单元测试 |
| Week 4 | 虚拟密钥、配额、计费、可观测、护栏 | 带 Postgres 的多租户配置 |
| Week 5 | 上下文/状态与缓存亲和 | 「换模型/换账号上下文」实验 |
| Week 6 | **MCP 网关专题** | 自建 MCP server + 经网关代理调用 + 按需加载实验 |
| Week 7 | Bifrost 对比 + 供应链安全 + 自测题 | 对比文档 + 安全清单 + 自测题自答 |
| Week 8–9 | 迷你网关项目（含 MCP 扩展） | 可运行仓库 + 架构文档 + 压测数据 |

---

## Week 1 — 心智模型与跑通 LiteLLM

**目标**：能用一句话讲清 LLM 网关是什么，并本地跑起来。

### 学习内容

- LLM 网关 vs HTTP 网关：相同点（路由、健康检查、限流、连接池、日志）与新增维度（多协议、流式、token 计费、模型非等价、缓存亲和）
- 四类状态：客户端持有的对话历史 / 供应商侧缓存与绑定对象 / 网关控制面（账号池、配额、粘性）/ 连接态
- 三类流量网关：模型推理网关、MCP 网关、A2A 网关（先建立全局地图，后面分别展开）
- 常见部署形态：自托管开源（LiteLLM、Bifrost）、K8s 网关（Agent Router、Higress）、托管（OpenRouter、Vercel AI Gateway、Cloudflare AI Gateway）
- 读官方文档：
  - https://docs.litellm.ai/docs/proxy/quick_start
  - https://docs.litellm.ai/docs/routing

### 动手

1. 用 uv 安装 LiteLLM proxy，起一个本地实例（默认 4000 端口）
2. 配置 2 个供应商：一个真实 API（OpenAI/Anthropic/DeepSeek 任意）+ 一个本地 Ollama 或第二个真实供应商
3. 用 `curl` 发 OpenAI 格式请求，再试一次 Anthropic 格式入口
4. 画出请求链路图：`Client → LiteLLM(4000) → Provider Adapter → Upstream`

### 验证标准

- [ ] 能用 `curl` 通过本地网关调通两家模型
- [ ] 能画出网关内部 3 个核心模块：路由层、协议转换层、治理层
- [ ] 能口头回答：「LLM 网关是无状态还是有状态？状态在哪？」

### 笔记文件

`notes/week1.md`：架构图 + 四类状态表 + 网关与 HTTP 网关对比 + 三类流量网关地图

---

## Week 2 — 路由、fallback、重试与熔断

**目标**：理解并亲手验证「一个模型挂了/限流了会怎样」。

### 读代码（LiteLLM）

- `litellm/router.py`：Router 初始化、模型列表、`acompletion` 主入口
- 路由策略：`simple-shuffle`、`least-busy`、`latency-based-routing`、`usage-based-routing`
- fallback / retries / cooldown / timeout / context_window_fallbacks
- 读文档：https://docs.litellm.ai/docs/routing

### 动手

1. 配 2 个 deployment 指向同一模型（或同一供应商两个 key），切换不同 routing strategy，观察请求分布
2. 故意把主模型 key 写错/指向不通的地址，开启 fallback，验证自动切换
3. 配 `num_retries` + `cooldown_time`，用日志观察冷却期内不再打坏节点
4. 用 `hey` / `wrk` 或简单 Python 脚本并发 20 个请求，记录成功率与延迟
5. 观察流式请求中途失败时的行为：是否会重试？半截输出怎么处理？

### 验证标准

- [ ] 能解释 retry 和 fallback 的区别、各自触发条件
- [ ] 能说出「跨模型 fallback 的风险」（输出风格/能力变化，不是等价替换）
- [ ] 有一份实验记录：策略 → 分布/延迟/成功率

### 笔记文件

`notes/week2.md`：路由策略对比表 + 故障注入实验数据

---

## Week 3 — 协议转换、流式与 tool call

**目标**：能亲手把 OpenAI Chat 请求转成 Anthropic Messages 格式并流式返回。

### 学习内容

- 四套协议核心差异：
  - OpenAI Chat Completions / OpenAI Responses
  - Anthropic Messages（`system` 独立、`content` block 数组、`tool_use` / `tool_result`）
  - Gemini `contents` / `parts`
- 流式事件模型：SSE、`delta` 增量、tool call 参数分片、结束原因、usage 字段位置
- 难转的点：thinking block 签名、图片/文件、并行工具调用、`tool_choice`、停止原因映射

### 读代码（LiteLLM）

- `litellm/litellm_core_utils/` 下与 transformation / streaming 相关的适配逻辑
- `litellm/llms/` 下某一家 provider 的 chat transformation（选 Anthropic 或 OpenAI 精读一个）
- 用测试用例对照：`tests/` 里对应协议转换测试

### 动手

写一个独立小模块（不依赖 LiteLLM）：

```
openai_to_anthropic(request) -> anthropic_request
anthropic_to_openai_response / stream_event -> openai chunk
```

- 至少覆盖：system、多轮 user/assistant、单个 tool call 往返、流式文本、usage
- 写 5 个以上 pytest 用例，包含流式分片重组

### 验证标准

- [ ] 转换后的请求能被真实 Anthropic（或兼容代理）接受并返回
- [ ] 流式输出能被 OpenAI SDK 正常解析
- [ ] 能讲清「为什么 thinking/reasoning 块跨厂商无法无损转换」

### 笔记文件

`notes/week3.md`：协议字段映射表 + 流式事件对照图

---

## Week 4 — 虚拟密钥、配额、计费、可观测、护栏

**目标**：理解企业买网关真正付钱的功能。

### 学习内容

- 虚拟密钥（virtual key）：租户/团队/项目维度，模型白名单
- 预算与限流：`max_budget`、`rpm_limit`、`tpm_limit`、按 key/user/team/tag 的 spend 统计
- 花费计算：模型单价表、缓存命中折扣、输入/输出分别计价
- 可观测：请求日志、Prometheus 指标、OpenTelemetry、Langfuse 回调
- 护栏（guardrails）：PII、内容审核、LLM-as-judge
- 读文档：virtual keys / budgets / spend tracking / guardrails / observability

### 动手

1. 起 Postgres，让 LiteLLM proxy 使用数据库模式
2. 建 1 个 master key + 2 个虚拟 key（分别限不同模型、不同预算）
3. 给其中一个 key 设很小的 tpm/budget，跑到触发限流，记录报错格式
4. 发 10 个请求后查 spend logs / `/key/info`，核对 token 数和金额
5. 接一个可观测后端（Prometheus 或 Langfuse/Otel 任选），看到一条完整 trace
6. 配一个最基础的 guardrail 并验证拦截

### 验证标准

- [ ] 能解释虚拟密钥在网关里对应哪些数据结构
- [ ] 能核对一次请求的 token 计费是否正确
- [ ] 有一条可展示的 trace/看板截图

### 笔记文件

`notes/week4.md`：多租户配置样例 + 计费核对记录

---

## Week 5 — 上下文/状态与缓存亲和

**目标**：掌握「换模型/换账号时上下文怎么办」这个高级话题。

### 学习内容

- 为什么聊天补全 API 是「客户端全量重发」语义，网关数据面为何仍是无状态
- 供应商侧状态：prompt cache / KV cache、`previous_response_id`、file id、容器、hosted tools、vector store
- 路由时的粘性：会话 id/前缀 → 账号、模型，避免缓存失效
- 上下文窗口/输出预算/推理档位在换模型时的处理（截断、compact、重映射）
- 流式中断与失败语义：为什么不能简单重试

### 读代码/文档

- LiteLLM 缓存与路由粘性相关实现
- 对照 Magpie 文档里的「路由组 / 粘性 / 协议转换」思路

### 动手

1. 设计一个实验：同一段长 system prompt 连续发 5 次，分别在「同一账号固定」和「随机轮换两个账号」下记录 TTFT 与计费差异
2. 写出「模型 A → 模型 B 中途切换」的检查清单：哪些能转、哪些必须丢弃/重放
3. 构造一个流式请求中途断开的上游，观察网关行为并记录

### 验证标准

- [ ] 能用实验数据说明缓存亲和的收益
- [ ] 能回答「换模型上下文怎么处理」并给出 5 个会坏的场景

### 笔记文件

`notes/week5.md`：状态分类表 + 缓存实验数据 + 换模型检查清单

---

## Week 6 — MCP 网关专题

**目标**：搞懂 MCP 协议，能把多个 MCP server 通过网关安全地提供给 Agent，并理解网关在这里的核心价值。

### 学习内容

- **MCP 协议基础**（https://modelcontextprotocol.io）
  - JSON-RPC 2.0、client/server 角色、能力协商（initialize / capabilities）
  - 传输方式：stdio、Streamable HTTP、SSE
  - 三大原语：tools / resources / prompts；以及 sampling、elicitation、roots
  - 工具调用往返：`tools/list` → LLM 选工具 → `tools/call` → 结果回填
- **为什么需要 MCP 网关**（和直连 MCP server 对比）
  - 多 server 聚合成一个入口，客户端只配一次
  - **工具按需加载**：工具一多就撑爆上下文，网关提供 `find_tools`/`call_tool`/`run_code` 之类元工具
  - 鉴权与凭据注入：OAuth、各 server 不同 token 由网关托管
  - 租户/角色级工具白名单、权限隔离（工具调用有副作用，比读模型危险）
  - 审计、限流、可观测、熔断
- **A2A 只做了解**：Agent Card 发现、任务委派、长任务生命周期；知道它和 MCP 的区别即可
- **读实现/文档**
  - LiteLLM MCP gateway（仓库与 docs 的 MCP 章节）
  - MCP 官方 Python SDK（FastMCP）
  - Higress / Kong / Magpie 的 MCP hub 设计（读文档即可）

### 动手

1. 用 Python MCP SDK 写一个最小 MCP server，暴露 2 个工具（如 `get_time`、`search_notes`）
2. 用 MCP 官方 client 直连调通它
3. 把它挂到 LiteLLM MCP gateway 后面，让一个 LLM 通过工具调用方式完成一次问答
4. 再写一个 MCP server（或复用），通过网关聚合两个 server，验证工具列表合并
5. 尝试工具数量很多（或模拟 50+ 个工具）时的上下文占用，体验「按需加载」的动机
6. 给工具加一个白名单/鉴权配置，验证未授权 tenant 调不到

### 验证标准

- [ ] 能画出 MCP 工具调用时序图（client / gateway / server / LLM 四方）
- [ ] 能演示「LLM 经网关调用自建 MCP 工具」的完整链路
- [ ] 能讲清 MCP 网关 vs 直连 MCP server 的 5 个差异
- [ ] 能说明 MCP 工具调用和模型调用的安全边界有什么不同

### 笔记文件

`notes/week6_mcp.md`：MCP 协议速查 + 时序图 + 网关配置 + 实验记录

---

## Week 7 — 副攻对比、供应链安全与知识自测

**目标**：补齐第二技术栈，建立风险意识，把知识沉淀成可复述的结论。

### 7.1 副攻：Bifrost 对比

- 跑一个 Bifrost 实例（单二进制/Docker），接 1–2 个上游，跑通一次请求
- 读 README 与核心概念：单二进制架构、provider core、语义缓存、fallback
- 顺带读 Agent Router（Envoy AI Gateway）README/架构图，知道 K8s/Envoy 场景下网关长什么样
- 产出：`notes/week7_comparison.md`，从部署形态、扩展方式、性能、治理能力、适用场景 5 个维度对比 LiteLLM / Bifrost / Agent Router / Higress

### 7.2 供应链安全

- 攻击面：PyPI/npm 包、Docker 镜像、CI、插件/MCP server；网关是最高价值目标（掌握所有 key、看得到全部 prompt）
- 案例：LiteLLM 2026 年两次投毒事件（3 月 PyPI、10 月 1.107.0 PyPI+Docker）
- 防护：锁版本 + lockfile + hash、延迟升级、cosign/attestation 校验、私服白名单、最小权限密钥、出站监控
- MCP 额外风险：恶意 MCP server、工具描述注入（tool poisoning）、越权工具调用
- 写入 `notes/week7_security.md`

### 7.3 自测题（每题写 150 字要点 + 口头复述一遍）

**基础**

1. LLM 网关和 Nginx/API Gateway 有什么异同？
2. 为什么需要 LLM 网关？什么团队不需要？
3. LiteLLM 的虚拟密钥、预算、限流分别解决什么问题？

**进阶**

4. LLM 网关是无状态的吗？哪些状态必须在网关侧维护？
5. 一个模型的请求超时了，重试、fallback 到另一家模型，分别会带来什么问题？
6. 流式响应中途失败怎么处理？为什么不能简单重试？
7. prompt cache 为什么会影响路由策略？
8. 跨厂商协议转换里，哪些内容无法无损转换？
9. OpenAI Chat Completions / Responses / Anthropic Messages 的核心差异？
10. MCP 网关解决什么问题？和普通 MCP client 有什么区别？
11. MCP 工具调用和普通函数调用相比，网关要多管哪些事？

**系统设计**

12. 设计一个支持多租户、多模型、带预算和可观测的 LLM 网关（画架构、说数据模型、说失败场景）
13. 一个 Agent 平台每天 10 万次请求，如何做成本优化？（缓存、路由、模型分级、prompt 压缩）
14. 网关自己被攻破/依赖投毒时，如何限制影响范围？

**开放讨论**

15. 为什么 LiteLLM 用 Python 还这么流行？如果重写会怎么选型？
16. 你如何看待 2026 年网关厂商被收购/整合的趋势？

### 验证标准

- [ ] 每道题能脱稿讲 2 分钟
- [ ] 对比文档里有明确选型结论

---

## Week 8–9 — 项目：手写迷你 LLM 网关（含 MCP 扩展）

**目标**：一个可运行、可演示、可复述的仓库，证明你懂原理而不是只会配 YAML。

### 技术选型

- 语言：Python（快，生态全，和 LiteLLM/MCP SDK 接得顺）或 Go（性能与生态加分）
- 建议功能清单（按优先级）：

| 优先级 | 功能 |
|---|---|
| P0 | OpenAI 兼容入口 `/v1/chat/completions`，SSE 流式透传 |
| P0 | 接入 2 家上游（如 OpenAI + Anthropic，含协议转换）+ 本地 Ollama |
| P0 | 路由：按权重/最少连接，失败重试 + fallback + 熔断冷却 |
| P1 | 虚拟 key + 简单预算/TPM 计数（SQLite/Postgres） |
| P1 | 请求日志、token 统计、Prometheus `/metrics` |
| P1 | 简单 MCP 代理：接 1–2 个 MCP server，暴露 `/mcp` 聚合端点，支持 `tools/list`、`tools/call` |
| P2 | 会话粘性 key（按对话前缀 hash 固定账号） |
| P2 | 语义/精确缓存（可只做精确缓存） |
| P2 | 简单管理 API：增删上游、查看用量 |

### 交付物

- `mini-gateway/` 源码 + README（架构图、启动方式、设计取舍）
- 单元测试：协议转换、SSE 解析、路由选路、限流触发、MCP 工具转发
- 压测报告：`hey`/`wrk` 下 QPS、P50/P95、加入网关后的额外延迟
- 一份 `docs/design.md`：为什么网关数据面可无状态、粘性怎么实现、失败语义怎么定义、MCP 权限边界、已知限制
- 演示脚本：3 分钟讲清架构 + 1 个故障注入演示 + 1 次 MCP 工具调用演示

### 验证标准

- [ ] `docker compose up` 一条命令起全部依赖
- [ ] 关掉一个上游，请求自动切换且终端输出正常
- [ ] 一个虚拟 key 超额被拒，另一个不受影响
- [ ] 能展示流式 token 与 usage 统计
- [ ] Agent 能通过你的网关调到自建 MCP server 的工具

---

## 每日节奏建议

| 时间 | 内容 |
|---|---|
| 15 min | 复习昨日笔记，口头复述一个概念 |
| 40 min | 读文档 / 源码（带着问题读，边读边记） |
| 40 min | 动手实验 / 写代码 |
| 10 min | 写 `notes/weekX.md`：结论 + 疑问 |

周末：整理本周笔记成可讲述的 5 分钟版本；更新进度表。

---

## 资源清单

**文档**

- LiteLLM 文档：https://docs.litellm.ai
- LiteLLM 仓库：https://github.com/BerriAI/litellm
- MCP 官方站与规范：https://modelcontextprotocol.io
- MCP Python SDK：https://github.com/modelcontextprotocol/python-sdk
- Bifrost：https://github.com/maximhq/bifrost
- Agent Router（Envoy AI Gateway）：https://github.com/envoyproxy/ai-gateway
- Higress：https://github.com/alibaba/higress
- Portkey Gateway：https://github.com/Portkey-AI/gateway
- New API：https://github.com/QuantumNous/new-api
- Magpie：https://github.com/yetone/magpie
- OpenRouter 文档：https://openrouter.ai/docs

**协议规范**

- OpenAI API Reference（Chat Completions / Responses / Streaming）
- Anthropic Messages API 文档（content blocks、streaming、tool use、prompt caching）
- Gemini API 文档（generateContent、streamGenerateContent）
- MCP 规范：tools / resources / prompts、stdio / Streamable HTTP
- A2A 规范（了解即可）：https://a2a-protocol.org

**延伸阅读方向**

- 2026 年网关市场整合：Stripe 收购 OpenRouter、Palo Alto 收购 Portkey、Envoy AI Gateway 改名 Agent Router、Databricks Unity AI Gateway
- 行业数据：Agent 已占路由平台大部分 token；88% 输入 token 是缓存读取；开源权重模型占大头 token

---

## 进度表

| 周 | 内容 | 状态 | 完成日期 |
|---|---|---|---|
| Week 1 | 心智模型 + 跑通 LiteLLM | [ ] | |
| Week 2 | 路由/fallback/重试/熔断 | [ ] | |
| Week 3 | 协议转换 + 流式 + tool call | [ ] | |
| Week 4 | 配额/计费/可观测/护栏 | [ ] | |
| Week 5 | 上下文/缓存亲和 | [ ] | |
| Week 6 | MCP 网关专题 | [ ] | |
| Week 7 | Bifrost 对比 + 安全 + 自测题 | [ ] | |
| Week 8–9 | 迷你网关项目（含 MCP 扩展） | [ ] | |

---

## 项目总结模板

- **项目描述**：手写一个兼容 OpenAI API 的 LLM 网关，支持 OpenAI/Anthropic 协议互转、SSE 流式、多上游路由与 fallback、虚拟密钥预算限流、token 计费与 Prometheus 指标，并聚合 MCP 工具端点；在 X 并发下 P95 额外延迟 Y ms。
- **难点**：流式 tool call 增量重组；跨厂商 thinking/工具块无法无损转换时的降级策略；会话粘性与 prompt cache 亲和；网关侧状态与客户端状态的边界；MCP 工具聚合与权限边界。
- **风险意识**：依赖供应链安全（锁定版本/校验签名/最小权限），网关集中保存密钥与工具凭据需要隔离与审计。
