# 技术栈 profile：Java / Spring（java-spring）

适用项目：任何配置 `profile: java-spring` 的 Java / Spring Boot / Maven 多模块项目。
由 `af prompt` 按 `projects/<project>.yml` 的 `profile` 自动注入；不适用其他技术栈项目。

## 测试类型与覆盖

- **Service/Handler/Resolver** 改动：写 Mockito/单元测试，类名 `<被测类名>Test`（如 `HideBillServiceImplTest`），包路径与被测类一致。
- **Facade / *FacadeImpl** 改动：必须写集成测试（`@SpringBootTest` 或 TestController/HTTP 验证），**禁止只用纯 Mockito 的 `*FacadeImplTest` 代替**；Dubbo-only 新 API 优先 TestController，或至少有 `@SpringBootTest`。
- **生产 Controller** 改动：追加 MockMvc（或项目现有 Controller 测试方式）。
- **测试写法**：
  - 继承项目已有的 `*ApplicationTests` / 约定基类；先看同仓库同类测试照写，不复制其它仓库类名；
  - Facade 集成测注入**真实** `*FacadeImpl`（`@Resource`），不 Mock 被测 Service；
  - 外部 `*Client`、Dubbo Facade、Ehcache 等依赖用 `@MockBean`；同一 Controller 注入多个 Facade 时非本次被测的用 `@MockBean`；
  - 至少一条业务断言或 `assertNotNull(response)`，禁止空测试体；
  - 测试源码路径/类名要让 `-Dtest=<类名>` 能命中，否则 `Tests run: 0` 按失败处理。

## 禁止绕过

- 不创建/依赖 `src/test/resources/application.properties` 做“半套”覆盖；不新增测试局部配置文件绕过问题。
- 不修改 `maven-surefire-plugin`（如 `reuseForks`）或 pom 来绕过 Spring 上下文/cache 冲突。
- 不通过删测试、放宽断言、跳过用例、注释检查换通过。

## 并行/隔离硬规则

- **多个 `@SpringBootTest`（或继承 `*ApplicationTests` / 启动 Spring 容器）的测试类必须逐类执行**，禁止同一条 `-Dtest=A,B` 批量跑（同一 JVM 会导致 Ehcache/容器等单例冲突）。
  - 在项目配置开启 `isolate_extra: true` 时：`af verify <project> L1 --req <REQ> --extra ATest,BTest` 会自动拆成逐类命令；
  - Mockito 单元测试（不含 `@SpringBootTest`、不继承 Spring 基类）可以批量放一条命令。
- 需要进 **fork 测试 JVM** 的参数必须通过 Surefire `-DargLine` 传递（如 Nacos `-Dnacos.config.server-addr=... -Dnacos.config.namespace=...`）；不要只放 Maven 工程 `-D`，也不要把多个 `-D` 塞进一个引号字符串。

## 失败分类

| 类别 | 现象 | 处理 |
| --- | --- | --- |
| 跑法问题 | 缺 `-DargLine`、多个容器型测试同批、`-Dtest` 类名写错、Nacos namespace/地址不对 | 只改命令/参数重跑，不改源码/测试 |
| 源码问题 | 断言失败、缺 `@MockBean`、业务行为与用例不符、类名对但 `Tests run: 0` | 停止，不改测试/放宽断言；修复代码或补测试后重跑；无法推进用 `af block` 记录 |

## 报告

- `af verify` 自动记录命令/退出码/输出；使用外部测试流程（`skills.test: backend-service-autotest`）时用 `af record` 导入其结果；
- checkpoint 的「怎么验的」列出批次、命令（或证据路径）、`Tests run / Failures / Errors`，HTTP 探针状态（如有）；不能只写“测试通过”；
- `Tests run: 0` / `No tests found` / `No tests to run` 一律按失败处理。
