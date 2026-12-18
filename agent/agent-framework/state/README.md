# 项目状态（集中管理）

每个项目的 plan / 任务卡 / checkpoint 放在 `state/<project>/`：

```
state/<project>/
├── plan.md          # 计划与验收（唯一当前视图）
├── tasks/           # 任务卡 T01.md ...
└── checkpoints/     # 每片完成证据 T01.md ...
```

- 配置见 `projects/<project>.yml` 的 `state_dir`；
- 任务编号使用 `REQ-YYYYMMDD-NN/Txx`；同一需求跨项目使用相同 `REQ-...` 前缀，`af req <REQ-ID>` 可跨项目发现任务/任务卡/证据；证据文件名带 `REQ-ID`，不同需求不会互相覆盖；
- 这里的状态**不在项目 git 里**：提交代码时不会一起提交证据，PR 看不到 checkpoint，断点恢复要靠本目录 + 项目 git log 对齐；多人/多分支共用同一 `state/<project>` 时注意冲突；
- 需要长期留档时，可把对应 checkpoint 复制进提交说明/PR 描述。
