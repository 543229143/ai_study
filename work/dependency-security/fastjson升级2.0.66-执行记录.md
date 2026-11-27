# fastjson 升级 2.0.66 执行记录

> 创建时间：2026-11-24
> 关联需求文档：[fastjson升级2.0.66-需求文档.md](./fastjson升级2.0.66-需求文档.md)
> 目标：全部模块 `com.alibaba:fastjson` 为 **2.0.66**，无 1.2.x 残留；新分支 `feature_261124_fastjson`（`sole/framework` 基于 master）。
> 落地说明：service/boot 模块已全部 2.0.66；8 个 `*-api` 库模块因未升 sole 仍显示 1.2.83（不进 boot jar），详见 §5.4。

## 1. 项目执行表

> 下表为 2026-11-24 在 `feature_261124_fastjson` 分支上的实际执行结果；所有 `dependency:tree` / `compile` / `package` 均在该分支执行（执行前 `git branch --show-current` 已核对）。
> 「是否 stash」= 建新分支前工作区是否有未提交改动，stash 名统一为 `pre_fastjson_261124`（`stash@{0}`）。
> 「是否升级sole版本」= 实际升级时填**升级前的 sole 版本号**；未升级留空。
> 「是否兼容」= fastjson 兼容性结论，详见 §3。

| # | 项目 | 远程分支 | 本地路径 | fastjson版本 | 是否 stash | 是否升级sole版本 | 是否兼容 | 是否修改完毕且编译通过 | 其它说明 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | acc/ams | preview | `inner/ams` | 2.0.66 | 是（2 个文件，`stash@{0}`） | 1.0.27-sole-RELEASE | 是 | 是 | 仅经 sole-api 传递；删除未使用的 `fastjson.version` 属性；sole 兼容性：兼容（1.0.27→1.0.28 仅移除无引用的 sole-web `OkHttpAbsClientUtil`） |
| 2 | acc/lcs | preview | `inner/lcs` | 2.0.66 | 是（2 个文件，`stash@{0}`） | 1.0.27-sole-RELEASE | 是 | 是 | 仅经 sole-api；sole 兼容性：兼容 |
| 3 | bop/widek | preview | `inner/widek` | 2.0.66 | 是（1 个文件，`stash@{0}`） |  | 是（已修复 dateFormat 差异） | 是 | 根属性 + `widek-sec`/`widek-svc` 两处声明同时改为 2.0.66；`widek-svc` 额外显式声明 `fastjson2`（复用根 `<fastjson.version>`，mds-api 传递 2.0.26 会被就近选中）；`ConverterConfig` 补 `setDateFormat(null)`，避免 2.x 默认日期格式把 Date 从时间戳变字符串 |
| 4 | dam/cis | preview | `inner/cis` | 2.0.66 | 否 | 1.0.22-sole-RELEASE | 是 | 是 | 仅经 sole-api；sole 兼容性：兼容（仅移除无引用的 `ContextExecutor`/`ContextSupplier`）；测试代码引用了 cis-api 中不存在的 facade 方法（`queryFaceDetectInfoByUserNoAndDetectType` 等），pre-existing 与本次无关，打包用 `-Dmaven.test.skip=true` |
| 5 | dam/cos | preview | `market/cos` | 2.0.66 | 否 |  | 是 | 是 | 根 `dependencyManagement` 直接改；`cos-api`/`cos-service` 均生效 |
| 6 | dam/hub | preview | `inner/hub` | 2.0.66 | 否 |  | 是 | 是 | `hub-service` 直接声明 + 显式 `fastjson2`（根 `<fastjson.version>` 统一为 2.0.66，mds-api 传递 2.0.26）；`hub-api` 经 sole-api 仍为 1.2.83（库模块，不进 boot jar） |
| 7 | dam/lps | preview | `inner/lps` | 2.0.66 | 是（1 个文件，`stash@{0}`） |  | 是（1 项输出差异，但方法无调用） | 是 | `lps-service` 直接声明 + 显式 `fastjson2`（根 `<fastjson.version>` 统一为 2.0.66，mds-api 2.0.26）；`lps-api` 仍为 1.2.83（库模块）；`BeanToMapUtil.convertBeanToMapByJsonWithDatePattern` 存在日期格式差异，但**全仓无调用**，实际无影响 |
| 8 | dam/tds | preview | `inner/tds` | 2.0.66 | 否 |  | 是 | 是 | `tds-service` 直接声明；`tds-api` 经 sole-api 仍为 1.2.83（库模块，不进 boot jar）；历史 `feature_20250701_fastjson` 分支未使用 |
| 9 | dap/bds | preview | `market/bds` | 2.0.66 | 否 |  | 是 | 是 | 根 `dependencyManagement` 直接改 |
| 10 | dap/hover | preview | `inner/hover` | 2.0.66 | 否 |  | 是 | 是 | `hover-service` 直接声明；`hover-api` 经 sole-api 仍为 1.2.83（库模块，不进 boot jar） |
| 11 | sole/framework | master（无 preview） | `sole/framework` | 2.0.66 | 否 |  | 是 | 是 | 版本升到 `1.0.28-sole-RELEASE`，`<fastjson.version>` 改 2.0.66，已 `mvn -DskipTests clean install` 到本地仓库；`sole-api` 生效 2.0.66 |
| 12 | support/brg | preview | `market/brg` | 2.0.66 | 否 |  | 是 | 是 | sole-api + mds-api 并存，按显式声明处理：`brg-service` 加 `fastjson`/`fastjson2`（根 `<fastjson.version>` 统一为 2.0.66）；`brg-api` 经 sole-api 仍为 1.2.83（库模块） |
| 13 | support/cbg | preview | `inner/cbg` | 2.0.66 | 否 |  | 是 | 是 | 属性 2.0.50→2.0.66，无代码改动 |
| 14 | support/ccs | preview | `inner/ccs` | 2.0.66 | 否 | 1.0.26-sole-RELEASE | 是 | 是 | 仅经 sole-api；sole 兼容性：兼容；surefire 配置强制 `skipTests=false`，打包用 `-Dmaven.test.skip=true` |
| 15 | support/chg | preview | `inner/chg` | 2.0.66 | 否 |  | 是 | 是 | 属性 2.0.50→2.0.66 |
| 16 | support/clg | preview | `inner/clg` | 2.0.66 | 否 |  | 是 | 是 | 属性 2.0.50→2.0.66；含 fastjson2 API，2.0.50→2.0.66 样例输出一致 |
| 17 | support/cns | preview | `market/cns` | 2.0.66 | 否 | 1.0.22-sole-RELEASE | 是 | 是 | 仅经 sole-api；sole 兼容性：兼容 |
| 18 | support/css | preview | `inner/css` | 2.0.66 | 是（1 个文件，`stash@{0}`） | 1.0.22-sole-RELEASE | 是 | 是 | 仅经 sole-api；sole 兼容性：兼容 |
| 19 | support/fms | preview | `inner/fms` | 2.0.66 | 是（2 个文件，`stash@{0}`） | 1.0.22-sole-RELEASE | 是（需适配） | 是 | 原 1.2.75 声明已注释，实际经 sole-api；sole 1.0.28 移除 `ResponseUtils.success(String)`，已改 `successMsg(String)`（两版字节码一致） |
| 20 | support/goa | preview | `inner/goa` | 2.0.66 | 是（2 个文件，`stash@{0}`） | 1.0.27-sole-RELEASE | 是（需适配） | 是 | 仅经 sole-api + 直接 `fastjson2:2.0.48`→2.0.66；`JSONReader.close()` 在 2.x 抛 IOException，`GrayConfigParser` 已加 `closeQuietly`；sole 兼容性：兼容 |
| 21 | support/goc | preview | `inner/goc` | 2.0.66 | 否 |  | 是 | 是 | `goc-service` 直接声明；`goc-api` 经 sole-api 仍为 1.2.83（库模块，不进 boot jar） |
| 22 | support/goh | preview | `market/goh` | 2.0.66 | 否 | 1.0.22-sole-RELEASE | 是 | 是 | 仅经 sole-api；sole 兼容性：兼容 |
| 23 | support/gos | preview | `inner/gos` | 2.0.66 | 否 | 1.0.26-sole-RELEASE | 是 | 是 | 仅经 sole-api；`gos-web` parent 仍指 `1.0.1-gos-RELEASE`，已在 `gos-web` 本地覆盖 `sole.version`；sole 兼容性：兼容 |
| 24 | support/ics | preview | `inner/ics` | 1.2.83（传递，来自 `sole-core:2.0.0`；代码 0 处引用）+ fastjson2 2.0.65（`sole-api`/`sole-core:2.0.0`） | 否 |  | N/A | N/A | 不在本次范围，未出分支；如需消除 1.2.83，需改 sole 2.0.0 或 ics 显式覆盖 |
| 25 | support/mail-support | preview | `inner/mail-support` | 2.0.66 | 否 |  | 是 | 是 | `mail-support-service` 直接声明 1.2.75→2.0.66；`mail-support-api` 经 sole-api 1.0.21 仍为 1.2.83（库模块）；测试代码 pre-existing JDK 9+ API，打包用 `-Dmaven.test.skip=true` |
| 26 | support/trs | preview | `market/trs` | 2.0.66 | 否 |  | 是 | 是 | sole-api + mds-api 并存，`trs-service` 显式声明 `fastjson`/`fastjson2`（根 `<fastjson.version>` 统一为 2.0.66）；`trs-api` 经 sole-api 仍为 1.2.83（库模块） |

## 2. 语法清单

> 规则：按「版本 + 语法」去重，一行一条；应用与出现次数另列，便于核对改动覆盖。
> 扫描范围：24 个业务仓库的 `src/main/java`（`ics` 不在范围，`sole/framework` 为框架自身）；出现次数为静态 grep 计数，含极少量注释行。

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
| 1.2.75/1.2.83 | `JSONArray.parseArray(String[, Class])` | hub, widek | 12 | |
| 1.2.75/1.2.83 | `JSONArray.parseObject(String, Class)` | widek | 1 | |
| 1.2.75/1.2.83 | `JSONObject.toJSON(Object)` | widek, cns | 4 | |
| 1.2.75/1.2.83 | `JSONObject.toJSONString(Object)` | ams, ccs, cis, cns, cos, goa, goc, goh, gos, hover, hub, lcs, lps, tds, trs, widek | 679 | 数量仅次于 `JSON.toJSONString` |
| 1.2.75/1.2.83 | `JSONArray.toJSONString(Object)` | lcs, lps | 3 | |
| 1.2.75/1.2.83 | `JSONObject.toJavaObject(Class)` | cis, gos, tds, widek | 6 | |
| 1.2.75/1.2.83 | `JSONArray.toJavaList(Class)` | cos, gos, hover, lps | 8 | hover 3 处为注释行 |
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

> 未使用：`ParserConfig`/`autoType`/`SerializerFeature.WriteClassName`/`JSONPath`/`JSONValidator`（grep 命中的 `autoType`、`ParserConfigurationException` 均为业务字段名或 JDK 类，不是 fastjson API）。
>
> `JSONObject`/`JSONArray` 的常规实例读写（`getString`/`getInteger`/`getJSONObject`/`getJSONArray`/`getObject`/`put`/`fluentPut`/`add`）属通用容器操作，已用 `Sample7` 验证 1.2.83 与 2.0.66 一致。

## 3. 兼容性对照

> 判定三层：编译（API 是否存在）、输出（序列化结果是否一致）、行为（反序列化/异常/autoType）。
> 验证方式：① `javap` 校验 2.0.66 兼容包中类/方法是否存在；② 同一份 `Sample.java`（覆盖上表全部 API）分别用 1.2.75、1.2.83、2.0.50、2.0.66 编译运行，逐行 diff 输出。样例与各版本输出见 `logs/fastjson-sample/`（`Sample.java`、`r_1.2.75.txt`、`r_1.2.83.txt`、`r_2.0.50.txt`、`r_2.0.66.txt`）。

| fastjson 版本 | 语法 / API | 1.x 行为 | 2.0.66 行为 | 是否兼容 | 说明 |
|---|---|---|---|---|---|
| 1.2.75/1.2.83 → 2.0.66 | 包名 / 类名（`com.alibaba.fastjson.*`） | — | — | 兼容 | 兼容包坐标与包名不变；`javap` 确认 `JSON`/`JSONObject`/`JSONArray`/`TypeReference`/`JSONReader`/`ParserConfig`/`SerializerFeature`/`FastJsonHttpMessageConverter` 均存在 |
| 1.2.75/1.2.83 → 2.0.66 | `JSON.toJSONString(bean)`、`SortField`、`MapSortField`、`WriteMapNullValue`、`WriteNullStringAsEmpty`、`WriteDateUseDateFormat`、`PrettyFormat`、`SkipTransientField`、`IgnoreNonFieldGetter`、`DisableCircularReferenceDetect` | 样例 23 行输出 | 与 1.2.83 逐字节一致 | 兼容 | 日期、null、排序、循环引用各场景一致 |
| 1.2.75/1.2.83 → 2.0.66 | `JSON.parseObject/parseArray`、`JSON.parse`、`TypeReference`、`JSONObject.toJavaObject`、`JSONReader`、`JSON.toJSON` | 样例 23 行输出 | 与 1.2.83 逐字节一致 | 兼容 | 反序列化结果、返回类型（`JSONObject`/`JSONArray`）一致 |
| 1.2.75/1.2.83 → 2.0.66 | `ParameterizedTypeImpl`、`SimplePropertyPreFilter`、`@JSONField(serialzeFeatures=...)` | 样例输出 | 与 1.2.83 逐字节一致 | 兼容 | 嵌套泛型解析、字段 include/exclude、`WriteMapNullValue` 行为一致 |
| 1.2.75/1.2.83 → 2.0.66 | `JSONObject.toJSONString`、`JSONArray.toJSONString`、`JSON.parseObject(String, Feature.OrderedField)` | 样例输出与键顺序 | 与 1.2.83 逐字节一致 | 兼容 | `Feature.OrderedField` 保持原 JSON 键顺序 |
| 1.2.75/1.2.83 → 2.0.66 | `JSONReader.close()` | 不声明受检异常 | 声明 `throws IOException` | **源码不兼容** | goa `GrayConfigParser.validateAndParseJson` 两处 `close()` 编译失败；已改为 `closeQuietly()`（底层 `StringReader`，close 不会失败），行为不变 |
| 1.2.75/1.2.83 → 2.0.66 | `JSON.toJSONStringWithDateFormat(bean, fmt)` 与 `@JSONField(format=...)` 同时存在 | 全局 fmt 覆盖字段上的 `@JSONField(format)`：`birthday="2020/01/02"` | 字段 `@JSONField(format)` 优先：`birthday="2020-01-02"`；无注解字段仍用全局 fmt | **有差异，但无实际调用** | 用 lps 实际类 `BeanToMapUtil.convertBeanToMapByJsonWithDatePattern` + 带 `@JSONField(format="yyyy-MM-dd HH:mm:ss")` 的 bean 实测：1.2.83 → `2026/11/24 12:34:56`，2.0.66 → `2026-11-24 12:34:56`；但该方法全仓无调用（死代码），不影响业务 |
| 1.2.75/1.2.83 → 2.0.66 | `JSONObject.parse`、`JSONArray.parseArray/parseObject`、`JSONObject.toJSON`、`JSONObject.parseObject(TypeReference)` | 样例输出 | 与 1.2.83 逐字节一致 | 兼容 | `Sample10/13` 覆盖静态变体与 `TypeReference(Type)` 构造 |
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
| — | `ParserConfig` / `autoType` / `WriteClassName` / `JSONPath` | — | — | N/A | 24 个业务仓库均未使用（grep 命中为业务字段名或 JDK 类） |

**样例验证结论**

- `1.2.83` vs `1.2.75`：23 行输出完全一致。
- `2.0.50` vs `2.0.66`：23 行输出完全一致。
- `1.2.75`/`1.2.83` vs `2.0.66`：基础 Sample（23 行）中仅 `toJSONStringWithDateFormat` + `@JSONField(format)` 叠加场景 1 行差异，其余 22 行一致；扩展样例另发现 JSON 解析类型差异（`1E-8`，3a）、`BigDecimal` 序列化表示差异（3b）与成环 `$ref` 差异（见上表）。
- 扩展样例（`Sample2.java`）：`@JSONType(naming)`、`@JSONField(serialize=false/alternateNames/serializeUsing/deserializeUsing)`、`IgnoreNonFieldGetter`、`toJSONBytes`、`JSONObject.parseArray`，1.2.83 与 2.0.66 输出完全一致。
- 扩展样例（`Sample3.java`）：fastjson2 `DateUtils.parseDate`、`JSONObject.parseObject`、`annotation.JSONField`，2.0.26/2.0.48 与 2.0.66 输出完全一致。
- 扩展样例（`Sample4.java`）：`JSONObject.toJSONString`、`JSONArray.toJSONString`、`Feature.OrderedField` 键顺序，1.2.83 与 2.0.66 完全一致。
- 扩展样例（`Sample5/Sample6.java`）：`@JSONField(serialzeFeatures=...)`、`ParameterizedTypeImpl` 嵌套泛型、`SimplePropertyPreFilter` include/exclude，1.2.83 与 2.0.66 完全一致。
- 扩展样例（`Sample8/Sample9.java`）：字段顺序、枚举（含 `toString()` 重写）、时区一致；`BigDecimal` 正常值/大整数/scale 一致，指数写法的类型/表示差异见 `Sample14`。
- 扩展样例（`Sample14.java`）：`1E-8`/`0.00000001`/`0.24000000` 解析与写回、`toJavaList(Long.class)`、`fluentPutAll`、`getInnerMap`、`getBigDecimal`、`JSONReader` 重复 key、hub `ChannelBizDataSerializer`、goc 风格 `ParameterizedTypeImpl`；除数字类型/表示差异外均一致。
- 扩展样例（`Sample10/Sample13.java`）：`JSONObject.parse`、`JSONArray.parseArray/parseObject`、`JSONObject.toJSON`、`JSONObject/JSON.parseObject(TypeReference)`，两版一致。
- 实际自定义序列化器验证（`FmsCheck.java`/`CosCheck.java`）：fms `UrlMaskSerializer`（String/Map/List/null 四个分支）、cos `AmountDeserializer`（`parser.parseObject(String.class)`），两版输出一致。
- 扩展样例（`Sample11/Sample12.java`）：共享引用 `$ref` 一致；仅对象图成环时 `$ref` 路径由 `..` 变 `$`，属异常数据场景。
- 扩展样例（`Sample7.java`）：`new JSONObject(Map)`/`new JSONArray(Collection)`、`getJSONObject`/`getJSONArray`/`getObject`/`getString`/`getInteger`、`put`/`fluentPut`/`add`、`JSON.parseObject(byte[], Class)`，1.2.83 与 2.0.66 完全一致。
- 编译层：24 个业务仓库 + `sole/framework` 的所有 service/boot 模块生效版本均为 `2.0.66`（8 个 `*-api` 库模块的 1.2.83 见 §5.4）；`mvn -DskipTests clean package` 结果见 §1。
- **仍未覆盖**：具体业务 DTO 的逐类回归（每个 DTO 的实际注解组合、复杂嵌套泛型、非 String key 的 Map、自定义序列化/校验叠加等）；字段顺序、枚举、时区、Date/BigDecimal/Long/null 等通用场景已由 `Sample8/Sample9`、`ConverterCheck` 覆盖。

## 4. sole 兼容性核对提示（给执行者）

> 目标：判断业务仓库从当前 sole 版本升到 `1.0.28-sole-RELEASE` 是否兼容。跨度大的（1.0.21/1.0.22 → 1.0.28）优先做。

**可用材料**

- sole 源码：`/Users/zhaoxin/code/sole/framework`（含 `changelog/` 目录）
- 本地仓库：`~/.m2/xr-repository-public/io/kyoto/sole-*/<原版本>/` 与 `/1.0.28-sole-RELEASE/`（install 后才存在）
- 业务仓库源码与 `application*.yml` / `bootstrap*.yml`

**执行步骤**

1. 读 `changelog/` 中落在 `(原版本, 1.0.28]` 区间的条目，摘出：破坏性变更、依赖升级、配置项增删改、默认值变化。
2. 对比公共 API：导出两版 jar 的类清单并 diff；对业务代码里 `import io.kyoto.*` 用到的每个类，用 `javap -classpath <jar> <类名>` 核对类/方法/字段是否仍存在、签名是否变化。
3. 对比自动配置：核对两版 `META-INF/spring.factories`（或 `AutoConfiguration.imports`）中的类差异，确认业务依赖的 bean 未消失；再核对业务 yml 里用到的 `sole.*` 配置键在新版是否仍被读取（搜 `@ConfigurationProperties` / `@Value`）。
4. 核对行为变化：changelog 标注的默认值、条件装配、线程池/超时/重试等默认参数变化，逐条判断业务是否受影响。
5. 给结论：`兼容` / `有风险（列出影响点）` / `不兼容（列出缺失 API 或配置）`，每条结论必须附证据（类名+方法签名、配置键、changelog 条目）。

**约束**

- 没有证据不下结论；无法确认的标「待人工确认」。
- 不为适配 sole 擅自改业务代码，除非需求明确要求。
- 结果回填到执行记录该项目的「其它说明」，格式：`sole 兼容性：兼容|有风险|不兼容；依据：...`

**常用命令**

```bash
# 类清单对比
unzip -l ~/.m2/xr-repository-public/io/kyoto/sole-api/1.0.28-sole-RELEASE/sole-api-1.0.28-sole-RELEASE.jar | awk '{print $4}' | sort > /tmp/new.txt
unzip -l ~/.m2/xr-repository-public/io/kyoto/sole-api/<原版本>/sole-api-<原版本>.jar | awk '{print $4}' | sort > /tmp/old.txt
diff /tmp/old.txt /tmp/new.txt

# 单个类/方法签名
javap -classpath ~/.m2/xr-repository-public/io/kyoto/sole-api/1.0.28-sole-RELEASE/sole-api-1.0.28-sole-RELEASE.jar io.kyoto.xxx.Yyy
```

**核对结果（2026-11-24）**

| 仓库 | sole 版本跨度 | 类清单差异 | spring.factories / 配置键 | 编译 | 结论 |
|---|---|---|---|---|---|
| ams, lcs, goa | 1.0.27 → 1.0.28 | 仅移除 `sole-web` 的 `io.kyoto.sole.web.utils.OkHttpAbsClientUtil`（全仓无引用） | 无差异 | 通过 | 兼容；goa 另有 fastjson `JSONReader.close()` 适配 |
| ccs, gos | 1.0.26 → 1.0.28 | 移除 `io.kyoto.sole.log.mask.Test`（测试类）与上述 `OkHttpAbsClientUtil` | 无差异 | 通过 | 兼容 |
| cis, cns, css, goh | 1.0.22 → 1.0.28 | 移除 `sole-core` 的 `ContextExecutor`/`ContextSupplier`（全仓无引用），新增 4 个类 | 无差异 | 通过 | 兼容 |
| fms | 1.0.22 → 1.0.28 | 同上；`ResponseUtils.success(String)` 改名为 `successMsg(String)`（字节码一致） | 无差异 | 通过（1 处调用改名） | 兼容，需改 1 处业务调用 |
| tds | 未升级 | 若后续升 1.0.28：`CallableTask<T>` 由 raw `Callable` 改为 `Callable<T>`（泛型收紧） | 无差异 | 通过（当前 sole 1.0.22） | 有风险：升 1.0.28 会导致 2 处 `Collection<Callable<...>>` 编译失败，需先适配；本次 fastjson 由 `tds-service` 直接声明锁定 |
| hub, lps, hover, goc, mail-support, brg, trs | 未升级 | — | — | 通过 | fastjson 由直接声明/显式声明解决；`*-api` 保留 1.2.83（库模块，不进 boot jar） |

> 依据：`unzip -l` 类清单 diff、`javap -classpath` 方法签名、`spring.factories` diff、`mvn -DskipTests clean compile` 结果。
>
> 注：`sole-web` 的旧位置 `io.kyoto.sole.web.utils.OkHttpAbsClientUtil` 在 1.0.21/1.0.22/1.0.26/1.0.27 的发布 jar 中都存在（打包残留），1.0.28 clean 构建后消失；新位置 `io.kyoto.sole.util.OkHttpAbsClientUtil` 从 1.0.27 起存在，业务代码实际使用的是新位置。

## 5. 备注

### 5.1 验证结果

- `mvn -DskipTests clean compile`：24 个业务仓库全部通过（`sole/framework` 为 `mvn -DskipTests clean install`）。
- `mvn -DskipTests clean package`：24 个业务仓库全部产出 boot jar；`BOOT-INF/lib` 仅含 `fastjson-2.0.66.jar`、`fastjson2-extension-2.0.66.jar`、`fastjson2-2.0.66.jar`，无 1.2.x。
- `dependency:tree -Dincludes=com.alibaba:fastjson,com.alibaba.fastjson2:fastjson2`：24 个仓库的 **service/boot 模块**生效版本均为 `2.0.66`（含 `sole-api` 与 `mds-api` 传递链）；8 个 `*-api` 库模块（hub/lps/tds/hover/goc/mail-support/brg/trs）经旧版 sole-api 仍显示 1.2.83，但库模块不打包依赖，不进 boot jar，不影响运行。
- 5 个仓库的 `src/test` 存在与本次改动无关的 pre-existing **编译**问题（JDK 8 下使用 `InputStream.readAllBytes()`/`Set.of`，或测试引用了 api 中不存在的方法）：`ams`、`widek`、`cis`、`mail-support`、`goa`；`ccs` 是 **surefire 配置写死 `<skipTests>false</skipTests>`**，`-DskipTests` 不生效。以上 6 个仓库打包统一加 `-Dmaven.test.skip=true`，main 代码编译均通过。
- 行为差异 1：`lps` 的 `JSON.toJSONStringWithDateFormat` 与 `@JSONField(format)` 叠加场景，2.x 改为字段注解优先（1.2.83 → `2026/11/24 12:34:56`，2.0.66 → `2026-11-24 12:34:56`）；该方法**全仓无调用**，无实际影响。
- 行为差异 2：`widek` 的 `FastJsonHttpMessageConverter` 未显式设 dateFormat，2.x 默认值由 `null` 变为 `yyyy-MM-dd HH:mm:ss`，Date 会从时间戳变字符串；已补 `setDateFormat(null)` 修复并实测一致。
- 行为差异 3a（JSON 文本解析）：`JSON.parse("1E-8")` 1.x 返回 `BigDecimal`、2.x 返回 `Double`；`JSON.parse("0.00000001")` 两边都是 `BigDecimal`。只影响从 JSON 文本解析后 `JSONObject.get()` 拿到的值。
- 行为差异 3b（Java `BigDecimal` 序列化）：字段本身是 `BigDecimal` 时，`new BigDecimal("0.00000001")` 1.x 写回 `1E-8`、2.x 写回 `0.00000001`；`0.24000000` 不受影响。与 3a 是相反方向，不要混为一谈。
- 风险提示：`JSONObject.get("x")` 在指数写法下 1.x 返回 `BigDecimal`、2.x 返回 `Double`；已 grep 无 `(BigDecimal) get(...)` 强转，lcs/tds/hover/widek 的 `instanceof BigDecimal` 分支有 `Number` 兜底，但 lcs 的相等比较对 `Double` 与 `BigDecimal` 可能判为不等，需关注指数写法的数据。
- 行为差异 4：对象图成环时循环引用路径 1.x 为 `..`、2.x 为 `$`（共享引用一致）；成环通常属异常数据，正常 DTO 不受影响。
- 样例验证：`1.2.83` vs `1.2.75`、`2.0.50` vs `2.0.66` 输出完全一致；基础 Sample（23 行）中 `1.2.75`/`1.2.83` vs `2.0.66` 仅 `toJSONStringWithDateFormat` 1 行差异，扩展样例另发现 JSON 解析类型差异（`1E-8`，3a）、`BigDecimal` 序列化表示差异（3b）与成环 `$ref` 差异。

### 5.2 分支与 commit（已 push 到远程 feature 分支，未提 MR）

| # | 项目 | 分支 | commit |
|---|---|---|---|
| 1 | acc/ams | `feature_261124_fastjson` | `49ea2b91` |
| 2 | acc/lcs | `feature_261124_fastjson` | `b11061a8` |
| 3 | bop/widek | `feature_261124_fastjson` | `8bb4af5c` |
| 4 | dam/cis | `feature_261124_fastjson` | `71d1c284` |
| 5 | dam/cos | `feature_261124_fastjson` | `78bafdd3` |
| 6 | dam/hub | `feature_261124_fastjson` | `9bc74ded` |
| 7 | dam/lps | `feature_261124_fastjson` | `a4dfc682` |
| 8 | dam/tds | `feature_261124_fastjson` | `cd72cf74` |
| 9 | dap/bds | `feature_261124_fastjson` | `aebb0cd5` |
| 10 | dap/hover | `feature_261124_fastjson` | `c08d6bef` |
| 11 | sole/framework | `feature_261124_fastjson` | `463696c2` |
| 12 | support/brg | `feature_261124_fastjson` | `12de91a2` |
| 13 | support/cbg | `feature_261124_fastjson` | `6bda1f2b` |
| 14 | support/ccs | `feature_261124_fastjson` | `7060a879` |
| 15 | support/chg | `feature_261124_fastjson` | `31fccacb` |
| 16 | support/clg | `feature_261124_fastjson` | `9f03628b` |
| 17 | support/cns | `feature_261124_fastjson` | `a1e81b88` |
| 18 | support/css | `feature_261124_fastjson` | `cce94f94` |
| 19 | support/fms | `feature_261124_fastjson` | `bed305a1` |
| 20 | support/goa | `feature_261124_fastjson` | `8ddc03cf` |
| 21 | support/goc | `feature_261124_fastjson` | `571a03c9` |
| 22 | support/goh | `feature_261124_fastjson` | `7c885b3c` |
| 23 | support/gos | `feature_261124_fastjson` | `57654f9e` |
| 24 | support/ics | —（不在范围） | — |
| 25 | support/mail-support | `feature_261124_fastjson` | `bfbac453` |
| 26 | support/trs | `feature_261124_fastjson` | `26c09bff` |

> 推送验证（2026-11-26）：25 个仓库 `git push -u origin feature_261124_fastjson` 成功；`git branch -r --contains <fastjson commit>` 仅显示 `origin/feature_261124_fastjson`，`origin/preview` / `origin/main`（sole 为 `origin/master`）均不包含该提交；远程 HEAD 与本地 HEAD 一致。

### 5.2.1 分支后续提交说明

- `sole/framework`、`goa` 的 `feature_261124_fastjson` 分支在上述 fastjson commit 之后，各新增了一个 log4j 安全提交（`a5d06f8f`、`502f71d4`），不属于本次 fastjson 升级；表中记录的是本次 fastjson commit，分支当前 HEAD 以 `git log` 为准。
- `lps` 的 fastjson commit 已 rebase 到最新 `preview`（`a4dfc682`），已重新跑 `dependency:tree` 与 `clean package`，结果不变（service 2.0.66，`lps-api` 1.2.83）。
- `hub`、`goc` 当前工作区切到了 `feature_261118_juDuoDuo`（桔多多），其 `feature_261124_fastjson` 分支与 commit 仍保留。
- `sole/framework` 的 log4j 提交（`a5d06f8`）已随本次 `1.0.28` deploy 一并发布；私服上的 1.0.28 同时包含 fastjson 2.0.66 与 log4j 2.17.2 的改动。

### 5.3 基线（改前）摘要

- 21 个仓库基线生效 `com.alibaba:fastjson:1.2.83`（其中 `ams`/`lcs` 等来自 sole-api；`fms` 的 1.2.75 声明已注释，实际也来自 sole-api），`mail-support` 为直接声明 `1.2.75`。
- `ics` 不在 24 个改造仓库内，实际 classpath 仍有 `com.alibaba:fastjson:1.2.83`（`sole-core:2.0.0` 传递）与 `fastjson2:2.0.65`（`sole-api`/`sole-core:2.0.0` 传递），代码 0 处引用；本次未改。
- `cbg`、`chg`、`clg` 基线为 `2.0.50`（直接声明）。
- `widek`、`hub`、`lps`、`brg`、`trs` 同时被 `mds-api` 带入 `fastjson2:2.0.26`（就近选中，会盖掉兼容包传递的 2.0.66），本次已用显式 `fastjson2:2.0.66` 锁定。
- `goa` 直接声明 `fastjson2:2.0.48`，本次同步升到 `2.0.66`。
- 基线/改后 `dependency:tree` 原始日志：`/Users/zhaoxin/code/ai/ai_study/work/dependency-security/logs/baseline_*.log`、`final_tree_*.log`。

### 5.4 其他

- `sole/framework` 升 `1.0.28-sole-RELEASE` 后已 `mvn -DskipTests clean install` 到本地仓库，并已 `mvn -DskipTests clean deploy` 到私服 `nexus.xr.releases`；用干净本地仓库 `dependency:get` 验证可拉取，CI/其他机器不再依赖本地 install。
- `ics` 不在本次改动范围（实际 classpath 仍有 1.2.83 / fastjson2 2.0.65，代码 0 引用）。
- 7 个仓库的 `stash@{0}` 保留未恢复：`ams`、`lcs`、`widek`、`lps`、`css`、`fms`、`goa`（名称均为 `pre_fastjson_261124`），确认后可 `git stash pop`。
- `market/cos` 的 `.gitignore` 中 `target` 规则带前导空格，构建产物显示为 untracked，未提交。
- 8 个 `*-api` 模块仍有 1.2.83 传递（hub/lps/tds/hover/goc/mail-support/brg/trs），属库模块的依赖树观感问题；如需彻底清零，再升这 8 个仓库的 sole 并适配 tds 泛型。
- log4j 升级另见《外部攻入视角-漏洞处置清单.md》。

## 6. dev 分支合并记录（本地，未 push）

> 2026-11-26：将 24 个业务仓库的 `feature_261124_fastjson` 合入本地 `dev`；`sole/framework` 不参与。
> 冲突规则：`sole.version`、fastjson 相关版本取 `feature_261124_fastjson`；其它版本取 `dev`。

| 项目 | merge commit | 冲突处理 |
|---|---|---|
| acc/ams | `b864c27d` | `sole.version` → feature（1.0.28-sole-RELEASE） |
| acc/lcs | `6cedb828` | `sole.version` → feature（1.0.28-sole-RELEASE）；1 个非 fastjson 版本 → dev |
| bop/widek | `95880ce0` | 无冲突 |
| dam/cis | `d976d9da` | `sole.version` → feature（1.0.28-sole-RELEASE）；1 个非 fastjson 版本 → dev |
| dam/cos | `7f69c943` | 无冲突 |
| dam/hub | `53057ee0` | `fastjson.version` → feature（2.0.66）；1 个非 fastjson 版本 → dev |
| dam/lps | `6ddd9e3b` | `fastjson.version` → feature（2.0.66）；16 个非 fastjson 版本 → dev |
| dam/tds | `9d45bcbd` | 无冲突 |
| dap/bds | `f01044a5` | 无冲突 |
| dap/hover | `42aff29b` | 3 个非 fastjson 版本 → dev |
| support/brg | `3b57af10` | 无冲突 |
| support/cbg | `b1daf8b1` | 无冲突 |
| support/ccs | `f109b68c` | 无冲突 |
| support/chg | `90e9ad49` | 无冲突 |
| support/clg | `7b9bec36` | 无冲突 |
| support/cns | `7a91229d` | `sole.version` → feature（1.0.28-sole-RELEASE）；1 个非 fastjson 版本 → dev |
| support/css | `c14b381a` | `sole.version` → feature（1.0.28-sole-RELEASE）；3 个非 fastjson 版本 → dev |
| support/fms | `44dfb7a2` | `sole.version` → feature（1.0.28-sole-RELEASE）；1 个非 fastjson 版本 → dev |
| support/goa | `9ffc7e88` | `sole.version` → feature（1.0.28-sole-RELEASE）；4 个非 fastjson 版本 → dev |
| support/goc | `53e9d212` | 无冲突 |
| support/goh | `168da43f` | `sole.version` → feature（1.0.28-sole-RELEASE）；1 个非 fastjson 版本 → dev |
| support/gos | `66e61659` | `sole.version` → feature（1.0.28-sole-RELEASE）；1 个非 fastjson 版本 → dev |
| support/mail-support | `e88c7e6f` | 1 个非 fastjson 版本 → dev |
| support/trs | `9cccd6e7` | 无冲突 |

**冲突分类汇总**

- `sole.version` 冲突（取 feature）：acc/ams（1.0.27-sole-SNAPSHOT → 1.0.28-sole-RELEASE）、acc/lcs（1.0.27-sole-RELEASE → 1.0.28-sole-RELEASE）、dam/cis（1.0.22-sole-RELEASE → 1.0.28-sole-RELEASE）、support/cns（1.0.22-sole-RELEASE → 1.0.28-sole-RELEASE）、support/css（1.0.22-sole-RELEASE → 1.0.28-sole-RELEASE）、support/fms（1.0.22-sole-RELEASE → 1.0.28-sole-RELEASE）、support/goa（1.0.27-sole-SNAPSHOT → 1.0.28-sole-RELEASE）、support/goh（1.0.22-sole-RELEASE → 1.0.28-sole-RELEASE）、support/gos（1.0.26-sole-RELEASE → 1.0.28-sole-RELEASE）
- `fastjson.version` 冲突（取 feature）：dam/hub（dev 无此属性，新增 2.0.66）、dam/lps（dev 无此属性，新增 2.0.66）
- 其它版本冲突（取 dev）：共 34 项，涉及 acc/lcs、dam/cis、dam/hub、dam/lps、dap/hover、support/cns、support/css、support/fms、support/goa、support/goh、support/gos、support/mail-support；dev 侧均为 `1.0.0-dev-SNAPSHOT` 等开发版本
- 无冲突：bop/widek、dam/cos、dam/tds、dap/bds、support/brg、support/cbg、support/ccs、support/chg、support/clg、support/goc、support/trs

### 6.1 sole 1.0.28 在 dev 上的复验（9 个升级仓库）

对 ams、lcs、cis、cns、css、fms、goa、goh、gos 的 `dev` 分支重新验证：

- `mvn -DskipTests clean compile`：9/9 通过（dev 的 `*-api` 为 `1.0.0-dev-SNAPSHOT`，依赖可解析）。
- `mvn -DskipTests -Dmaven.test.skip=true clean package`：9/9 通过。
- boot jar：均含 `sole-api-1.0.28-sole-RELEASE`、`fastjson-2.0.66`、`fastjson2-2.0.66`，无 1.2.x。
- log4j：9 个 boot jar 仍为各仓自己管理的 `log4j-core/api 2.17.0`，sole 1.0.28 的 2.17.2 未覆盖业务侧。
- API 证据：1.0.22/1.0.26/1.0.27 → 1.0.28 仅移除无引用的 `ContextExecutor`/`ContextSupplier`、`sole-web` 旧位置残留和测试类；`spring.factories` 无差异；无 changelog 破坏性条目。
- 1.0.28 相对 1.0.27 另含 2 个框架内部修复：`SoleTaskDecorator`（3 行）、`LogLevelNacosListener`（日志级别冷启动拉取），未见破坏性变更。

> 结论：编译、打包、依赖与 API 层无风险；未做业务运行时全量回归，剩余风险为框架内部行为变化（上述 2 个修复）。

### 6.2 sole 1.0.28 `ResponseUtils.success(String)` 语义变化（待确认，未改代码）

- `1.0.22` 有 `success(String)` 重载，语义是写 `msg`；`1.0.26` 起该重载已移除，只剩 `success(T)`，语义是写 `data`。
- 从 `1.0.22` 升到 `1.0.28` 的仓库，源码不报错（自动匹配 `success(T)`），但字符串从 `msg` 变成 `data`。
- 已修复（feature 分支，均改为 `successMsg`，保持原 `msg` 语义）：
  - `cns`（commit `0f2f3619`）：`SmsTemplateFacadeImpl.insert:40`、`update:53`、`saveOrUpdateSmsTemplate:84`；`BaiWuSmsHandler.sendMessage:56`；`SmsSendServiceImpl.routeSubmit:53`
  - `css`（commit `20df6aaa`）：`HelpCenterWidekServiceImpl.updateModule:106`、`addQuestionDetail:119`、`updateQuestionDetail:174`、`updateModuleAndQuestionDetail:205`
  - `fms`：`FileDirOperationServiceImpl.handleResponse:132`（原 fastjson commit 中已改）
- 验证：cns/css `clean package` 通过；新字节码已无 `io.kyoto.sole.util.ResponseUtils.success(String)` 调用；boot jar 仍为 fastjson 2.0.66。
- `cis`：使用本地 `io.kyoto.pillar.cis.utils.ResponseUtils`（只有 `success(T)`，没有 `success(String)`），旧字节码调用的是 `success(Object)`，本来就是写 `data`，**不受影响**。
- `goh`：无该调用；cns `MesRunRequestHelper` 使用本地 `io.kyoto.support.cns.utils.ResponseUtils`，同样不受影响。
- `ams`/`lcs`/`goa`（1.0.27 起已无该重载）、`ccs`/`gos`（1.0.26 起已无）不受影响。
- 备注：cns `0f2f3619`、css `20df6aaa` 已 push 到 `origin/feature_261124_fastjson`，并已重新合入本地 `dev`（cns `7a91229d`、css `c14b381a`，未 push）；cns 合并时 `SmsSendServiceImpl` 因 dev 侧同文件有改动产生冲突，已保留 dev 改动并应用 `successMsg`。
- 结论：属于真实语义变化；若原意是文案，应改用 `successMsg`；若原意是业务数据，需确认客户端读取 `data`。待确认后再改。

### 6.3 sole 1.0.22/1.0.26 → 1.0.28 其它改动核对

**直接 API 移除**
- `ResponseUtils.success(String)`：仅 cns 5 处、css 4 处、fms 1 处（已改）；cis 用本地包装类，goh 无调用。
- `ImageCompressionUtil.compressToTargetSizeFile` / `main`：7 个仓库均无引用。
- `sole-mq QueueCreator.declareAndBindQueue*`：7 个仓库均无引用（clg 的 `QueueCreator` 是业务类，不是 sole-mq）。
- `ContextExecutor` / `ContextSupplier` / `sole-web OkHttpAbsClientUtil` / `log.mask.Test`：7 个仓库均无引用。

**行为变化（无业务返回值变化，低风险）**
- `AbstractFacadeAspect`：非 `WebBaseRequest` 时反射取 `userNo`，写入 MDC 和 `ServiceContext.userId`（影响日志/上下文，不影响返回结果）。
- `ProviderContextFilter`：清理 `sole.has.alarm.flag` 上下文（仅告警标记）。
- `AlarmLogUtil`：新增 Nacos `alarm.suppress.module.values` 抑制列表（仅告警发送）。
- `SoleTaskDecorator`：改为局部 Map，修复线程池上下文串值。
- `ThreadPoolImpl`：`multiThreadPool` 改为 `@Lazy` 注入。
- `LogLevelNacosListener`：冷启动主动拉取日志级别（仅日志）。
- `RedisLockServiceImpl`：新增带重试次数的重载，原 3 参方法行为不变。

**POM / 依赖**
- sole-core 移除 `apm-toolkit-trace:8.9.0`（7 个仓库无引用，boot jar 中也无）。
- sole-core 新增 `thumbnailator:0.4.20`；cis/cns/css/goh boot jar 出现该 jar，fms 由自身管理为 0.4.8。
- 新增模块 `sole-data-mybatis-plus`（7 个仓库未依赖）。
- 其它 POM 变化仅为版本号；无 `spring.factories` / Dubbo filter 资源变更。

> 结论：除 `success(String)` 外，7 个仓库没有直接业务 API 受影响；剩余为框架内部行为/告警/日志变化。未做应用启动级运行时回归。

**说明**

- 合并后 24 个仓库工作区均在 `dev`；2026-11-26 已 `git push origin dev`，远程 `origin/dev` 与本地 HEAD 一一一致。
- 后续处理 sole `success(String)` 语义变化时，10 个 sole 升级仓库（ams/lcs/cis/ccs/cns/css/fms/goa/goh/gos）已切回 `feature_261124_fastjson`，`dev` 合并提交保留。
- 合并把 feature 分支的基线提交一并带入 dev：ams/cis/hover 各多 1 个 preview 提交，lps 多 5、fms 多 3、goa 多 3、gos 多 2、mail-support 多 2（含 preview 合并/修复、goa 的 log4j 提交）；其余仓库为 merge + fastjson 2 个提交。
- 合并后仅校验了 XML 与关键版本值，未在 dev 上重跑 `package`（dev 使用 `*-dev-SNAPSHOT` api 版本，需相应快照可解析）。

## 7. dev 环境部署记录（ETTI）

> 2026-11-26，环境 `dev`（Env-Id 214），发布版本 `1`，构建分支 `dev`。

| 结果 | 服务 |
|---|---|
| 成功（24 个主服务） | ams、lcs、widek-svc、cis、cos、hub、lps、tds、bds、hover、brg、cbg、ccs、chg、clg、cns、fms、goa、goc、goh、mail-support、trs、css、gos |
| 成功（task） | `task-cos-service`、`task-lps-service`（随主服务镜像部署） |
| 未部署 | `gos-web`（按要求跳过） |

失败详情：

- `css-service`：前两次 CI 构建「构建异常」；补充 Nacos 配置修复（`6a7ed2e`）后，CI 通过、CD 成功，最终镜像 `xr-css-service:dev-324`。
- `gos-service`：前期 CD 多次超时；重新构建后 CI + CD 成功，最终镜像 `xr-gos-service:dev-559`。
- `gos-web`：首轮 CD 超时；按要求不再处理。
- 结论：24 个业务仓库的主服务全部部署成功（含 2 个 task 子服务）；`gos-web` 未部署。

部署脚本与日志：

- `logs/deploy_dev.sh`、`logs/dev_deploy_progress.log`
- `logs/dev_deploy_<service>.log`
- `logs/deploy_dev_retry.sh`、`logs/dev_deploy_retry_<service>.log`

## 8. 改为不升级 sole 的落地方式（2026-11-27，5 个仓库）

> 范围：cis、cns、css、fms、goh。分支：`feature_261124_fastjson`（本地已提交，未 push）。
> 背景：这 5 个仓库原 sole 均为 `1.0.22-sole-RELEASE`，此前通过升 sole 1.0.28 传递 fastjson 2.0.66；现改为 sole 保持 1.0.22，由 service 模块显式声明 fastjson。

**改法**

| 项 | 内容 |
|---|---|
| `sole.version` | `1.0.28-sole-RELEASE` → `1.0.22-sole-RELEASE`（回到升级前） |
| service pom | 显式新增 `com.alibaba:fastjson:2.0.66` |
| 代码 | cns 5 处、css 4 处、fms 1 处 `ResponseUtils.successMsg(...)` 回退为 `success(...)`（1.0.22 无 `successMsg`；`success(String)` 与 1.0.28 `successMsg(String)` 语义一致） |
| 未改动 | cis、goh 无代码改动；css 的 `application.properties` nacos 配置修复已回退（随本次 amend，分支净 diff 无配置变化） |

**验证**

- `mvn -B -Dmaven.test.skip=true clean package`：5 个仓库全部通过。
- boot jar `BOOT-INF/lib`：均为 `fastjson-2.0.66.jar`、`fastjson2-2.0.66.jar`、`fastjson2-extension-2.0.66.jar`、`sole-api/core-1.0.22-sole-RELEASE.jar`；无 `fastjson-1.2.83.jar`。
- 净 diff（相对 fastjson 改造前）：cis/cns/css/fms/goh 均仅 service pom +7 行，无 `application.properties`/yml 变化。
- 运行时样例 `logs/fastjson-sample/Sole022FastjsonCheck.java`（fastjson 2.0.66 + sole 1.0.22）：1.x API 序列化/反序列化、`JSONField`、`WriteMapNullValue`、`ResponseUtils.success(...)` 均正常。

**本地提交**

| 仓库 | commit |
|---|---|
| cis | `b3c66ab8` |
| cns | `b68cbbc5` |
| css | `18e2039` |
| fms | `325bec3` |
| goh | `644184d` |

**状态**

- 2026-11-27：5 个 feature 分支已 push 到 `origin/feature_261124_fastjson`。
- 5 个仓库本地 `dev` 已合入 feature（`cis 2f7bed81`、`cns e79d7508`、`css d0535926`、`fms d77312ab`、`goh 95a2c3a6`），**未 push**；`origin/dev` 仍是旧方案（sole 1.0.28）。
- 合并冲突规则：`sole.version`/fastjson 取 feature（1.0.22、2.0.66），其它版本取 dev（`*-dev-SNAPSHOT`）。
- css 本地 `dev` 合并前先 fast-forward 到 `origin/dev`（`8b82973e`）；合并后 `application.properties` 的 `nacos.cofig.group-id` 两行已移除。
- 下一步：本地 dev 构建验证后，再决定是否 push 并触发 ETTI dev 部署。
