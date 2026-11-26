# fastjson 升级 2.0.66 需求文档

> 创建时间：2026-11-24
> 关联执行记录：[fastjson升级2.0.66-执行记录.md](./fastjson升级2.0.66-执行记录.md)

## 1. 背景与目标

把 26 个项目的 `com.alibaba:fastjson` 统一升级到 **2.0.66**（fastjson1 兼容包，坐标与包名不变），消除 1.2.75 / 1.2.83 的 autoType 反序列化风险，并在所有模块的 `dependency:tree` 中确认无 1.2.x 残留。

## 2. 范围

- 26 个项目，清单见 §5。
- 新分支：统一基于远程 **preview** 拉 `feature_261124_fastjson`；`sole/framework` 无 preview，基于 **master**。
- `support/ics` 无 wh 使用，不在改动范围。

## 3. 口径

1. **目标坐标**：`com.alibaba:fastjson:2.0.66`（`<name>fastjson1-compatible</name>`，底层依赖 `com.alibaba.fastjson2:fastjson2:2.0.66` + `fastjson2-extension`）。代码 import 不变。
   - 若项目直接声明了 `com.alibaba.fastjson2:fastjson2`（如 `goa` 的 2.0.48），必须一并改为 **2.0.66**，否则会盖掉兼容包传递进来的 2.0.66，出现内核版本混用。
2. **验收标准**：
   - 每个模块 `mvn dependency:tree -Dincludes=com.alibaba:fastjson,com.alibaba.fastjson2:fastjson2` 的**生效版本**为 `2.0.66`；`omitted for conflict` 的 1.2.x 不阻塞（已被压制，不进最终 classpath）。
   - `mvn -DskipTests package` 后检查 `BOOT-INF/lib/fastjson-*.jar` 实际版本为 2.0.66（以最终构建产物为准，不看 pom）。
3. **最小改动**：**不新增 `dependencyManagement` / BOM**，直接改现有版本号：属性写法（`<fastjson.version>`）改属性值，字面量写法（`<version>1.2.83</version>`）改字面量；只在「实际使用 fastjson 的模块」调整，不往 api 模块扩散。
4. **传递依赖处理（要加）**：版本来自 `api` 传递的仓库，必须在业务模块显式新增直接依赖，并写明 `<version>2.0.66</version>`；**`sole-api` 除外**。
   - 原因：这类仓库没有 fastjson 的 `<dependency>` 声明，改属性或排除都影响不到生效版本；在不使用 management/BOM 的前提下，**只有显式声明能锁定版本**。
   - 该声明加在 `*-service`（或实际使用模块）即可，不要加到 api 模块，避免把 fastjson 传递给下游。
   - **`sole-api` 传递的仓库不单独引 fastjson**：由 `sole/framework` 升一个小版本 release（如 `1.0.27-sole-RELEASE` → `1.0.28-sole-RELEASE`），`<fastjson.version>` 改 2.0.66，并执行 `mvn -DskipTests clean install` 安装到本地仓库；业务侧只升级 `sole.version` 到该版本。
   - **要评估 sole 版本兼容性**：各仓当前 sole 版本不一致（1.0.21/1.0.22/1.0.26/1.0.27），跨版本升级按执行记录 §4「sole 兼容性核对提示」逐项核对，跨度大的（1.0.21/1.0.22 → 1.0.28）要先回归。
   - 执行顺序：`sole/framework` 先发版并本地 install → 业务仓库再抬 `sole.version`。
   - **其他 `api` 一律不接受**：如 `com.xr.dam:mds-api` 等带进来的 fastjson，不允许靠传递解决，必须在业务模块显式新增 `com.alibaba:fastjson:2.0.66`（`exclusion` 掉也不算数，代码仍需要这条依赖）。
   - **两种情况并存时以显式声明为准**：既经 `sole-api` 又经其他 `api` 传递的仓库，直接按“显式加 2.0.66”处理。
5. **编译验收**：`mvn -DskipTests clean compile`（Boot 3 项目用 JDK 17，其余 JDK 8）。
6. **兼容性**：编译通过 ≠ 运行时兼容，需按执行记录中的语法清单与兼容性对照逐项验证（编译 / 输出 / 行为三层）。

## 4. 交付物

1. 26 个项目的本地分支 `feature_261124_fastjson` 与 commit（本次不推送远程、不提交 MR）。
2. 执行记录文档：项目执行表、语法清单、兼容性对照。
3. 每个项目 `dependency:tree` 与编译结果。

## 5. 执行步骤

> 所有命令（`dependency:tree` / `compile` / `package`）都必须在 `feature_261124_fastjson` 分支上执行，执行前先 `git branch --show-current` 确认。
>
> **执行状态（2026-11-24）**：步骤 1-12 已全部完成，结果见[执行记录 §1/§5](./fastjson升级2.0.66-执行记录.md)。

- [x] 1. 逐仓库 `git fetch`，基于 `origin/preview`（`sole/framework` 基于 `origin/master`）建 `feature_261124_fastjson`
- [x] 2. 有未提交改动的仓库先 `git stash`，记录 stash 名称
- [x] 3. **先跑基线**：在新分支上执行 `mvn dependency:tree -Dincludes=com.alibaba:fastjson,com.alibaba.fastjson2:fastjson2`，把各模块实际生效版本回填执行记录（`market/*` 六个仓库以此为准，不沿用静态判断），再开始改
- [x] 4. 扫描 fastjson 使用点，回填执行记录的语法清单
- [x] 5. 用 1.x 与 2.0.66 分别跑样例，回填执行记录的兼容性对照
- [x] 6. `sole/framework`：版本号升到 `1.0.28-sole-RELEASE`，`<fastjson.version>` 改 2.0.66，`mvn -DskipTests clean install` 到本地仓库
- [x] 7. 改业务 pom：直接声明/属性改为 2.0.66；仅经 `sole-api` 传递的仓库把 `sole.version` 升到 `1.0.28-sole-RELEASE`（同时经其他 `api` 的仓库按显式声明处理，不依赖传递），并按执行记录 §5 核对 sole 版本兼容性
- [x] 8. 改完复跑 `mvn dependency:tree -Dincludes=com.alibaba:fastjson,com.alibaba.fastjson2:fastjson2`，所有模块生效版本为 2.0.66
- [x] 9. `mvn -DskipTests clean compile` 通过
- [x] 10. `mvn -DskipTests package` 后检查 `BOOT-INF/lib/fastjson-*.jar` 为 2.0.66
- [x] 11. 回填执行记录：`fastjson版本`（改为 2.0.66）、`是否 stash`（实际是否 stash 及 stash 名称）、`是否升级sole版本`（需升级的填原版本号，否则留空）、`是否兼容`、`是否修改完毕且编译通过`、`其它说明`
- [x] 12. 汇总分支与 commit；按后续指示已 push 到 `origin/feature_261124_fastjson`（仍未提 MR）

## 6. 需求清单

| # | 项目 | 远程分支 | 本地路径 |
|---|---|---|---|
| 1 | acc/ams | preview | `inner/ams` |
| 2 | acc/lcs | preview | `inner/lcs` |
| 3 | bop/widek | preview | `inner/widek` |
| 4 | dam/cis | preview | `inner/cis` |
| 5 | dam/cos | preview | `market/cos` |
| 6 | dam/hub | preview | `inner/hub` |
| 7 | dam/lps | preview | `inner/lps` |
| 8 | dam/tds | preview | `inner/tds` |
| 9 | dap/bds | preview | `market/bds` |
| 10 | dap/hover | preview | `inner/hover` |
| 11 | sole/framework | master（无 preview） | `sole/framework` |
| 12 | support/brg | preview | `market/brg` |
| 13 | support/cbg | preview | `inner/cbg` |
| 14 | support/ccs | preview | `inner/ccs` |
| 15 | support/chg | preview | `inner/chg` |
| 16 | support/clg | preview | `inner/clg` |
| 17 | support/cns | preview | `market/cns` |
| 18 | support/css | preview | `inner/css` |
| 19 | support/fms | preview | `inner/fms` |
| 20 | support/goa | preview | `inner/goa` |
| 21 | support/goc | preview | `inner/goc` |
| 22 | support/goh | preview | `market/goh` |
| 23 | support/gos | preview | `inner/gos` |
| 24 | support/ics | preview | `inner/ics` |
| 25 | support/mail-support | preview | `inner/mail-support` |
| 26 | support/trs | preview | `market/trs` |

## 7. 升级 sole 的坑与兼容性检查

> 背景：本次通过升 `sole.version` 解决 fastjson 传递，实际遇到「编译通过 ≠ 兼容」。以下坑和检查方法需在后续升 sole 时执行。

### 7.1 已知坑（本次实际遇到）

| # | 版本跨度 | 坑 | 现象 | 处理 |
|---|---|---|---|---|
| 1 | 1.0.22 → 1.0.26+ | `ResponseUtils.success(String)` 被移除 | 1.0.22 该重载写 `msg`；1.0.26 起只剩 `success(T)`，同一行源码自动改绑，编译通过但字符串从 `msg` 变 `data` | 文案场景改 `successMsg(...)`；数据场景确认调用方读 `data` |
| 2 | 1.0.22 → 1.0.28 | `CallableTask<T>` 由 raw `Callable` 收紧为 `Callable<T>` | `Collection<Callable<OtherType>>` 编译失败（tds 2 处） | 修正泛型声明；不改代码则不要升 sole |
| 3 | 1.0.22 → 1.0.27+ | `OkHttpAbsClientUtil` 从 `sole-web` 移到 `sole-core` | 旧 import `io.kyoto.sole.web.utils.OkHttpAbsClientUtil` 编译失败；旧位置 class 在 1.0.21~1.0.27 发布 jar 中是打包残留 | 改用 `io.kyoto.sole.util.OkHttpAbsClientUtil` |
| 4 | 1.0.22 → 1.0.28 | 移除 `ContextExecutor`/`ContextSupplier`、`ImageCompressionUtil.compressToTargetSizeFile`/`main`、`sole-mq QueueCreator.declareAndBindQueue*` | 编译期直接报错或运行期缺类 | 先 grep 引用；本次 7 个仓库均为 0 引用 |
| 5 | 1.0.22 → 1.0.28 | 依赖变化：sole-core 移除 `apm-toolkit-trace`，新增 `thumbnailator:0.4.20`；新增 `sole-data-mybatis-plus` 模块；log4j 2.17.2；fastjson 2.0.66 | boot jar 可能多/少 jar，或出现版本冲突 | 对比 boot jar `BOOT-INF/lib`；业务自己管理 log4j/thumbnailator 版本时以业务为准 |
| 6 | 1.0.22 → 1.0.28 | 框架内部行为变化（不改业务返回值） | `AbstractFacadeAspect` 反射取 `userNo` 写 MDC/上下文；`ProviderContextFilter` 清理 alarm flag；`AlarmLogUtil` 新增 Nacos `alarm.suppress.module.values`；`SoleTaskDecorator` 上下文修复；`ThreadPoolImpl` 改 `@Lazy`；`LogLevelNacosListener` 冷启动拉日志级别；`RedisLockServiceImpl` 新增重试重载（原 3 参行为不变） | 编译/打包之外，做一次启动 + 关键链路冒烟；关注日志/告警/上下文 |

### 7.2 兼容性检查方法（按版本差异，不只编译）

1. **定位版本提交**：
   ```bash
   git log --all --oneline --grep "sole-RELEASE"
   # 例：1.0.22=72c521b，1.0.26=0637970，1.0.27=8f50e4a
   ```
2. **源码 diff**：
   ```bash
   git diff <old>..<new> -- '*/src/main/java/**/*.java'
   git diff --numstat <old>..<new> -- '*/src/main/java/**/*.java'
   ```
   重点看**已有方法 body 的变化**，不要只看新增类。
3. **类/方法/字段 diff**：
   ```bash
   unzip -l old.jar | awk '{print $4}' | grep '.class$' | sort > /tmp/old.txt
   unzip -l new.jar | awk '{print $4}' | grep '.class$' | sort > /tmp/new.txt
   diff /tmp/old.txt /tmp/new.txt

   javap -protected -classpath old.jar <类名> > /tmp/o.txt
   javap -protected -classpath new.jar <类名> > /tmp/n.txt
   diff /tmp/o.txt /tmp/n.txt
   ```
   **同名重载被删**（如 `success(String)`）必须单独标记：这是编译器不会报错的高危项。
4. **调用点核对（关键）**：
   - 先 grep 方法名；
   - 对同名重载，不能靠源码类型猜：在**旧版本分支**上编译，`javap -c -l -p` 扫实际 invoke 的签名，定位“项目/行号/类名/方法”。
   ```bash
   # 旧版本编译后，扫实际调用 ResponseUtils.success(String)
   javap -c -l -p -classpath target/classes <类名> | grep "ResponseUtils.success:(Ljava/lang/String;)"
   ```
   本次 cns 5 处、css 4 处、fms 1 处就是这样定位的；`cis` 虽源码有 `success("Y")`，但调用的是本地包装类，字节码显示 `success(Object)`，实际不受影响。
5. **资源/配置 diff**：
   ```bash
   git diff <old>..<new> -- '*/src/main/resources/META-INF/**'
   ```
   核对 `spring.factories`、Dubbo filter、`@ConfigurationProperties` 键和默认值。
6. **POM/依赖 diff**：
   ```bash
   git diff <old>..<new> -- '*/pom.xml'
   ```
   新增依赖是否进 boot jar、是否和业务版本冲突；移除依赖是否被业务代码间接使用。
7. **验证层级**：
   - `mvn -DskipTests clean compile`：只证明签名存在；
   - `mvn -DskipTests -Dmaven.test.skip=true clean package` + 检查 `BOOT-INF/lib`：证明依赖收敛；
   - **启动应用 + 关键链路冒烟**：覆盖行为变化（日志/告警/上下文/线程池）。
   - 结论必须写清「编译通过 + 行为未验证」≠「兼容」。
