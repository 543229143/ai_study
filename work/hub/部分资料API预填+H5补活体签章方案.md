# 方案：渠道 API 预填资料 + 我方 H5 补活体/签章

**一句话：API 只做数据预填，活体、联系人、签章走我方 H5。**

---

## 一、结论

| 项 | 取值 |
|---|---|
| 渠道对接模式 | `hub_channel_config.integrate_mode = H5`（**不能配 API**，否则签章等渠道签，永久 pending） |
| 资料预填 | `PROFILES_ONE`（字段可选，非必填） |
| 补资料入口 | 我方 H5：`getH5Page` → `#/loading` → `/lps/api/u/pilot/apply/flow` |
| 活体 / 签章 | 我方 H5 完成；签章由我方发起（`needOurSendSign=1`） |

---

## 二、时序图（渠道 ↔ GOC / Hub / LPS）

```mermaid
sequenceDiagram
    autonumber
    participant CH as 渠道服务端
    participant GC as GOC
    participant HB as Hub
    participant LP as LPS / CIS
    participant H5 as 用户H5

    CH->>GC: POST profiles_one（手机号/证件/联系人/资料）
    GC->>GC: 开关校验 + 限频 + 解密
    GC->>HB: Dubbo ChannelFacade
    HB->>LP: syncUserAllInfoFromHub
    LP-->>HB: 同步结果
    HB-->>GC: H5 入口URL（getH5Page）
    GC-->>CH: 加密响应 { url }

    CH-->>H5: 拉起该 URL
    H5->>HB: GET getH5Page（经 CLG）
    HB-->>H5: 302 ...?loadingPage=flow#/loading

    H5->>LP: apply/flow（entry_click）
    LP-->>H5: nextNode = 活体页（或缺失节点）
    H5->>LP: live_ok（活体完成）
    LP->>LP: 建 cust → 回写 customer_no
    H5->>LP: protocols_ok（协议）
    LP->>LP: 我方发起 CCS 个人签章
    H5->>LP: credit_submit_ok（进件）

    LP-->>HB: 授信结果
    HB-->>CH: 回调授信结果
```

---

## 三、给渠道的接口与回调

| 类型 | 接口 | 方向 |
|---|---|---|
| 接口 | `/goc/apihub/api/{channel}/profiles_one` | 渠道 → 我方（资料预填） |
| 接口 | `/goc/apihub/api/{channel}/scene_url` | 渠道 → 我方（取 H5 入口地址） |
| 回调 | 渠道提供的结果回调地址 | 我方 → 渠道（授信结果） |
| 回调 | 渠道提供的补件通知地址（可选） | 我方 → 渠道（机构要求补件） |

> `getH5Page`、`apply/flow` 是我方 H5 内部接口，不对渠道开放。

### 3.1 统一报文外壳

GOC 侧所有渠道接口共用：

```json
{
  "channelId": "HUB_XXX",
  "bizData": "加密后的业务报文",
  "sign": "签名"
}
```

响应：

```json
{ "code": "0", "msg": "成功", "bizData": "加密后的业务响应" }
```

### 3.2 `profiles_one`（资料预填）

请求 `bizData` 解密后（字段均可选，按渠道能力传）：

| 字段 | 说明 |
|---|---|
| `partnerUserNo` / `openId` | 渠道用户唯一标识（定位用户，必传） |
| `mobile` | 手机号（无用户时用于创建） |
| `idCardInfo` | 姓名、身份证号、正反面图、识别厂商、有效期、签发机关 |
| `faceDetectInfo` | 人脸图、分数、检测状态、厂商（不传则 H5 补活体） |
| `contactList` | 联系人（姓名、关系、手机号），不能与本人同名同号 |
| `individualInfo` | 个人信息（婚姻、学历、居住、月收入、借款用途等） |
| `companyInfo` | 单位名称、职位、单位地址、收入 |
| `residentialInfo` | 省市区、详细地址 |
| `bankCardList` | 银行卡（可选） |

响应：`{ "status": "1", "desc": "成功", "url": "H5 入口地址" }`

### 3.3 `scene_url`（取 H5 入口）

请求：`{ partnerUserNo / openId, sceneType: "1"(联登) }`
响应：`{ "url": "https://{host}/clg/hub/api/p/apply/getH5Page?..." }`

### 3.4 授信结果回调（我方 → 渠道）

```json
{
  "partnerUserNo": "渠道用户号",
  "partnerApplyNo": "渠道进件号",
  "status": "1-通过 / 2-拒绝 / 3-处理中",
  "creditAmount": "授信额度",
  "reasonCode": "拒绝码",
  "reasonDesc": "拒绝原因"
}
```

---

## 四、前提条件

1. `integrate_mode = H5`
2. `productCode + channelId` 流程模板已配置
3. CCS 协议模板已配置
4. 渠道开关打开、渠道信息存在
5. 前端版本支持 `eqbFaceSupported`（E签宝活体）

---

## 五、注意事项

| 项 | 说明 |
|---|---|
| 入口 URL 有效期 | 默认 600s，过期降 `#/login`；延迟推送需调大 |
| 必须先 `entry_click` | 流程实例在此创建，直接调 `ocr_ok` 拿不到 order |
| 活体必须做一次 | 渠道传了 H5 跳过；没传 H5 补；两边都不做则 cust 建不出、流程卡死 |
| 二次上报只能只多不少 | OCR 少传字段会把记录覆盖成不完整，`ocrStatus` 变 0，需重做 OCR |
| 联系人按 `contactType` 覆盖 | 旧类型不删除，查询可能返回多条 |
| 换手机号 = 新用户 | 资料不继承，除非配了共享渠道 |
| 已建客户后换身份证 | 被 `customer_no` 绑定拦截，不会覆盖 |
