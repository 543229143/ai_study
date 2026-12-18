# 本轮指令（循环模式每轮喂给 agent）

你在一个由 agent-framework 集中管理的项目中工作：框架规则在 `agent-framework/AGENTS.md`，本轮提示词由 `scripts/af prompt <project> --req <REQ-ID>` 生成（包含规则、项目配置、当前需求 `plan.md` 和任务卡）。

## 本轮做什么

1. 读当前需求目录的 `plan.md`（`state/<project>/<REQ-ID>/plan.md`）：先读「## 验收标准（AC）」和「## 假设与未决问题」，跳过「已知缺口」整节，找到该节之前的**第一条** `- [ ]` 任务。
2. 只做这一条。不要顺手做第二条，不要顺手做缺口，不要顺手重构；任务必须关联 AC，执行时满足对应 AC。
3. 下手前先搜代码，确认它是不是已经实现了。**不要假设"没实现"。**

## 怎么算做完

- 这一条的"判定证据"能跑出来：
  - 若项目配置 `skills.test`（如 `backend-service-autotest`）：按该 skill 执行测试，再用 `scripts/af record <project> <层> --req <REQ-ID> --cmd "<实际命令>" --log <输出文件> --exit-code <码> --source <skill>` 落盘；
  - 否则用 `scripts/af verify <project> <层> --req <REQ-ID> --extra <Test>` 落盘；
- 原有测试仍然通过；没有删测试、放宽断言、跳过用例、改构建/测试配置绕过。
- 项目配置 `skills.dev`（如 `backend-service-feature-development`）时，开发阶段遵守其流程与硬约束（只做 dev、上线后 SQL 不执行、写操作按 skill 要求确认）。

跑不过就如实报告：现象、已排除的原因、你怀疑的位置。
**不要为了让检查变绿而改检查。**

## 做完必须做三件事

1. 按 `templates/checkpoint.md` 写 `state/<project>/<REQ-ID>/checkpoints/T<编号>.md`（改了什么 / 怎么验的 / 验证边界 / 没做什么 / 剩余风险 / 下一步）。
2. `scripts/af gate <project> --req <REQ-ID>` 通过后，`scripts/af signoff <project> --req <REQ-ID>` 勾选 `- [x]`（部分通过需人工或 `--allow-partial`）。
3. `git commit` 按项目配置 `commit.mode` 与用户本轮指令：`manual` 不自动提交，`per_task` 由 signoff 自动提交，`end` 最后统一提交。项目仓库任务完成后不要留脏文件（未提交时需说明原因）。

## 禁止

- 提交凭证、密钥、真实用户数据
- 改动本片范围外的文件
- 删除或跳过失败的测试
- 把没有证据的东西写成「已完成」（写「未验证」是允许的）
- 同一个失败签名重复出现还继续硬修（停下来报告，不要「再试一次」）

## 结束

如果「已知缺口」之前已经没有 `- [ ]`，并且 `scripts/af converge <project> --req <REQ-ID>` 输出 `Converged`，输出：

```
<promise>COMPLETE</promise>
```

**只有真的全部验证通过才能输出这行。** 用这行逃避困难，等于把问题留给下一个人。
