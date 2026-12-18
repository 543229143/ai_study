# 20261130 安全升级

## 1. 简单需求

1. **背景**：本次安全升级覆盖三个组件：
   - `com.alibaba:fastjson` **1.x**（1.2.75、1.2.83 等全部 1.x 版本，autoType 反序列化 RCE）；
   - `log4j:log4j` **≤ 1.2.17**（1.x 已 EOL，CVE-2019-17571 等）；
   - `org.apache.logging.log4j:log4j-core` **< 2.17.0**（Log4Shell 及后续 CVE）。
2. **目标版本**：
   - `fastjson` → **2.0.66**（fastjson1 兼容包）；
   - `log4j:log4j` ≤ 1.2.17 → 移除；
   - `log4j-core` → **最低 2.17.0**（`log4j-api` 与 core 版本保持一致）；高于 2.17.0 同样满足要求。
3. **分支**：所有项目统一使用固定分支名 **`feature_261124_fastjson`**，不得按项目另起名称；`sole/framework` 基于 `master`，其余基于 `preview`。
4. **范围**：清单共 38 个项目。
5. **负责人**：见下表。
6. **完成标准**：分支合入；依赖树生效版本达标；`BOOT-INF/lib` 中 jar 版本达标。

## 2. 上线追踪表

> 更新时间：2026-11-30

| # | 项目 | 负责人 | dev已部署 | sit已部署 | 说明 |
|---|---|---|---|---|---|
| 1 | acc/ams | 赵鑫 | 已部署 | 已部署 |  |
| 2 | acc/lcs | 赵鑫 | 已部署 | 已部署 |  |
| 3 | bop/widek | 赵鑫 | 已部署 | 已部署 |  |
| 4 | dam/bcs | 尤东良 |  |  |  |
| 5 | dam/cis | 赵鑫 | 已部署 | 已部署 |  |
| 6 | dam/cos | 赵鑫 | 已部署 | 已部署 |  |
| 7 | dam/hub | 赵鑫 | 已部署 | 已部署 |  |
| 8 | dam/lps | 赵鑫 | 已部署 | 已部署 |  |
| 9 | dam/mds | 尤东良 |  |  |  |
| 10 | dam/tds | 赵鑫 | 已部署 | 已部署 |  |
| 11 | dap/bds | 赵鑫 | 已部署 | 已部署 |  |
| 12 | dap/crs | 尤东良 |  |  |  |
| 13 | dap/hover | 赵鑫 | 已部署 | 已部署 |  |
| 14 | dap/zlist | 尤东良 |  |  |  |
| 15 | risk/apv | 龙伟 |  |  |  |
| 16 | risk/des | 龙伟 |  |  |  |
| 17 | risk/dps | 龙伟 |  |  |  |
| 18 | risk/rds | 龙伟 |  |  |  |
| 19 | sole/framework | 赵鑫 | 已部署 | 已部署 | 库项目，部署指发版并 install |
| 20 | support/abs | 尤东良 |  |  |  |
| 21 | support/brg | 赵鑫 | 已部署 | 已部署 |  |
| 22 | support/cbg | 赵鑫 | 已部署 | 已部署 |  |
| 23 | support/ccs | 赵鑫 | 已部署 | 已部署 |  |
| 24 | support/chg | 赵鑫 | 已部署 | 已部署 |  |
| 25 | support/clg | 赵鑫 | 已部署 | 已部署 |  |
| 26 | support/cns | 赵鑫 | 已部署 | 已部署 |  |
| 27 | support/css | 赵鑫 | 已部署 | 已部署 |  |
| 28 | support/fms | 赵鑫 | 已部署 | 已部署 |  |
| 29 | support/goa | 赵鑫 | 已部署 | 已部署 |  |
| 30 | support/goc | 赵鑫 | 已部署 | 已部署 |  |
| 31 | support/goh | 赵鑫 | 已部署 | 已部署 |  |
| 32 | support/gos | 赵鑫 | 已部署 | 已部署 |  |
| 33 | support/ics | 赵鑫 | 已部署 | 已部署 |  |
| 34 | support/mail-support | 赵鑫 | 已部署 | 已部署 |  |
| 35 | support/trs | 赵鑫 | 已部署 | 已部署 |  |
| 36 | market/market | 赵鑫 | 已部署 | 已部署 |  |
| 37 | market/scs | 赵鑫 |  |  | `scs-service` 直接声明 1.2.83 → 2.0.66；已合入 dev/sit，待部署 |
| 38 | market/sds | 赵鑫 |  |  | 仅经 sole-api 传递；`sds-service` 显式声明 2.0.66；已合入 dev/sit，待部署 |

## 3. fastjson 升级：场景与技巧

### 3.1 四类场景

| 场景 | 处理 |
|---|---|
| 只经 `sole-api` 传递 | sole < 1.0.25：service 显式声明 `fastjson:2.0.66`；sole ≥ 1.0.25：sole 升 `1.0.28` 后抬 `sole.version` |
| 已有直接声明（1.2.75 / 1.2.83 / 2.0.50） | 属性或字面量直接改 2.0.66 |
| 经其他 api 传递（mds-api 等） | 不接受传递，service 显式声明 fastjson |
| 直接使用 fastjson2（如 2.0.48） | 同步升 2.0.66，否则“就近优先”会盖掉兼容包传递的 2.0.66 |

### 3.2 踩过的坑

- **第三方 api 的 fastjson2 版本会就近胜出**：必须显式声明 `fastjson2:2.0.66`，否则内核版本回退。
- **日期格式默认值变了**：未显式配置时需 `setDateFormat(null)`，否则 `Date` 从时间戳变成字符串。
- **`JSONReader.close()` 在 2.x 抛 IOException**：调用方改用 `closeQuietly`。
- **import 的 spring-boot BOM 属性覆盖不生效**：sole 的 log4j 2.12.1 就是这个原因，必须在 `dependencyManagement` 里显式锁版本。

## 4. 语法清单与兼容性对照

> 数据源：27 个业务仓库 `src/main/java` 静态扫描 + `Sample.java` 在 1.2.75 / 1.2.83 / 2.0.50 / 2.0.66 四个版本下的输出 diff（样例见 `logs/fastjson-sample/`）。

### 4.1 语法清单（按类别归并）

| 类别 | 主要 API | 规模 |
|---|---|---|
| 反序列化 | `JSON.parseObject/parseArray/parse`、`JSON.parseObject(String, Feature.OrderedField)`、`JSONObject.parseObject/parseArray/parse`、`JSONObject.parseObject(String, TypeReference)`、`JSONArray.parse*`、`TypeReference`、`ParameterizedTypeImpl` | ~2600 处 |
| 序列化 | `JSON.toJSONString`（含 `SerializerFeature`）、`toJSONStringWithDateFormat`、`toJSONBytes`、`toJSON`、`JSONObject/JSONArray.toJSONString` | ~2570 处 |
| 容器与转换 | `new JSONObject/JSONArray`、`toJavaObject`（实例/静态）、`toJavaList`、`getInnerMap`、`getBigDecimal`、`fluentPutAll`、`getString/getInteger/getLong/getDouble/getFloat/getBoolean/getDate/getJSONObject/getJSONArray/getObject(String,Class/TypeReference)` | ~250 处 |
| 注解 | `@JSONField(name/format/serialize/alternateNames/serializeUsing/deserializeUsing)`、`@JSONType(naming)` | ~3900 处 |
| 特性与过滤器 | `SerializerFeature.*`、`SimplePropertyPreFilter`、自定义 `ObjectSerializer`/`ObjectDeserializer` | ~30 处 |
| Spring 集成 | `FastJsonHttpMessageConverter`、`FastJsonConfig` | ~22 处 |
| 流式解析 | `JSONReader` | 3 处 |
| fastjson2 直用 | `com.alibaba.fastjson2.*`（JSON/JSONObject/JSONField/DateUtils） | 37 处 |
| 未使用 | `ParserConfig`、`autoType`、`WriteClassName`、`JSONPath`、`JSONValidator` | 0 |

### 4.2 兼容性对照（只列有差异项）

| API / 场景 | 1.x 行为 | 2.0.66 行为 | 结论 | 处理方式 |
|---|---|---|---|---|
| `JSONReader.close()` | 不声明受检异常 | `throws IOException` | 源码不兼容 | 调用方改为 `closeQuietly()` 或 try-with-resources |
| `toJSONStringWithDateFormat` + `@JSONField(format)` | 全局格式覆盖字段注解 | 字段注解优先 | 有差异，但方法无调用 | 不处理 |
| 循环引用（对象图成环） | `$ref":".."` | `$ref":"$"` | 差异（异常数据） | 不处理 |
| `JSON.parse("1E-8")` | `BigDecimal` | `Double` | 类型差异 | 业务金额为普通小数，不触发 |
| `BigDecimal` 序列化 `1E-8` | 科学计数 `1E-8` | 普通小数 `0.00000001` | 表示差异 | 同上 |
| `FastJsonHttpMessageConverter` 默认日期 | `null` → 时间戳 | `yyyy-MM-dd HH:mm:ss` | 有差异 | 未显式配置时需 `setDateFormat(null)` 保持时间戳 |

### 4.3 项目级 API Demo 复核（2026-12-16）

按赵鑫负责的 27 个项目、`feature_261124_fastjson` 分支逐个生成并运行项目级 demo，覆盖以下 API 并确认 1.2.83 与 2.0.66 输出一致（已知差异项除外，见上表）：

- 反序列化：`JSON.parseObject(String,Class/TypeReference)`、`JSON.parseObject(String, Feature.OrderedField)`、`JSONObject.parseObject(String,TypeReference)`、`JSON.parseArray`、`JSONArray.parseArray/parseObject`、`ParameterizedTypeImpl`
- 容器读取/转换：`getString/getInteger/getLong/getDouble/getFloat/getBoolean/getDate/getJSONObject/getJSONArray/getObject(String,Class/TypeReference)/getBigDecimal/getInnerMap/fluentPutAll/toJavaList/toJavaObject`（含静态 `JSONObject.toJavaObject(Object,Class)`）
- 注解/特性：`@JSONField(name/format/serialize=false/alternateNames/serializeUsing/deserializeUsing/serialzeFeatures)`、`@JSONType(naming=CamelCase/SnakeCase)`、`SerializerFeature.*`、`ValueFilter`、`ObjectSerializer/ObjectDeserializer`
- `JSONReader.close()`：goa 源码不兼容，`GrayConfigParser` 已用 `closeQuietly` 适配
- fastjson2 直用（hub/clg/goa/trs/market）：2.0.48 与 2.0.66 输出一致
- `Feature.OrderedField` 说明：保留 JSON 原文 key 顺序，如输入 `{"b":1,"a":2}` 输出 key 顺序 `[b, a]`，不是按字母排序（css `RenderConfigValidator` 使用）

汇总与各项目 demo 结果见 `logs/fastjson-project-demos/README.md`。
