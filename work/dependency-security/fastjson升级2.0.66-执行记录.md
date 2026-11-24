# fastjson 升级 2.0.66 执行记录

> 创建时间：2026-11-24
> 关联需求文档：[fastjson升级2.0.66-需求文档.md](./fastjson升级2.0.66-需求文档.md)
> 目标：全部模块 `com.alibaba:fastjson` 为 **2.0.66**，无 1.2.x 残留；新分支 `feature_261124_fastjson`（`sole/framework` 基于 master）。

## 1. 项目执行表

> fastjson 版本为 2026-11-24 静态扫描 + 已有 `dependency:tree` 结果，**仅作初稿**；执行时一律以新分支 `feature_261124_fastjson` 上实跑的 `dependency:tree` 为准，先回填基线再改。
> 「是否 stash」= 建新分支前工作区是否有未提交改动。
> 「是否升级sole版本」= 需要升级时填**当前（升级前）的 sole 版本号**；不需要升级留空。

| # | 项目 | 远程分支 | 本地路径 | fastjson版本 | 是否 stash | 是否升级sole版本 | 是否兼容 | 是否修改完毕且编译通过 | 其它说明 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | acc/ams | preview | `inner/ams` | 1.2.83（传递，来自 sole-api；根 pom 的 `fastjson.version` 属性未生效） | 是（2 个文件） | 1.0.27-sole-RELEASE | 待执行 | 待执行 | 来自 sole-api，不单独引；随 sole 版本升级；死属性需删除 |
| 2 | acc/lcs | preview | `inner/lcs` | 1.2.83（传递，来自 sole-api） | 是（2 个文件） | 1.0.27-sole-RELEASE | 待执行 | 待执行 | 来自 sole-api，不单独引；随 sole 版本升级 |
| 3 | bop/widek | preview | `inner/widek` | 1.2.83（直接，根属性 + `widek-sec`/`widek-svc` 两处） | 是（1 个文件） |  | 待执行 | 待执行 | 两处声明需同时改，避免只改一处 |
| 4 | dam/cis | preview | `inner/cis` | 1.2.83（传递，来自 sole-api） | 否 | 1.0.22-sole-RELEASE | 待执行 | 待执行 | 来自 sole-api，不单独引；随 sole 版本升级 |
| 5 | dam/cos | preview | `market/cos` | 1.2.83（直接，根 pom） | 否 |  | 待执行 | 待执行 | 待 tree 复核 |
| 6 | dam/hub | preview | `inner/hub` | 1.2.83（直接，字面量） | 否 |  | 待执行 | 待执行 | 字面量在 `hub-service`；另经 mds-api 传递，已有直接声明，改版本即可 |
| 7 | dam/lps | preview | `inner/lps` | 1.2.83（直接，字面量） | 是（1 个文件） |  | 待执行 | 待执行 | 另经 mds-api 传递，已有直接声明，改版本即可 |
| 8 | dam/tds | preview | `inner/tds` | 1.2.83（直接，字面量） | 否 |  | 待执行 | 待执行 | 历史上已有 `feature_20250701_fastjson` 分支，注意区分 |
| 9 | dap/bds | preview | `market/bds` | 1.2.83（直接，根 pom） | 否 |  | 待执行 | 待执行 | 待 tree 复核 |
| 10 | dap/hover | preview | `inner/hover` | 1.2.83（直接，字面量） | 否 |  | 待执行 | 待执行 |  |
| 11 | sole/framework | master（无 preview） | `sole/framework` | 1.2.83（`sole-api` 依赖 `${fastjson.version}`） | 否 |  | 待执行 | 待执行 | 自身发版：升到 `1.0.28-sole-RELEASE`，改 `<fastjson.version>` 为 2.0.66，本地 install |
| 12 | support/brg | preview | `market/brg` | 1.2.83（传递，来自 sole-api，仅有 exclusion；另经 mds-api） | 否 |  | 待执行 | 待执行 | 经 sole-api + mds-api 传递；mds-api 不豁免，必须显式声明 2.0.66（两种来源并存时以显式声明为准） |
| 13 | support/cbg | preview | `inner/cbg` | 2.0.50（直接，根属性 + 声明） | 否 |  | 待执行 | 待执行 | 已在兼容包上，只需抬版本 |
| 14 | support/ccs | preview | `inner/ccs` | 1.2.83（传递，来自 sole-api） | 否 | 1.0.26-sole-RELEASE | 待执行 | 待执行 | 来自 sole-api，不单独引；随 sole 版本升级 |
| 15 | support/chg | preview | `inner/chg` | 2.0.50（直接，根属性 + 声明） | 否 |  | 待执行 | 待执行 | 只需抬版本 |
| 16 | support/clg | preview | `inner/clg` | 2.0.50（直接，根属性 + 声明） | 否 |  | 待执行 | 待执行 | 只需抬版本 |
| 17 | support/cns | preview | `market/cns` | 1.2.83（传递，来自 sole-api） | 否 | 1.0.22-sole-RELEASE | 待执行 | 待执行 | 来自 sole-api，不单独引；随 sole 版本升级；待 tree 复核 |
| 18 | support/css | preview | `inner/css` | 1.2.83（传递，来自 sole-api） | 是（1 个文件） | 1.0.22-sole-RELEASE | 待执行 | 待执行 | 来自 sole-api，不单独引；随 sole 版本升级 |
| 19 | support/fms | preview | `inner/fms` | 1.2.75（直接，字面量） | 是（2 个文件） |  | 待执行 | 待执行 | 版本跳两档，重点回归 |
| 20 | support/goa | preview | `inner/goa` | 1.2.83（传递，来自 sole-api）+ 直接声明 `fastjson2:2.0.48` | 是（2 个文件） | 1.0.27-sole-RELEASE | 待执行 | 待执行 | 来自 sole-api，不单独引；随 sole 版本升级；`fastjson2` 同步升 2.0.66（2 个 Java 文件使用 fastjson2 API）；代码量最大（709 个文件） |
| 21 | support/goc | preview | `inner/goc` | 1.2.83（直接，字面量） | 否 |  | 待执行 | 待执行 |  |
| 22 | support/goh | preview | `market/goh` | 1.2.83（传递，来自 sole-api，仅有 exclusion） | 否 | 1.0.22-sole-RELEASE | 待执行 | 待执行 | 来自 sole-api，不单独引；随 sole 版本升级；待 tree 复核 |
| 23 | support/gos | preview | `inner/gos` | 1.2.83（传递，来自 sole-api，仅 exclusion） | 否 | 1.0.26-sole-RELEASE | 待执行 | 待执行 | 来自 sole-api，不单独引；随 sole 版本升级；`gos-service` 有多个 exclusion |
| 24 | support/ics | preview | `inner/ics` | 无（0 处使用，sole 2.0.0 不再引 fastjson） | 否 |  | N/A | N/A | 无需改动，不出分支 |
| 25 | support/mail-support | preview | `inner/mail-support` | 1.2.75（直接，字面量） | 否 |  | 待执行 | 待执行 | 版本跳两档，重点回归 |
| 26 | support/trs | preview | `market/trs` | 1.2.83（传递，来自 sole-api，仅有 exclusion；另经 mds-api） | 否 |  | 待执行 | 待执行 | 经 sole-api + mds-api 传递；mds-api 不豁免，必须显式声明 2.0.66（两种来源并存时以显式声明为准） |

## 2. 语法清单

> 规则：按「版本 + 语法」去重，一行一条；应用与出现次数另列，便于核对改动覆盖。

| fastjson 版本 | 语法 / API | 使用应用 | 出现次数 | 备注 |
|---|---|---|---|---|
| 待扫描 | 待扫描 | — | — | — |

## 3. 兼容性对照

> 判定三层：编译（API 是否存在）、输出（序列化结果是否一致）、行为（反序列化/异常/autoType）。

| fastjson 版本 | 语法 / API | 1.x 行为 | 2.0.66 行为 | 是否兼容 | 说明 |
|---|---|---|---|---|---|
| 待执行 | 待执行 | — | — | — | — |

## 4. sole 兼容性核对提示（给执行者）

> 目标：判断业务仓库从当前 sole 版本升到 `1.0.28-sole-RELEASE` 是否兼容。跨度大的（1.0.21/1.0.22 → 1.0.28）优先做。

**可用材料**

- sole 源码：`/Users/zhaoxin/code/sole/framework`（含 `changelog/` 目录）
- 本地仓库：`~/.m2/repository/io/kyoto/sole-*/<原版本>/` 与 `/1.0.28-sole-RELEASE/`（install 后才存在）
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
unzip -l ~/.m2/repository/io/kyoto/sole-api/1.0.28-sole-RELEASE/sole-api-1.0.28-sole-RELEASE.jar | awk '{print $4}' | sort > /tmp/new.txt
unzip -l ~/.m2/repository/io/kyoto/sole-api/<原版本>/sole-api-<原版本>.jar | awk '{print $4}' | sort > /tmp/old.txt
diff /tmp/old.txt /tmp/new.txt

# 单个类/方法签名
javap -classpath ~/.m2/repository/io/kyoto/sole-api/1.0.28-sole-RELEASE/sole-api-1.0.28-sole-RELEASE.jar io.kyoto.xxx.Yyy
```

## 5. 备注

- 本次只做本地分支与本地 commit，不 push、不提 MR；需要推送时单独确认。
- `sole/framework` 升 `1.0.28-sole-RELEASE` 后需 `mvn -DskipTests clean install` 到本地仓库，业务侧才能解析到新版本。
- `ics` 不在本次改动范围。
- log4j 升级另见《外部攻入视角-漏洞处置清单.md》。
