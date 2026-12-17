# 依赖升级后日志排查 SOP

> 适用场景：依赖组件升级（如 fastjson 1.x → 2.0.66、log4j 等）后，检查某环境最近 N 天日志中是否存在升级导致的 WARN / ERROR 或业务失败异常。
>
> 目标：既能覆盖“直接异常特征”，又能对存量 WARN/ERROR 逐类归因；命中真实异常后，能下钻到代码、公共包和并发时序，区分“升级引入”还是“存量问题被暴露”。

## 1. 固定排查口径

开始前先固定以下几项，避免后续窗口漂移、范围遗漏：

1. **读取升级清单**：从需求/追踪表筛出目标环境已部署项目，映射成实际容器名。
   - 库项目（如 `sole/framework`）无独立服务日志，标注说明；
   - 未部署项目排除；
   - 在日志里找不到容器的项目单独标注“无日志/待确认”，不能默认当没问题。
2. **固定绝对时间窗**：第一笔查询拿到 `FROM/TO` 后，后续翻页、补查、下钻都复用同一对绝对 ISO 时间。
   - 只有需要回答“是否今天才出现 / 现在是否仍在发生”时，才额外查一个最小窗口，并在结论里说明原因。
3. **环境边界**：env 由当前会话的 MCP 配置/token 决定，不逐环境探活，不混查 dev/sit/prd。
4. **跨服务扫描**：先用全容器聚合找入口，再按容器收窄；避免只看 `--app` 漏掉跨服务或任务侧容器（如 `task-xxx-service`）。
5. **排除噪声源**：prd 注意排除 mcps 自身审计日志；dev/sit 注意周期心跳/轮询日志。

## 2. 双轨检索：直接特征 + 存量错误

### 2.1 第一轨：升级直接特征

以 fastjson 1 → 2 为例，至少覆盖以下类别：

| 类别 | 检索特征 |
|---|---|
| fastjson 自身异常 | `*fastjson*`、`*fastjson2*`、`*JSONException*`、`*JSONParseException*`、`*JSONReader*`、`*toJSONString*`、`*parseObject*` |
| 行为变化 | `*setDateFormat*`、`*autoType*`、`*$ref*`、日期解析/类型转换相关报错 |
| 类加载/依赖不兼容 | `*NoSuchMethodError*`、`*NoClassDefFoundError*`、`*ClassNotFoundException*`、`*LinkageError*`、`*AbstractMethodError*`、`*NoSuchFieldError*` |
| 包装异常/兜底串 | `*toJSONString error*`、`*write javaBean error*`、`*[!!!*` |

**ES 分词注意事项（dev/sit 实测踩坑）**：

- dev/sit 的 ES 对 `message` 通常不是按点号/驼峰拆分。日志里是 `com.alibaba.fastjson.JSONException` 时，直接搜 `fastjson` / `JSONException` / `NullPointerException` 可能 **0 命中**，并非没有日志。
- 使用 `query_string` + 前后通配符，如 `*fastjson*`、`*JSONException*`、`*NullPointerException*`。
- `simple_query_string` 与 `query_string` 布尔语义不同：
  - `agg --filter` 走 `query_string`，支持 `AND/OR/NOT`、`field:value`、通配符；
  - `sample` / `collect-logs --query` 走 `simple_query_string`，多词默认 AND，布尔用 `+词` / `|` / `-词`；
  - 前导通配符在 `simple_query_string` 中可能不生效，必要时用 `--body` 写 ES DSL。
- 每次怀疑检索写法时，用一个确定存在的词（如 `java.lang.NullPointerException` 或 `ERROR`）做对照；**不要用 0 命中直接下“没有问题”的结论**。
- 多词短语用通配符时容易被分词拆开造成大量误命中，优先用单 token 通配 + 抽样人工确认。

### 2.2 第二轨：存量 WARN/ERROR 归因

即使没有 fastjson 字样，升级导致的类型转换、日期格式、反序列化行为变化也可能表现为普通业务异常/NPE。需要：

1. 按容器聚合 `ERROR` / `WARN` / `Exception` 数量；**WARN 不能忽略**，升级导致的异常可能被业务 `catch` 后只打 WARN（例如 `risk/dps` 的 `SimpleDataReformer` 在 WARN 中打印 `source=null, target=java.lang.NullPointerException`），只查 ERROR 会漏；
2. 对高命中容器抽样看原文，或 `collect-logs` 落盘后用 `summarize` 折叠模板；WARN 也要按 `(容器, logger, 模板)` 折叠后逐类看；
3. 每个高量报错/WARN 都做分类：
   - 渠道/第三方回调业务失败；
   - NPE、类转换、日期解析、JSON 相关；
   - 外部接口 403/502/超时；
   - DB 连接失败、慢 SQL；
   - Dubbo 重连、MQ nack/DLQ；
   - Nacos/配置文件缺失导致启动失败；
   - 周期任务/轮询噪声；
   - 启动期问题 / 升级前已存在的旧噪声。
4. 对“代码里确实有 JSON 序列化/反序列化调用”的路径重点核对；不能因为异常文本没出现 `JSONException` 就跳过。
5. 排查其它应用时，不仅排除 ERROR，也要确认 WARN 模板是否已检查；输出中写明“ERROR/WARN 均已检查”或标注未覆盖项。

### 2.3 静默语义变化清单

升级兼容性问题不一定会以异常类名出现，要对照源码检查“返回值/字段形态”变化：

- `JSONPath.eval(null)` / `JSONPath.eval(某个不存在路径)`：旧版可能返回 `null`，新版可能直接抛 NPE 或返回不同结果；
- `JSON.parseObject(null)` / `parseArray(null)` / `parse(null)` 的返回值与异常行为；
- 日期格式默认值变化（`Date` 从时间戳变成字符串、全局格式与 `@JSONField(format)` 优先级）；
- `@JSONField(name/format/serialize)`、空值字段是否输出（`null` 字段 vs 字段缺失）；
- 集合/Map 字段为 null 时的序列化结果、循环引用 `$ref` 表示；
- `JSONReader.close()` 等受检异常变化；
- 类型转换/数值精度/科学计数法表示差异。

排查时不要只搜异常关键词，要把命中的业务代码路径逐个对照源码行为。

## 3. 命中后的单点下钻

对真实或可疑命中，不要停在报错文本，按以下顺序下钻：

1. **拉 trace 上下文**：用 traceId 拉跨服务日志，查看上游入参、消费者日志、异步任务日志、DB 操作日志。
2. **还原业务时间线**：
   - 业务调用是否先执行成功？
   - `submit success` 这类日志是在业务调用前还是后？
   - 后面是否有异步线程继续处理同一请求？
   - 异常发生后业务是否继续走完（DB 插入、发送、回调等）？
3. **读业务代码**：
   - `fetch-code` 拉对应环境分支，记录 commit；
   - 注意 SIT/dev 部署版本可能不等于分支最新，日志 `类:行号` 对不上时以日志为准并标注“部署版本待确认”。
4. **读公共包 / 三方依赖源码**：
   - 如 `Domain` / `Entity` 的 `toString()` 是否直接 `JSON.toJSONString(this)`；
   - `[!!!类@hash=>异常!!!]` 是否是 `MaskParameterizedMessage` 对 `toString()` 异常的兜底格式；
   - fastjson2 兼容包是否把内部异常包装成 `JSONException("toJSONString error", cause)`；
   - 对比旧版本源码（如 fastjson 1.2.83 vs 2.0.66）判断是新引入还是老版本本来就有。
   - 公共包本地缓存可能过期（尤其 `io.kyoto.sole.*` 同版本可能重发），必要时核对 Nexus 的 `Last-Modified` 与 sources。
5. **必要时查只读 DB / Nacos**：
   - 业务键定位（`biz-key` / 只读 SQL）判断是否历史数据、配置缺失；
   - 不要用写工具，prd 库走 DMS 只读查询。
6. **确认业务是否真的失败**：
   - INFO 成功日志里出现异常文本，可能是日志序列化失败，业务已成功；
   - WARN 被 `catch(RuntimeException)` 吞掉也不等于没影响，要继续分析数据形态是否变化；
   - 需要结合后续链路、DB 状态、下游返回值判断。

### 3.1 升级前后对比与首次出现时间

归因“由本次升级导致”时，尽量补齐以下证据：

1. 拿到每个应用的**实际发版/部署时间点**；
2. 以发版点为界对比：
   - 升级前窗口：该关键词/模板是否 0 条或有旧噪声；
   - 首次出现时间：是否紧跟在升级之后；
   - 升级后是否每天/持续出现；
3. 注意排除“升级窗口内恰好发生的启动失败、配置缺失、定时任务”等噪声；
4. 输出时区分“升级前已存在（旧噪声）”“升级后新增（疑似升级引入）”“无法判断”。

### 3.2 异常被 catch 吞掉时的数据类型影响

如果日志显示异常被业务 catch 后只打 WARN/忽略，仍需分析：

- catch 的异常类型和触发条件；
- 是否阻断请求（通常不阻断）；
- **数据形态是否变化**：例如原本写入 `null` 的字段，升级后变成字段缺失 / 不写入 / 走默认值；
- 下游是否依赖该 key 必须存在、依赖 null 与缺失可区分；
- 是否需要补 null 判断恢复旧语义，或与下游确认兼容。

### 3.3 定位后补最小复现/回归测试

对源码级行为差异，建议写最小复现或单测，例如：

- 用升级前/后两个版本的依赖分别调用同一 API；
- 断言返回值、异常类型、序列化 JSON 差异；
- 把结论固化进回归测试，避免下次升级重复踩坑。

## 4. 识别“像升级问题、实际是代码竞态”

以下组合高度可疑，优先按并发问题排查：

- 日志出现 `[!!!Xxx@hash=>...!!!]`；
- 异常为 `com.alibaba.fastjson.JSONException: toJSONString error`；
- 位置是 `Domain.toString()` / `Entity.toString()`；
- 同一对象被 `Agent.submit`、线程池、`@Async`、MQ 异步处理后又被打日志；
- 异步线程继续 `put` 同一个 `Map` 或修改对象字段。

核查步骤：

1. 查提交异步任务后是否继续 `log.info(..., 同一个对象)`；
2. 查异步方法是否修改入参对象或其内部 `Map`；
3. 对照日志时间线：日志打印时刻与异步线程 DB/发送日志是否交错；
4. 看成功日志是否出现“部分字段已补、部分字段还没有”的半更新状态；
5. 对照 fastjson1/fastjson2 源码：
   - 两者都遍历 `map.entrySet()`，并发修改都会触发 `ConcurrentModificationException`；
   - fastjson2 兼容包会包成 `JSONException("toJSONString error", cause)`，fastjson1 1.2.83 则不包装、直接抛出。

## 5. 结论分级与输出

结论必须区分：

- **已确认事实**：来自本轮日志/代码/DB/源码，给出时间、容器、trace、原文片段；
- **推断**：如内层 cause 未打印时，基于异步代码时序推断为并发修改，标注置信度；
- **待确认项**：无容器日志的项目、无堆栈的 NPE、未解密的历史报文等。

输出建议包含：

1. 查询窗口、环境、覆盖容器、查询完整度（`complete` / `rows_truncated`）；
2. 直接特征命中及误报排除（如 gos Dubbo 元数据、cdp-base Jackson 解析 502 HTML）；
3. 存量 WARN/ERROR 分类归因（按应用列出 ERROR/WARN 数量、原因、是否升级前旧噪声）；
4. 已定位根因的命中项：完整证据链、首次出现时间、升级前后对比、影响分析和修复建议；
5. 数量类结论：全量 `agg` 结果优先；若使用 1 分钟抽样等方式粗估，必须标明抽样方法、时间点和“粗估”；
6. 未覆盖/无法归因项及后续动作。

## 6. 修复建议的优先级

定位到问题后按以下顺序给建议：

1. **P0 修根因**：例如异步提交前深拷贝，避免日志线程与异步线程共享可变对象；或改为提交前/异步完成后打日志。
2. **P1 对象自身兜底**：`Domain` / `Entity` 的 `toString()` 捕获 `Throwable`，输出类名 + cause 链，保证 `toString()` 不抛异常。
3. **P2 日志组件兜底**：`MaskParameterizedMessage` 的异常分支输出 cause 链，覆盖非 `Domain` / `Entity` 对象的 `toString()` 异常。
   - P1/P2 只提升可观测性，不解决并发修改根因，不能替代 P0。
   - 不要在 `toString()` 或日志组件里调用 logger（递归风险）；不要默认输出完整堆栈，必要时截断或加开关。

## 7. 常见案例对照

| 现象 | 判断 |
|---|---|
| `com.alibaba.fastjson.JSONException: toJSONString error` + `[!!!Xxx@hash=>...!!!]` | 不是业务报错，可能是 `toString()` 序列化失败被日志组件兜底；继续查 cause 和共享对象 |
| 日志里 `JSONObject` 出现在 Dubbo metadata | 只是方法参数类型描述，不是异常 |
| `JsonParseException` 堆栈在 `ObjectMapper.readTree` / `StarRocks...` | Jackson 解析外部响应（如 502 HTML），与 fastjson 无关 |
| `JSON.parseObject` 报 JSON 语法错误 | 入参格式问题，需看原始报文；不等于 `Domain.toString()` 系列问题 |
| `crs` 回调 `BusinessException` + nack | 渠道业务失败，检查回调内容是否 `state=FAIL`，与 JSON 库无关 |
| `hub` 反复 NPE 且无堆栈 | JVM fast-throw 省略堆栈，需查 trace/历史数据/代码；不要直接归因 fastjson |
| WARN `格式化属性:xxx发生异常！source=null, target=java.lang.NullPointerException` | 可能是 `JSONPath.eval(null)` 在 fastjson2 中抛 NPE（fastjson1 返回 null），被业务 catch 后吞掉；检查升级前后首次出现时间及字段 null vs 缺失的影响 |
| 升级后每天 00:0x 规律出现同一 WARN | 结合定时任务/调度触发源确认，不只看时间规律就下结论 |

## 8. 一句话版本

**先全量扫直接特征和类加载错误，再对存量 ERROR 和 WARN 逐类归因；用升级前后对比和首次出现时间确认归因；命中真实 JSON 异常或静默语义变化时，拉同 trace 跨服务上下文 + 读业务/公共包/依赖源码 + 检查异步共享对象和字段形态变化，并用旧版本源码对照判断是否新引入。不要只看报错文本，也不要只靠关键词 0 命中下“没问题”的结论。**
