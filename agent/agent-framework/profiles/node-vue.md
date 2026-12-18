# 技术栈 profile：Node / Vue（node-vue）

适用项目：任何配置 `profile: node-vue` 的 Node / Vue / npm / Jest 项目。
由 `af prompt` 按 `projects/<project>.yml` 的 `profile` 自动注入；不适用 Java/Spring 项目。

## 测试与验收

- 组件/工具函数改动：补/改对应 `*.spec.js`，类名/路径遵循项目 Jest 约定，测试放在 `tests/unit/`；
- 至少一条有效业务断言，禁止空测试体；mock 只在必要时，禁止用 mock 跳过真实逻辑；
- 定向单测：`af verify <project> L1 --req <REQ> --extra <spec 名>`；
- 全量：`af verify <project> L2 --req <REQ>`（或 L4）；
- 构建验证（如项目配置了命令）：`npm run build:stage` 等由项目 commands 配置，不作为唯一正确性证据；
- 不通过改配置/忽略 ESLint/跳过测试换通过；至少跑改动相关测试，报告写清命令与 `Tests:` 结果；
- 页面交互/样式改动仍需人工/browser 验证（checkpoint 写未验证项与风险），不能只凭单测通过宣称 UI 可用。
