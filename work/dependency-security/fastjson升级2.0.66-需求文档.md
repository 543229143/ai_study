# fastjson 升级 2.0.66 需求文档

> 创建时间：2026-11-24
> 关联执行记录：[fastjson升级2.0.66-执行记录.md](./fastjson升级2.0.66-执行记录.md)

## 1. 背景与目标

把 27 个业务仓库（+ `sole/framework`）的 service/boot 模块 `com.alibaba:fastjson` 升级到 **2.0.66**（fastjson1 兼容包，坐标与包名不变），消除 1.2.75 / 1.2.83 的 autoType 反序列化风险；`*-api` 库模块仍保留 1.2.83（库模块，不进 boot jar）。

## 2. 范围

- 28 个项目，清单见 §6；实际改造 27 个业务仓库+ `sole/framework`。
- 新分支：统一基于远程 **preview** 拉 `feature_261124_fastjson`；`sole/framework` 无 preview，基于 **master**。
- `support/ics` 使用 sole 2.0.0，保持原版本，service 显式声明 `fastjson`/`fastjson2` 2.0.66。

## 3. 口径

1. **目标坐标**：`com.alibaba:fastjson:2.0.66`（`<name>fastjson1-compatible</name>`，底层依赖 `com.alibaba.fastjson2:fastjson2:2.0.66` + `fastjson2-extension`）。代码 import 不变。
   - 若项目直接声明了 `com.alibaba.fastjson2:fastjson2`（如 `goa` 的 2.0.48），必须一并改为 **2.0.66**，否则会盖掉兼容包传递进来的 2.0.66，出现内核版本混用。
2. **验收标准**：
   - 每个 service/boot 模块 `mvn dependency:tree -Dincludes=com.alibaba:fastjson,com.alibaba.fastjson2:fastjson2` 的**生效版本**为 `2.0.66`；`*-api` 库模块保留 1.2.83（不进 boot jar）。
   - `mvn -Dmaven.test.skip=true clean package` 后检查 `BOOT-INF/lib/fastjson-*.jar` 实际版本为 2.0.66（以最终构建产物为准，不看 pom）。
3. **最小改动**：**不新增 `dependencyManagement` / BOM**，直接改现有版本号：属性写法（`<fastjson.version>`）改属性值，字面量写法（`<version>1.2.83</version>`）改字面量；只在「实际使用 fastjson 的模块」调整，不往 api 模块扩散。
4. **传递依赖处理（要加）**：版本来自 `api` 传递的仓库，必须在业务模块显式新增直接依赖，并写明 `<version>2.0.66</version>`；`sole-api` 按 §7 规则处理（< 1.0.25 同样显式声明）。
   - 原因：这类仓库没有 fastjson 的 `<dependency>` 声明，改属性或排除都影响不到生效版本；在不使用 management/BOM 的前提下，**只有显式声明能锁定版本**。
   - 该声明加在 `*-service`（或实际使用模块）即可，不要加到 api 模块，避免把 fastjson 传递给下游。
   - **`sole-api` 传递的仓库按 §7 规则处理**：当前 sole < 1.0.25 时，service 模块显式声明 fastjson 2.0.66，不升 sole；当前 sole ≥ 1.0.25 时，`sole/framework` 升到 `1.0.28-sole-RELEASE`（`<fastjson.version>` 改 2.0.66，install/deploy 到私服），业务侧只升级 `sole.version`。
   - 执行顺序：`sole/framework` 先发版 → 需升 sole 的业务仓库再抬 `sole.version`；不升 sole 的仓库直接加显式依赖。
   - **其他 `api` 一律不接受**：如 `com.xr.dam:mds-api` 等带进来的 fastjson，不允许靠传递解决，必须在业务模块显式新增 `com.alibaba:fastjson:2.0.66`（`exclusion` 掉也不算数，代码仍需要这条依赖）。
   - **两种情况并存时以显式声明为准**：既经 `sole-api` 又经其他 `api` 传递的仓库，直接按“显式加 2.0.66”处理。
5. **编译验收**：`mvn -DskipTests clean compile`（Boot 3 项目用 JDK 17，其余 JDK 8）。
6. **兼容性**：编译通过 ≠ 运行时兼容，需按执行记录中的语法清单与兼容性对照逐项验证（编译 / 输出 / 行为三层）。

## 4. 交付物

1. 27 个业务仓库 + `sole/framework` 的 `feature_261124_fastjson` 分支；已 push 并合入 `dev`，未提 MR（`market/scs`、`market/sds` 已建分支、commit，并已合入 `dev`/`sit` push，待部署）。
2. 执行记录文档：项目终态表、语法清单、兼容性对照、dev 合并与部署结果。
3. 每个项目 `dependency:tree`、编译/打包结果。

## 5. 执行步骤

> 改造在 `feature_261124_fastjson` 分支执行，完成后合入 `dev`。
>
> **执行状态（2026-11-27）**：25 个仓库已完成编译/部署，ics 已部署镜像 `dev-56`。结果见[执行记录 §1/§5/§7](./fastjson升级2.0.66-执行记录.md)。
>
> **补充（2026-12-17）**：新增 `market/scs`、`market/sds`，已基于 `origin/preview` 建 `feature_261124_fastjson` 分支、完成改动并 commit：`scs-service` 直接声明 `1.2.83` → `2.0.66`；`sds-service` 仅经 sole-api 传递，按 §7（sole 1.0.22 < 1.0.25）显式声明 `fastjson:2.0.66`。两仓库代码 0 处 fastjson 引用，`dependency:tree` 生效版本为 2.0.66，编译通过；已合入 `dev` 和 `sit` 并 push（scs 根 pom 冲突取 dev/sit 版本，fastjson 取 feature）。

- [x] 1. 逐仓库 `git fetch`，基于 `origin/preview`（`sole/framework` 基于 `origin/master`）建 `feature_261124_fastjson`
- [x] 2. 有未提交改动的仓库先 `git stash`，记录 stash 名称
- [x] 3. **先跑基线**：在新分支上执行 `mvn dependency:tree -Dincludes=com.alibaba:fastjson,com.alibaba.fastjson2:fastjson2`，把各模块实际生效版本回填执行记录（`market/*` 六个仓库以此为准，不沿用静态判断），再开始改
- [x] 4. 扫描 fastjson 使用点，回填执行记录的语法清单
- [x] 5. 用 1.x 与 2.0.66 分别跑样例，回填执行记录的兼容性对照
- [x] 6. `sole/framework`：版本号升到 `1.0.28-sole-RELEASE`，`<fastjson.version>` 改 2.0.66，install 到本地仓库并 deploy 到私服
- [x] 7. 改业务 pom：直接声明/属性改为 2.0.66；仅经 `sole-api` 传递的仓库按 §7 规则处理（< 1.0.25 显式声明，≥ 1.0.25 升 `sole.version` 到 1.0.28）；同时经其他 `api` 的仓库按显式声明处理
- [x] 8. 改完复跑 `mvn dependency:tree -Dincludes=com.alibaba:fastjson,com.alibaba.fastjson2:fastjson2`，所有模块生效版本为 2.0.66
- [x] 9. `mvn -DskipTests clean compile` 通过
- [x] 10. `mvn -Dmaven.test.skip=true clean package` 后检查 `BOOT-INF/lib/fastjson-*.jar` 为 2.0.66
- [x] 11. 回填执行记录：`fastjson版本`、`sole 处理`、`是否兼容`、`是否修改完毕且编译通过`、`改动说明`
- [x] 12. 汇总分支与 commit；已 push `feature_261124_fastjson` 并合入 `dev`；25 个仓库完成 ETTI dev 部署（未提 MR）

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
| 27 | market/scs | preview | `market/scs` |
| 28 | market/sds | preview | `market/sds` |

## 7. 升级 sole 的决策规则

> 仅针对「通过升级 sole 1.x 传递 fastjson」的场景；sole 2.x（如 ics 的 2.0.0）保持原版本，service 显式声明 fastjson。

| 当前 sole 版本 | 处理 |
|---|---|
| < 1.0.25 | **不升 sole**；由 service 模块显式声明 `com.alibaba:fastjson:2.0.66` |
| ≥ 1.0.25 | 升级到 `1.0.28-sole-RELEASE`，由 sole-api 传递 fastjson 2.0.66 |

本次执行结果：

- < 1.0.25（不升 sole）：cis、cns、css、fms、goh（1.0.22）；hub、tds、bds、hover、brg、goc、cos、trs（1.0.22）、mail-support（1.0.21）显式声明 fastjson。
- ≥ 1.0.25（升到 1.0.28）：ams、lcs、goa（1.0.27）、ccs、gos（1.0.26）。
- ≥ 1.0.25 但 fastjson 已有直接声明、无需经 sole 传递：widek、lps（1.0.27）保持原 sole 版本。
- 无 sole：cbg、chg、clg，直接改 fastjson 属性。
- `ics`（sole 2.0.0）：保持 2.0.0，service 显式声明 `fastjson`/`fastjson2` 2.0.66。
