# fastjson 升级 2.0.66 执行记录

> 创建时间：2026-11-24
> 关联需求文档：[fastjson升级2.0.66-需求文档.md](./fastjson升级2.0.66-需求文档.md)
> 目标：service/boot 模块 `com.alibaba:fastjson` 为 **2.0.66**，无 1.2.x；13 个 `*-api` 库模块（cis/cns/css/fms/goh/hub/lps/tds/hover/goc/mail-support/brg/trs）保持 1.2.83（库模块，不进 boot jar）；`ics-api` 为 fastjson2 2.0.65。
> 分支：`feature_261124_fastjson`（`sole/framework` 基于 master），已合入 `dev`。

## 1. 项目执行表

> 下表为终态（`dev`）：fastjson 版本为各仓库 service/boot 模块的生效版本。
> 「sole 处理」= 升级的填跨度（如 1.0.27 → 1.0.28）；未升级的填「保持 x.x.x」。
> 「是否兼容」= fastjson 兼容性结论，详见 §3。

| # | 项目 | 远程分支 | 本地路径 | fastjson版本 | sole 处理 | 是否兼容 | 是否修改完毕且编译通过 | 改动说明                                                                                                                                                                          |
|---|---|---|---|---|---|---|---|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1 | acc/ams | preview | `inner/ams` | 2.0.66 | 1.0.27 → 1.0.28 | 是 | 是 | 仅经 sole-api 传递；删除未使用的 `fastjson.version` 属性                                                                                                                                   |
| 2 | acc/lcs | preview | `inner/lcs` | 2.0.66 | 1.0.27 → 1.0.28 | 是 | 是 | 仅经 sole-api                                                                                                                                                                   |
| 3 | bop/widek | preview | `inner/widek` | 2.0.66 | 保持 1.0.27 | 是（已修复 dateFormat 差异） | 是 | 根属性 + `widek-sec`/`widek-svc` 两处声明同时改为 2.0.66；`widek-svc` 额外显式声明 `fastjson2`（mds-api 传递 2.0.26 会被就近选中）；`ConverterConfig` 补 `setDateFormat(null)`，避免 2.x 默认日期格式把 Date 从时间戳变字符串 |
| 4 | dam/cis | preview | `inner/cis` | 2.0.66 | 保持 1.0.22 | 是 | 是 | `cis-service` 显式声明 fastjson                                                                                                                                                   |
| 5 | dam/cos | preview | `market/cos` | 2.0.66 | 保持 1.0.22 | 是 | 是 | 根 `dependencyManagement` 直接改；`cos-service` 生效                                                                                                                                 |
| 6 | dam/hub | preview | `inner/hub` | 2.0.66 | 保持 1.0.22 | 是 | 是 | `hub-service` 直接声明 + 显式 `fastjson2`（mds-api 传递 2.0.26）                                                                                                                        |
| 7 | dam/lps | preview | `inner/lps` | 2.0.66 | 保持 1.0.27 | 是（1 项输出差异，但方法无调用） | 是 | `lps-service` 直接声明 + 显式 `fastjson2`（mds-api 传递 fastjson2 2.0.26）；`BeanToMapUtil.convertBeanToMapByJsonWithDatePattern` 存在日期格式差异，但**全仓无调用**，实际无影响                              |
| 8 | dam/tds | preview | `inner/tds` | 2.0.66 | 保持 1.0.22 | 是 | 是 | `tds-service` 直接声明                                                                                                                                                            |
| 9 | dap/bds | preview | `market/bds` | 2.0.66 | 保持 1.0.22 | 是 | 是 | 根 `dependencyManagement` 直接改                                                                                                                                                  |
| 10 | dap/hover | preview | `inner/hover` | 2.0.66 | 保持 1.0.22 | 是 | 是 | `hover-service` 直接声明                                                                                                                                                          |
| 11 | sole/framework | master（基线，无 preview） | `sole/framework` | 2.0.66 | 发布 1.0.28 | 是 | 是 | `feature_261124_fastjson` 升到 `1.0.28-sole-RELEASE`，`<fastjson.version>` 改 2.0.66，已 install/deploy 到私服；`origin/master` 未合入                                                     |
| 12 | support/brg | preview | `market/brg` | 2.0.66 | 保持 1.0.22 | 是 | 是 | sole-api + mds-api 并存，按显式声明处理：`brg-service` 加 `fastjson`/`fastjson2`                                                                                                          |
| 13 | support/cbg | preview | `inner/cbg` | 2.0.66 | 无 sole | 是 | 是 | 属性 2.0.50→2.0.66，无代码改动                                                                                                                                                        |
| 14 | support/ccs | preview | `inner/ccs` | 2.0.66 | 1.0.26 → 1.0.28 | 是 | 是 | 仅经 sole-api                                                                                                                                                                   |
| 15 | support/chg | preview | `inner/chg` | 2.0.66 | 无 sole | 是 | 是 | 属性 2.0.50→2.0.66                                                                                                                                                              |
| 16 | support/clg | preview | `inner/clg` | 2.0.66 | 无 sole | 是 | 是 | 属性 2.0.50→2.0.66；含 fastjson2 API                                                                                                                                              |
| 17 | support/cns | preview | `market/cns` | 2.0.66 | 保持 1.0.22 | 是 | 是 | `cns-service` 显式声明 fastjson                                                                                                                                                   |
| 18 | support/css | preview | `inner/css` | 2.0.66 | 保持 1.0.22 | 是 | 是 | `css-service` 显式声明 fastjson                                                                                                                                                   |
| 19 | support/fms | preview | `inner/fms` | 2.0.66 | 保持 1.0.22 | 是 | 是 | 原 1.2.75 声明已注释；`fms-service` 显式声明 fastjson                                                                                                                                    |
| 20 | support/goa | preview | `inner/goa` | 2.0.66 | 1.0.27 → 1.0.28 | 是（需适配） | 是 | 仅经 sole-api + 直接 `fastjson2:2.0.48`→2.0.66；`JSONReader.close()` 在 2.x 抛 IOException，`GrayConfigParser` 已加 `closeQuietly`                                                      |
| 21 | support/goc | preview | `inner/goc` | 2.0.66 | 保持 1.0.22 | 是（需清理配置注释） | 是 | `goc-service` 直接声明；dev 部署后因 Nacos `hubChannelConfig.json` 中「对象末尾的 `//` 注释」在 2.x `TypeReference` 解析下失败而启动不起来，处理方式见 §3                                                                                                                                                            |
| 22 | support/goh | preview | `market/goh` | 2.0.66 | 保持 1.0.22 | 是 | 是 | `goh-service` 显式声明 fastjson 2.0.66，并从 `nacos-config-spring-boot-starter` 排除传递的旧版 fastjson                                                                                                                                                |
| 23 | support/gos | preview | `inner/gos` | 2.0.66 | 1.0.26 → 1.0.28 | 是 | 是 | 仅经 sole-api；`gos-web` parent 仍指 `1.0.1-gos-RELEASE`，已在 `gos-web` 本地覆盖 `sole.version`                                                                                          |
| 24 | support/ics | preview | `inner/ics` | 2.0.66（service 显式）；`ics-api` fastjson2 2.0.65 | 保持 2.0.0 | 是 | 是（ETTI 构建通过） | `ics-service` 显式声明 `fastjson`/`fastjson2` 2.0.66，覆盖 sole-core 2.0.0 传递的 1.2.83；兼容 css-api 的 1.x 注解；已部署 `xr-ics-service:dev-56`                                                |
| 25 | support/mail-support | preview | `inner/mail-support` | 2.0.66 | 保持 1.0.21 | 是 | 是 | `mail-support-service` 直接声明 1.2.75→2.0.66                                                                                                                                     |
| 26 | support/trs | preview | `market/trs` | 2.0.66 | 保持 1.0.22 | 是 | 是 | sole-api + mds-api 并存，`trs-service` 显式声明 `fastjson`/`fastjson2`                                                                                                               |
| 27 | market/scs | preview | `market/scs` | 2.0.66 | 保持 1.0.22 | 是（代码 0 处引用） | 是 | `scs-service` 直接声明 `1.2.83` → `2.0.66`；已基于 `origin/preview` 建 `feature_261124_fastjson`、commit `634d7a1` 并 push；已合入 dev (`e7c091b`)、sit (`4b0cb99`) 并 push，待部署 |
| 28 | market/sds | preview | `market/sds` | 2.0.66 | 保持 1.0.22 | 是（代码 0 处引用） | 是 | 仅经 sole-api 传递，`sds-service` 显式声明 `fastjson:2.0.66`；已基于 `origin/preview` 建 `feature_261124_fastjson`、commit `842f81c` 并 push；已合入 dev (`5c327ea`)、sit (`044dbdb`) 并 push，待部署 |

## 2. 语法清单

> 规则：按「版本 + 语法」去重，一行一条；应用与出现次数另列，便于核对改动覆盖。
> 扫描范围：27 个业务仓库的 `src/main/java`（ics、scs、sds 0 处引用；`sole/framework` 为框架自身）；出现次数为静态 grep 计数，含极少量注释行。

| fastjson 版本 | 语法 / API | 使用应用 | 出现次数 | 备注 |
|---|---|---|---|---|
| 1.2.75/1.2.83 | `JSON.parseObject(String, Class)` / `(String, TypeReference)` | ams, brg, ccs, cis, cns, cos, css, fms, goa, goc, goh, gos, hover, hub, lcs, lps, mail-support, tds, trs, widek | 1195 | 主要反序列化入口；另有 2 处 `JSON.parseObject(String, Feature.OrderedField)`（css/cns）与 `JSON.parseObject(byte[], Class)` |
| 1.2.75/1.2.83 | `JSON.parseArray(String, Class)` | ams, ccs, cis, cns, cos, css, goc, gos, hover, hub, lcs, lps, tds, widek | 116 | |
| 1.2.75/1.2.83 | `JSON.parse(String)`（无目标类型） | cis, css, gos, lps, trs, widek | 26 | 返回 `JSONObject`/`JSONArray`，不做 autoType |
| 1.2.75/1.2.83 | `JSON.toJSONString(Object[, SerializerFeature...])` | ams, bds, brg, ccs, cis, cns, cos, css, fms, goa, goc, goh, gos, hover, hub, lcs, lps, tds, trs, widek | 1876 | |
| 1.2.75/1.2.83 | `JSON.toJSONStringWithDateFormat(Object, String)` | lps | 1 | `BeanToMapUtil`，全仓无调用 |
| 1.2.75/1.2.83 | `JSON.toJSONBytes` / `JSON.toJSON` | cns, cos, goa, lps, widek | 12 | |
| 1.2.75/1.2.83 | `JSONObject.parseObject(String, Class)` / `(String, TypeReference)` | ams, brg, ccs, cis, cns, cos, css, goa, goc, goh, gos, hover, hub, lcs, lps, tds, widek | 657 | |
| 1.2.75/1.2.83 | `JSONObject.parseArray(String, Class)` | cos, hub, lcs, lps | 20 | |
| 1.2.75/1.2.83 | `JSONObject.parse(String)` | goa, widek | 3 | |
| 1.2.75/1.2.83 | `JSONObject.parseObject(String, TypeReference)` | cos, goa, goc, hub, lps 等 | 多项目 | 泛型反序列化入口，与 `JSON.parseObject(String, TypeReference)` 均需验证 |
| 1.2.75/1.2.83 | `JSONArray.parseArray(String[, Class])` | cos, hub, lps, widek | 12 | |
| 1.2.75/1.2.83 | `JSONArray.parseObject(String, Class)` | widek | 1 | |
| 1.2.75/1.2.83 | `JSON.parseObject(String, Feature.OrderedField)` | css | 1 | 保留 JSON 原文 key 顺序；如输入 `{"b":1,"a":2}` 输出顺序 `[b, a]`，不是按字母排序 |
| 1.2.75/1.2.83 | `JSONObject.toJSON(Object)` | widek, cns | 4 | |
| 1.2.75/1.2.83 | `JSONObject.toJSONString(Object)` | ams, ccs, cis, cns, cos, goa, goc, goh, gos, hover, hub, lcs, lps, tds, trs, widek | 679 | 数量仅次于 `JSON.toJSONString` |
| 1.2.75/1.2.83 | `JSONArray.toJSONString(Object)` | lcs, lps | 3 | |
| 1.2.75/1.2.83 | `JSONObject.toJavaObject(Class)` / `JSONObject.toJavaObject(Object, Class)` | cis, gos, tds, widek, hub | 6+ | 同时有实例方法与静态 `JSONObject.toJavaObject(Object, Class)`（gos `AmapFacadeImpl`） |
| 1.2.75/1.2.83 | `JSONObject` 容器读取：`getLong/getDouble/getFloat/getBoolean/getDate/getJSONArray/getObject(String,Class/TypeReference)` | ams, lcs, widek, cis, cos, hub, lps, cns, css, brg, goa, goc, goh, gos 等 | 多项目 | 常规容器操作；另有 `getString/getInteger/getJSONObject`，均需保持 1.x 语义；`getObject` 覆盖 Class 与 TypeReference 两种重载 |
| 1.2.75/1.2.83 | `JSONArray.toJavaList(Class)` | cos, gos, hover, lps | 8 | hover 3 处为注释行；cos/lps 为实际调用 |
| 1.2.75/1.2.83 | `JSONObject.fluentPutAll(JSONObject)` | ams, lcs | 3 | extention 合并回写 |
| 1.2.75/1.2.83 | `JSONObject.getInnerMap()` | ams, lcs, goc | 3 | |
| 1.2.75/1.2.83 | `JSONObject.getBigDecimal(String)` | lps | 7 | |
| 1.2.75/1.2.83 | `new JSONObject()` / `new JSONObject(Map)` | ams, bds, brg, ccs, cis, cns, cos, css, goa, goc, goh, gos, hub, lcs, lps, tds, widek | 227 | |
| 1.2.75/1.2.83 | `new JSONArray()` | gos, hub, widek | 4 | |
| 1.2.75/1.2.83 | `ParameterizedTypeImpl` + `JSON.parseObject(String, Type)` | goa, goc | 65 | 嵌套泛型类型构造；goc 为 `new ParameterizedTypeImpl(new Type[]{responseClass}, null, responseClass)` |
| 1.2.75/1.2.83 | `SimplePropertyPreFilter`（include/exclude） | hover, cns | 2 | 序列化字段过滤 |
| 1.2.75/1.2.83 | 自定义 `ObjectSerializer` / `ObjectDeserializer`（`JSONSerializer`/`SerializeWriter`/`DefaultJSONParser`） | fms, cos, hub | 9 | `UrlMaskSerializer`、`AmountDeserializer`、`ChannelBizDataSerializer` |
| 1.2.75/1.2.83 | `TypeReference<T>` | ams, brg, ccs, cis, cns, cos, css, fms, goa, goc, goh, gos, hub, lcs, lps, mail-support, tds, trs, widek | 574 | 泛型反序列化 |
| 1.2.75/1.2.83 | `@JSONField(name/format)` | ams, brg, cos, css, fms, goa, goc, gos, hub, lcs, lps, tds, trs, widek | 3908 | goa 占 2638；另含 `serialize=false` 9 处、`alternateNames` 8 处、`serializeUsing`/`deserializeUsing` 7 处、`serialzeFeatures` 1 处 |
| 1.2.75/1.2.83 | `@JSONType(naming = PropertyNamingStrategy.SnakeCase/CamelCase)` | gos | 14 | 字段命名策略 |
| 1.2.75/1.2.83 | `SerializerFeature.*` | brg, fms, goa, goc, goh, gos, hub, lcs, widek | 19 | SortField/MapSortField/WriteMapNullValue/WriteNullStringAsEmpty/PrettyFormat/WriteDateUseDateFormat/SkipTransientField/IgnoreNonFieldGetter/DisableCircularReferenceDetect；gos 定义了 `ValueFilter` 但未使用 |
| 1.2.75/1.2.83 | `FastJsonHttpMessageConverter` | brg, goa, widek | 9 | Spring MVC 消息转换器 |
| 1.2.75/1.2.83 | `FastJsonConfig`（`setDateFormat`/`setSerializerFeatures`/`setSupportedMediaTypes`/`setDefaultCharset`） | brg, goa, widek | 13 | widek 需显式 `setDateFormat(null)` 保持 1.x 时间戳输出 |
| 1.2.75/1.2.83 | `JSONReader`（流式解析） | goa | 3 | `GrayConfigParser` |
| 2.0.48/2.0.50 | 上述 1.x 兼容包 API | cbg, chg, clg | 41 | 已在兼容包上，仅抬版本 |
| 2.0.26/2.0.48 | `com.alibaba.fastjson2.*`：`JSON`、`JSONObject`、`annotation.JSONField`、`util.DateUtils.parseDate` | hub, goa, clg, trs | 37 | hub 多处 `DateUtils.parseDate`；升级后统一为 2.0.66 |

> 文本形态补充：配置/报文里的 `//` 行注释不在 API 清单内，但会走 `parseObject(String, TypeReference)` 的解析路径。goc 的 Nacos 配置 `hubChannelConfig.json` 有 3 行位于「对象末尾」的注释（`HUB_HENGXIAOHUA`），2.0.66 下解析失败，详见 §3。

> 未使用：`ParserConfig`/`autoType`/`SerializerFeature.WriteClassName`/`JSONPath`/`JSONValidator`（grep 命中的 `autoType`、`ParserConfigurationException` 均为业务字段名或 JDK 类，不是 fastjson API）。
>
> `JSONObject`/`JSONArray` 的常规实例读写（`getString`/`getInteger`/`getLong`/`getDouble`/`getFloat`/`getBoolean`/`getDate`/`getJSONObject`/`getJSONArray`/`getObject`/`getBigDecimal`/`put`/`fluentPut`/`fluentPutAll`/`getInnerMap`/`add`/`toJavaList`/`toJavaObject`）属通用容器操作，已用 `Sample7` 与逐项目 demo 验证 1.2.83 与 2.0.66 一致；`getBigDecimal` 在 `1E-8` 指数写法下存在表示差异，见 §3 对照。
>
> **补充验证（2026-12-16）**：按赵鑫负责的 27 个项目（`feature_261124_fastjson` 分支）逐个生成项目级 demo 并复跑，覆盖 `Feature.OrderedField`、`JSONReader.close()`、`ParameterizedTypeImpl`、`JSONObject.getInnerMap/fluentPutAll/getBigDecimal`、`JSONArray.toJavaList`、容器读取、`@JSONField` 各属性及 `SerializerFeature` 等；除 `FastJsonHttpMessageConverter` 默认日期格式、`toJSONStringWithDateFormat` 死代码两类已知差异外，其余 API 输出均与 1.2.83 一致（goa `JSONReader.close()` 已由 `closeQuietly` 适配）。demo 与汇总见 `logs/fastjson-project-demos/README.md`。

## 3. 兼容性对照

> 判定三层：编译（API 是否存在）、输出（序列化结果是否一致）、行为（反序列化/异常/autoType）。
> 验证方式：① `javap` 校验 2.0.66 兼容包中类/方法是否存在；② 同一份 `Sample.java`（覆盖上表全部 API）分别用 1.2.75、1.2.83、2.0.50、2.0.66 编译运行，逐行 diff 输出。样例与各版本输出见 `logs/fastjson-sample/`（`Sample.java`、`r_1.2.75.txt`、`r_1.2.83.txt`、`r_2.0.50.txt`、`r_2.0.66.txt`）。

| fastjson 版本 | 语法 / API | 1.x 行为 | 2.0.66 行为 | 是否兼容 | 说明 |
|---|---|---|---|---|---|
| 1.2.75/1.2.83 → 2.0.66 | 包名 / 类名（`com.alibaba.fastjson.*`） | — | — | 兼容 | 兼容包坐标与包名不变；`javap` 确认 `JSON`/`JSONObject`/`JSONArray`/`TypeReference`/`JSONReader`/`ParserConfig`/`SerializerFeature`/`FastJsonHttpMessageConverter` 均存在 |
| 1.2.75/1.2.83 → 2.0.66 | `JSON.toJSONString(bean)`、`SortField`、`MapSortField`、`WriteMapNullValue`、`WriteNullStringAsEmpty`、`WriteDateUseDateFormat`、`PrettyFormat`、`SkipTransientField`、`IgnoreNonFieldGetter`、`DisableCircularReferenceDetect` | 样例 23 行输出 | 与 1.2.83 逐字节一致 | 兼容 | 日期、null、排序、循环引用各场景一致 |
| 1.2.75/1.2.83 → 2.0.66 | `JSON.parseObject/parseArray`、`JSON.parse`、`TypeReference`、`JSONObject.toJavaObject`、`JSONReader`、`JSON.toJSON` | 样例 23 行输出 | 与 1.2.83 逐字节一致 | 兼容 | 反序列化结果、返回类型（`JSONObject`/`JSONArray`）一致 |
| 1.2.75/1.2.83 → 2.0.66 | `ParameterizedTypeImpl`、`SimplePropertyPreFilter`、`@JSONField(serialzeFeatures=...)` | 样例输出 | 与 1.2.83 逐字节一致 | 兼容 | 嵌套泛型解析、字段 include/exclude、`WriteMapNullValue` 行为一致 |
| 1.2.75/1.2.83 → 2.0.66 | `JSONObject.toJSONString`、`JSONArray.toJSONString`、`JSON.parseObject(String, Feature.OrderedField)` | 样例输出与键顺序 | 与 1.2.83 逐字节一致 | 兼容 | `Feature.OrderedField` 保持原 JSON 键顺序（输入 `{"b":1,"a":2}` 输出顺序 `[b, a]`，不是字母序）；css `RenderConfigValidator` 使用该入口 |
| 1.2.75/1.2.83 → 2.0.66 | `JSONReader.close()` | 不声明受检异常 | 声明 `throws IOException` | **源码不兼容** | goa `GrayConfigParser.validateAndParseJson` 两处 `close()` 编译失败；已改为 `closeQuietly()`（底层 `StringReader`，close 不会失败），行为不变 |
| 1.2.75/1.2.83 → 2.0.66 | `JSON.toJSONStringWithDateFormat(bean, fmt)` 与 `@JSONField(format=...)` 同时存在 | 全局 fmt 覆盖字段上的 `@JSONField(format)`：`birthday="2020/01/02"` | 字段 `@JSONField(format)` 优先：`birthday="2020-01-02"`；无注解字段仍用全局 fmt | **有差异，但无实际调用** | 用 lps 实际类 `BeanToMapUtil.convertBeanToMapByJsonWithDatePattern` + 带 `@JSONField(format="yyyy-MM-dd HH:mm:ss")` 的 bean 实测：1.2.83 → `2026/11/24 12:34:56`，2.0.66 → `2026-11-24 12:34:56`；但该方法全仓无调用（死代码），不影响业务 |
| 1.2.75/1.2.83 → 2.0.66 | `JSONObject.parse`、`JSONArray.parseArray/parseObject`、`JSONObject.toJSON`、`JSONObject.parseObject(TypeReference)` | 样例输出 | 与 1.2.83 逐字节一致 | 兼容（限合法 JSON） | `Sample10/13` 覆盖静态变体与 `TypeReference(Type)` 构造；样例均为无注释 JSON，含注释场景见下方两行 |
| 1.2.75/1.2.83 → 2.0.66 | 共享引用 / 循环引用 | 共享引用 `$ref":"$.c1"`；成环时 `$ref":".."` | 共享引用一致；成环时 `$ref":"$"` | **差异（仅成环）** | `Sample11/12`：共享子对象一致；对象图成环时引用路径不同，且 `DisableCircularReferenceDetect` 下 1.x 抛 `StackOverflowError`、2.x 抛 `JSONException`；成环通常属异常数据 |
| 1.2.75/1.2.83 → 2.0.66 | DTO 字段顺序 / 枚举 / 时区 | 字段按字母序；枚举按 `name()`；Date 格式按 JVM 默认时区 | 与 1.2.83 一致 | 兼容 | `Sample8`：声明顺序 z/a/m 输出仍为 a/id/m/z；普通枚举、重写 `toString()` 的枚举、`@JSONField(format)` 在 Asia/Shanghai 与 UTC 下均一致 |
| 1.2.75/1.2.83 → 2.0.66 | **JSON 文本解析**：`JSON.parse("1E-8")` / `JSON.parse("0.00000001")` | `1E-8` → `BigDecimal`；`0.00000001` → `BigDecimal` | `1E-8` → `Double`；`0.00000001` → `BigDecimal` | **有差异（类型）** | `Sample14`：解析方向；`JSON.DEFAULT_PARSER_FEATURE` 两版均 989（含 `UseBigDecimal`），不是配置开关；`getInnerMap`/`getBigDecimal`/`fluentPutAll` 继承该差异 |
| 1.2.75/1.2.83 → 2.0.66 | **Java `BigDecimal` 字段序列化**：`new BigDecimal("0.00000001")` | 写回 `1E-8`（科学计数） | 写回 `0.00000001`（普通小数） | **有差异（表示）** | `Sample9`：序列化方向，值仍是 `BigDecimal`；`0.24000000`、`1E+10`、大整数、`1.0` 一致 |
| 1.2.75/1.2.83 → 2.0.66 | `JSONArray.toJavaList(Class)`、`fluentPutAll` 合并普通小数、`JSONReader` 重复 key | 样例输出 | 与 1.2.83 逐字节一致 | 兼容 | `Sample14`：`toJavaList(Long.class)`、普通小数 `fluentPutAll`、重复 key `[a=1, a=2]` 均一致 |
| 1.2.75/1.2.83 → 2.0.66 | `JSONObject.getInnerMap`、`JSONObject.getBigDecimal` | 普通小数一致；`1E-8` 下 1.x `1E-8` | 普通小数一致；`1E-8` 下 2.x `1.0E-8` | **差异继承自 JSON 文本解析** | `1E-8` 写法触发；业务金额/费率通常为普通小数，不触发 |
| 1.2.75/1.2.83 → 2.0.66 | hub `ChannelBizDataSerializer`（超长字符串截断）、goc `ParameterizedTypeImpl(new Type[]{responseClass}, null, responseClass)` | 样例输出 | 与 1.2.83 逐字节一致 | 兼容 | `Sample14` 实际类验证；goc 构造方式解析结果一致 |
| 1.2.75/1.2.83 → 2.0.66 | `@JSONType(naming = SnakeCase/CamelCase)`（gos 14 个类） | 样例输出 `{"id_card_no":...}` | 与 1.2.83 逐字节一致 | 兼容 | 字段命名策略一致 |
| 1.2.75/1.2.83 → 2.0.66 | `@JSONField(serialize=false / alternateNames / serializeUsing / deserializeUsing)`（fms/gos/goa） | 样例：secret 不输出、`old_name` 可反序列化、自定义 Serializer/Deserializer 生效 | 与 1.2.83 逐字节一致 | 兼容 | 自定义 `ObjectSerializer`/`ObjectDeserializer` 在 2.x 兼容层生效 |
| 1.2.75/1.2.83 → 2.0.66 | `SerializerFeature.IgnoreNonFieldGetter`、`JSON.toJSONBytes`、`JSONObject.parseArray` | 样例输出 | 与 1.2.83 逐字节一致 | 兼容 | |
| 1.2.75/1.2.83 → 2.0.66 | `FastJsonHttpMessageConverter`（brg/goa 显式设 dateFormat，widek 未设） | 1.x `FastJsonConfig.getDateFormat()` 默认 `null` → Date 输出时间戳 | 2.x 默认 `yyyy-MM-dd HH:mm:ss` → Date 输出字符串 | **有差异（已修复）** | 实测 widek 配置：1.2.83 → `1795494896000`，2.0.66 → `"2026-11-24 12:34:56"`；widek 已补 `setDateFormat(null)`，修复后与 1.x 一致；brg/goa 显式设置 `yyyy-MM-dd HH:mm:ss`，两版一致 |
| 2.0.50 → 2.0.66 | 上表 1.x 兼容包 API | 2.0.50 样例 23 行输出 | 与 2.0.66 逐字节一致 | 兼容 | cbg/chg/clg 仅抬版本，无代码改动 |
| 2.0.48 → 2.0.66 | `com.alibaba.fastjson2.JSON`（goa `SignatureUtils`） | 2.0.48 样例输出 | 与 2.0.66 逐字节一致 | 兼容 | `Sample3` 覆盖 `JSON`/`JSONObject`/`DateUtils`/`JSONField` |
| 2.0.26/2.0.48 → 2.0.66 | `fastjson2.JSONObject.parseObject`、`annotation.JSONField`、`util.DateUtils.parseDate` | 2.0.26/2.0.48 样例输出 | 与 2.0.66 逐字节一致（含坏日期异常类型 `DateTimeParseException`） | 兼容 | hub/trs/clg/goa 使用；`DateUtils.parseDate` 各重载均验证 |
| 1.2.75/1.2.83 → 2.0.66 | **JSON 文本中的 `//` 注释：注释位于对象末尾、后面直接 `}`/`},`（对象最后内容）** | 接受，解析正常 | 抛 `com.alibaba.fastjson.JSONException: illegal input, offset 65356, character }, line 300, column 3`（dev 包 2.0.64 报 `input not end, offset 65360`） | **不兼容** | 实测 goc 的 Nacos `hubChannelConfig.json`（95177 字符、62 个渠道）：`HUB_HENGXIAOHUA` 末尾 3 行注释在 1.2.62 下正常，2.0.66 的 `TypeReference<Map>` 入口直接失败 → `NacosJsonConfig` 抛 `RuntimeException` → goc 启动即退出，dev 渠道回调/授信结果推送全断；删掉这 3 行（或整份去注释）后解析出 62 个渠道，恢复正常 |
| 1.2.75/1.2.83 → 2.0.66 | 同上注释但位于对象**中间**（后面还有真实字段） | 接受 | 接受 | 兼容 | `HUB_SHENGBEI` 的 `//"publicKey"` / `//"privateKey"` 属此类，2.x 正常；差异只在「注释是该对象的最后内容」时出现 |
| 1.2.75/1.2.83 → 2.0.66 | **验证口径差异**：同一份文本分别用 `JSON.parseObject(String)`、`JSON.parseObject(String, Map.class)`、`JSON.parse`、`JSON.isValid` 判定 | 全部 OK | 全部 OK，**仅 `parseObject(String, TypeReference)` 与 `JSONObject.parseObject(String, TypeReference)` 失败** | 部分兼容 | 说明只用无目标类型或 `isValid` 做回归会漏掉该差异；兼容性验证必须覆盖 `TypeReference` 泛型入口 |
| — | `ParserConfig` / `autoType` / `WriteClassName` / `JSONPath` | — | — | N/A | 25 个业务仓库均未使用（grep 命中为业务字段名或 JDK 类） |

**样例验证结论**

- `1.2.83` vs `1.2.75`、`2.0.50` vs `2.0.66`：输出完全一致。
- `1.2.75/1.2.83` vs `2.0.66`：基础 Sample 仅 `toJSONStringWithDateFormat` 1 行差异；扩展样例另发现 `1E-8` 解析类型、`BigDecimal` 序列化表示、成环 `$ref` 三处差异，均已在上表说明。
- 其余扩展样例（`Sample2`~`Sample14`、`FmsCheck`、`CosCheck`）：字段顺序、枚举、时区、泛型、自定义序列化器等均一致。
- **补充（2026-12-01，goc dev 实故障）**：同一份含 `//` 注释的配置文本，`JSON.parseObject(String)` / `Map.class` / `JSON.parse` / `JSON.isValid` 在 2.0.66 下都正常，**只有 `TypeReference` 泛型入口**在「注释位于对象末尾」时失败；现有 `Sample*` 未覆盖该场景，说明样例通过 ≠ 线上配置都能解析。
- **仍未覆盖**：具体业务 DTO 的逐类回归（实际注解组合、复杂嵌套泛型、非 String key 的 Map 等）；以及线上 Nacos 配置 / 通道报文中带注释的 JSON 文本（本次已发现 1 例并导致服务不可用）。

## 4. sole 升级兼容性结论（仅 ≥ 1.0.25）

| 仓库 | 跨度 | 结论 | 依据 |
|---|---|---|---|
| ams、lcs、goa | 1.0.27 → 1.0.28 | 兼容 | 仅移除无引用的 `OkHttpAbsClientUtil`；goa 另有 `JSONReader.close()` 适配 |
| ccs、gos | 1.0.26 → 1.0.28 | 兼容 | 移除测试类和旧位置残留类，业务无引用 |

## 5. 备注

### 5.1 验证结果

- `mvn -DskipTests clean compile`：24 个业务仓库全部通过（`sole/framework` 为 `mvn -DskipTests clean install`）。
- `mvn -Dmaven.test.skip=true clean package`：24 个业务仓库全部产出 boot jar；`BOOT-INF/lib` 仅含 `fastjson-2.0.66.jar`、`fastjson2-extension-2.0.66.jar`、`fastjson2-2.0.66.jar`，无 1.2.x。
- 5 个保持 sole 1.0.22 的仓库（cis/cns/css/fms/goh）：boot jar 为 fastjson 2.0.66 + sole 1.0.22，无 1.2.83；`Sole022FastjsonCheck` 验证 1.x API 与 `ResponseUtils.success(...)` 正常。
- `dependency:tree -Dincludes=com.alibaba:fastjson,com.alibaba.fastjson2:fastjson2`：24 个业务仓库的 **service/boot 模块**生效版本均为 `2.0.66`（含 `sole-api` 与 `mds-api` 传递链）；`ics-service` 已构建部署，生效 2.0.66；13 个 `*-api` 库模块（cis/cns/css/fms/goh/hub/lps/tds/hover/goc/mail-support/brg/trs）经旧版 sole-api 仍显示 1.2.83，但库模块不打包依赖，不进 boot jar，不影响运行。
- 5 个仓库的 `src/test` 存在与本次改动无关的 pre-existing **编译**问题（JDK 8 下使用 `InputStream.readAllBytes()`/`Set.of`，或测试引用了 api 中不存在的方法）：`ams`、`widek`、`cis`、`mail-support`、`goa`；`ccs` 是 **surefire 配置写死 `<skipTests>false</skipTests>`**，`-DskipTests` 不生效。以上 6 个仓库打包统一加 `-Dmaven.test.skip=true`，main 代码编译均通过。
- 风险提示：`JSONObject.get("x")` 在指数写法下 1.x 返回 `BigDecimal`、2.x 返回 `Double`；已 grep 无 `(BigDecimal) get(...)` 强转，lcs/tds/hover/widek 的 `instanceof BigDecimal` 分支有 `Number` 兜底，但 lcs 的相等比较对 `Double` 与 `BigDecimal` 可能判为不等，需关注指数写法的数据。
- **配置文本风险（2026-12-01 已实际发生）**：线上 Nacos 配置 / 通道报文里的 JSON 若含 `//` 注释且位于对象末尾，2.x 的 `TypeReference` 解析会直接抛异常；而这类解析多在 `afterPropertiesSet` 等启动路径上，**一个配置项就能把整个服务打死**（goc dev 已连续 24h 启动失败，所有渠道回调中断）。升级后需全量扫描各环境配置的注释类 JSON，并建议把「配置解析失败」从抛异常改为告警 + 降级。

### 5.2 基线（改前）摘要

- 20 个仓库基线生效 `com.alibaba:fastjson:1.2.83`（其中 `ams`/`lcs` 等来自 sole-api；`fms` 的 1.2.75 声明已注释，实际也来自 sole-api）；`mail-support` 为直接声明 `1.2.75`。
- `ics` 基线为 `com.alibaba:fastjson:1.2.83`（`sole-core:2.0.0` 传递）与 `fastjson2:2.0.65`，代码 0 处引用；本次改为 service 显式 2.0.66。
- `cbg`、`chg`、`clg` 基线为 `2.0.50`（直接声明）。
- `widek`、`hub`、`lps`、`brg`、`trs` 同时被 `mds-api` 带入 `fastjson2:2.0.26`（就近选中，会盖掉兼容包传递的 2.0.66），本次已用显式 `fastjson2:2.0.66` 锁定。
- `goa` 直接声明 `fastjson2:2.0.48`，本次同步升到 `2.0.66`。

### 5.3 其他

- `sole/framework` 升 `1.0.28-sole-RELEASE` 后已 `mvn -DskipTests clean install` 到本地仓库，并已 `mvn -DskipTests clean deploy` 到私服 `nexus.xr.releases`；用干净本地仓库 `dependency:get` 验证可拉取，CI/其他机器不再依赖本地 install。
- `market/scs`、`market/sds`（2026-12-17 新增）：均基于 `origin/preview` 建 `feature_261124_fastjson`、commit 并 push，且已合入 `dev` 和 `sit` 并 push；`mvn -pl *-service dependency:tree -Dincludes=com.alibaba:fastjson,com.alibaba.fastjson2:fastjson2` 生效 `fastjson:2.0.66` / `fastjson2:2.0.66`，`mvn -DskipTests clean compile` 通过；尚未做 ETTI dev/sit 部署。
- `ics` 已改为 service 显式 `fastjson`/`fastjson2` 2.0.66；`ics-api` 仍为 fastjson2 2.0.65，代码 0 处 fastjson1 引用。
- 13 个 `*-api` 模块仍有 1.2.83 传递（cis/cns/css/fms/goh/hub/lps/tds/hover/goc/mail-support/brg/trs），均为库模块，不进 boot jar；其中 cis/cns/css/fms/goh 按规则保持 sole 1.0.22，其余 8 个如需彻底清零可升 sole（tds 需先适配泛型）。
- log4j 升级另见《外部攻入视角-漏洞处置清单.md》。

## 6. dev 分支合并记录

> 25 个业务仓库的 `feature_261124_fastjson` 已合入 `dev` 并 push；`sole/framework` 不参与。
> `market/scs`、`market/sds`（2026-12-17 新增）已合入 `dev` 和 `sit` 并 push。
> 冲突规则：`sole.version`、fastjson 相关版本取 `feature_261124_fastjson`；其它版本取 `dev`。

| 项目 | merge commit | 冲突处理                                                                                           |
|---|---|------------------------------------------------------------------------------------------------|
| acc/ams | `b864c27d` | `sole.version` → feature（1.0.28-sole-RELEASE）                                                  |
| acc/lcs | `6cedb828` | `sole.version` → feature（1.0.28-sole-RELEASE）；1 个非 fastjson 版本 → dev                           |
| bop/widek | `95880ce0` | 无冲突                                                                                            |
| dam/cis | `2f7bed81` | 1 个非 fastjson 版本 → decsv                                                                       |
| dam/cos | `7f69c943` | 无冲突                                                                                            |
| dam/hub | `53057ee0` | `fastjson.version` → feature（2.0.66）；1 个非 fastjson 版本 → dev                                    |
| dam/lps | `6ddd9e3b` | `fastjson.version` → feature（2.0.66）；16 个非 fastjson 版本 → dev                                   |
| dam/tds | `9d45bcbd` | 无冲突                                                                                            |
| dap/bds | `f01044a5` | 无冲突                                                                                            |
| dap/hover | `42aff29b` | 3 个非 fastjson 版本 → dev                                                                         |
| support/brg | `3b57af10` | 无冲突                                                                                            |
| support/cbg | `b1daf8b1` | 无冲突                                                                                            |
| support/ccs | `f109b68c` | 无冲突                                                                                            |
| support/chg | `90e9ad49` | 无冲突                                                                                            |
| support/clg | `7b9bec36` | 无冲突                                                                                            |
| support/cns | `e79d7508` | 1 个非 fastjson 版本 → dev                                                                         |
| support/css | `d0535926` | 3 个非 fastjson 版本 → dev                                                                         |
| support/fms | `d77312ab` | 1 个非 fastjson 版本 → dev                                                                         |
| support/goa | `9ffc7e88` | `sole.version` → feature（1.0.28-sole-RELEASE）；4 个非 fastjson 版本 → dev                           |
| support/goc | `53e9d212` | 无冲突                                                                                            |
| support/goh | `95a2c3a6` | 1 个非 fastjson 版本 → dev                                                                         |
| support/gos | `66e61659`（fastjson）+ `792a3fae`（nacos 配置） | `66e61659`：`sole.version` → feature（1.0.28-sole-RELEASE）、1 个非 fastjson 版本 → dev；`792a3fae`：无冲突 |
| support/mail-support | `e88c7e6f` | 1 个非 fastjson 版本 → dev                                                                         |
| support/trs | `9cccd6e7` | 无冲突                                                                                            |
| support/ics | `0c6b090` | 无冲突                                                                                            |
| market/scs | `e7c091b`（dev）+ `4b0cb99`（sit） | 根 `pom.xml` 冲突：`scs.api.version`、`hover.version` 取 dev/sit，fastjson 2.0.66 取 feature |
| market/sds | `5c327ea`（dev）+ `044dbdb`（sit） | 无冲突                                                                                            |

## 7. dev 环境部署记录（ETTI）

> 2026-11-26 ~ 11-27，环境 `dev`（Env-Id 214），发布版本 `1`，构建分支 `dev`。

| 结果 | 服务 |
|---|---|
| 成功（25 个主服务） | ams、lcs、widek-svc、cis、cos、hub、lps、tds、bds、hover、brg、cbg、ccs、chg、clg、cns、fms、goa、goc、goh、mail-support、trs、css、gos、ics |
| 成功（task） | `task-cos-service`、`task-lps-service`（随主服务镜像部署） |
| 未部署 | `gos-web`（按要求跳过） |
