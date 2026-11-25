# youqianshenghuo 接口 20s 读超时 —— 抓包取证方案

> 版本：v1.0
> 日期：2026-11-25
> 目标：用不可否认的链路层证据，定性「请求已到达对端、响应未返回」这一卡点，完成责任划分。

---

## 一、背景

### 1.1 现象

goa 服务部分 pod 调用 youqianshenghuo（域名 `*.yqianlife.com`，IP `8.138.147.186:443`）的接口时，出现**精确 20 秒读超时**，业务侧表现为失败。

### 1.2 关键时间点（北京时间 CST）

| 时段 | 报错数 | 涉及 pod | 形态 |
|---|---|---|---|
| 11-24 08:38–08:43 | 43 | 5 个（kr2pb 15 / phkzd 12 / rtwps 7 / xvzgt 5 / 478x7 4） | 单段约 5 分钟，pod 依次接力 |
| 11-24 10:15–10:30 | 49 | 3 个（478x7 19 / xvzgt 18 / qn47b 12） | 4 段突发，跨度 13 分钟，pod 重复出现 |

### 1.3 聚焦样本：kr2pb（172.20.7.62）08:38 段

| 发起时刻 | 结果 |
|---|---|
| 08:38:16.599 – 08:38:35.532 | 11 笔全部超时（check 10 + queryAgreement 1），区间内成功数 0 |
| 08:38:39.124 | 成功 929ms |
| 08:38:41.301 | 成功 205ms |
| 08:39:04.053 – 08:39:11.781 | 继续成功 4 笔（186 / 422 / 150 / 139ms） |
| 08:39:13.461 – 08:39:20.545 | 3 笔超时，区间内成功数 0 |
| 08:39:27.856 | 耗时 20008ms，未抛超时但耗时等于上限（存疑，疑为超时后重试成功） |
| 08:39:39.007 / 08:39:44.041 | 成功 231ms / 189ms |

统计：**14 笔超时 + 8 笔干净成功 + 1 笔 20008ms 存疑**。

### 1.4 已确认的对端信息

对端反馈：

- 请求 **50ms 内到达**其系统
- 业务系统 **1 秒内处理完成**
- 这 11 笔中，**10 笔业务系统有日志**，**1 笔无日志**

### 1.5 我方已排除的因素

| 检查项 | 结论 |
|---|---|
| 该 pod 调用其它机构 | 全部正常 → 排除 pod 网络栈/CNI |
| 同期其它 pod 调用该机构 | 正常（毫秒级）→ 排除出口 IP 被限流、专线整体故障 |
| 调用量 | 该机构全部接口 69 次/分钟 ≈ 1.15 QPS → 排除“我方压垮对端” |
| 失败率 | 11/69 ≈ 16%，84% 正常返回 → 排除“对端整体故障/整体变慢” |
| 本机公网直连测试 | 5 秒 26 次全部成功（TCP 37ms / TLS ~90ms），路径可达 |

### 1.6 当前结论与边界

**已成立**：

- 请求正常到达对端，业务也正常处理完成
- 但我方在 20 秒内未收到任何响应字节
- 同一时刻、同一 pod、同一目标，另有请求在毫秒级正常返回
- 故障只落在一台 pod 上 → 是**连接级**，不是共享资源级

**未证实**：

- 响应是「对端没写出来」还是「写出来了但回程丢失」
- 是否可归因于 `$request_time` 卡在网关出口

这两点只能靠**抓包**定死。

---

## 二、卡点分层模型

一次调用要经过：

```
goa pod → 我方 NAT/防火墙 → 运营商/公网 → 对端入口(WAF/LB/Nginx) → 对端应用(userAccess)
```

对端「业务系统 1 秒处理完」只证明落到了最后一跳。往回推：

| 层 | 已证 | 还缺什么 |
|---|---|---|
| goa pod 发出 | 日志有发起时刻 | 抓包确认字节出网卡 |
| 我方 NAT/FW | 其它 pod 正常 | 该 5-tuple 的会话状态 |
| 公网路径 | 本机可直连 | 该时段回程是否丢包 |
| 对端入口 | 50ms 收到 | `$request_time` / `$body_bytes_sent` |
| 对端应用 | 1s 处理完 | — |

**唯一能同时覆盖第 1、2、3 层、且不依赖对方配合的证据，就是抓包。**

---

## 三、目标

1. 复现时抓到「请求已发出、响应零字节」的直接证据
2. 拿到该连接的本地 5-tuple，可与 Java 日志、对端 access log 三方对齐
3. 形成一份可以发给机构的、不可反驳的材料
4. 若证据指向我方，同样能快速定位到具体网络设备（不是应用代码）

**非目标**：不压测对端、不使用真实业务请求做长跑、不改动业务逻辑。

---

## 四、方案总览

| 手段 | 必要性 | 作用 |
|---|---|---|
| **节点侧抓包（全 pod）** | **必须** | 证明「20 秒零回程」 |
| 对端日志字段索取 | 必须 | 拿到 `$request_time` 定性对端出口 |
| 我方 NAT 会话检查 | 备用 | 仅在抓包指向我方时启用 |

抓包为主，对端日志为辅。OkHttp 连接级打点（`EventListener`）本次不启用，仅作为后续长期监控的备选手段。

---

## 五、抓包方案（主）

### 5.1 范围与容量

| 项 | 值 |
|---|---|
| 抓取对象 | 全部 goa pod（每 pod 独立进程、独立目录） |
| 过滤条件 | `host 8.138.147.186 and port 443` |
| 抓取长度 | `-s 128`（仅包头，TLS 内容不可解也无需要） |
| 分片 | `-G 3600`，每小时一片 |
| 保留 | 最近 8 片（滚动删除） |
| 单台 pod 体积 | 约 **40 MB / 8 小时**（8 个文件，约 5 MB/个） |
| 20 pod 总量 | 约 800 MB |

### 5.2 单 pod 抓包脚本

在**每个节点**上创建 `/data/capture_one.sh`：

```bash
sudo tee /data/capture_one.sh >/dev/null <<'EOF'
#!/bin/bash
# $1=容器PID $2=pod名 $3=小时数
PID="$1"; NAME="$2"; HOURS="${3:-8}"
D="/data/pcap_yq/$NAME"
mkdir -p "$D"
END=$(( $(date +%s) + HOURS * 3600 ))
while [ "$(date +%s)" -lt "$END" ]; do
  if [ ! -d "/proc/$PID" ]; then
    echo "$(date '+%F %T') pid $PID gone, pod $NAME 可能重启" >> "$D/error.log"
    exit 1
  fi
  # -G 3600：每小时一片；-W 1：写满一片即退出，由外层循环续下一个
  nsenter -t "$PID" -n tcpdump -i any -n -s 128 -G 3600 -W 1 \
    -w "$D/yq_%Y%m%d_%H%M%S.pcap" 'host 8.138.147.186 and port 443' >/dev/null 2>&1
  # 保留最近 HOURS 片
  ls -1t "$D"/yq_*.pcap 2>/dev/null | tail -n +$(( HOURS + 1 )) | xargs -r rm -f
done
EOF
sudo chmod +x /data/capture_one.sh
```

**关键点**：`nsenter -n` 进入 pod 的网络命名空间，用**宿主机的 tcpdump** 抓包。

- pod 镜像没装 tcpdump 也能用
- 看到的源端口就是 Java 里的本地端口，可直接对号
- 不污染容器内文件系统

### 5.3 批量启动脚本

```bash
sudo tee /data/capture_all.sh >/dev/null <<'EOF'
#!/bin/bash
# $1=小时数  $2=pod名过滤（默认 goa）
HOURS="${1:-8}"; FILTER="${2:-goa}"
mkdir -p /data/pcap_yq

for CPID in $(sudo crictl ps -q); do
  INFO=$(sudo crictl inspect "$CPID" 2>/dev/null) || continue
  NAME=$(echo "$INFO" | jq -r '.status.labels["io.kubernetes.pod.name"] // empty')
  PID=$(echo "$INFO"  | jq -r '.info.pid // empty')
  [ -z "$NAME" ] || [ -z "$PID" ] && continue
  case "$NAME" in *$FILTER*) ;; *) continue ;; esac
  [ -d "/proc/$PID" ] || continue
  if pgrep -f "capture_one.sh $PID" >/dev/null; then continue; fi
  nohup /data/capture_one.sh "$PID" "$NAME" "$HOURS" >/dev/null 2>&1 &
  echo "$(date '+%F %T') start $NAME pid=$PID"
done
EOF
sudo chmod +x /data/capture_all.sh
```

### 5.4 启动步骤

```bash
# 1. 确认磁盘
df -h /data

# 2. 本节点启动全部 goa pod
sudo /data/capture_all.sh 8 goa

# 3. 多节点批量（从跳板机）
for n in $(kubectl get nodes -o name | cut -d/ -f2); do
  scp /data/capture_one.sh /data/capture_all.sh "$n":/data/
  ssh "$n" "sudo chmod +x /data/capture_*.sh && sudo /data/capture_all.sh 8 goa"
done
```

### 5.5 健康检查

```bash
pgrep -fc capture_one.sh                  # 本节点进程数
ls -lh /data/pcap_yq/ | tail -10          # 各 pod 目录落盘情况
# 单点验证（任一 PID）
sudo nsenter -t $PID -n tcpdump -i any -c 3 -nn 'host 8.138.147.186 and port 443'
```

### 5.6 停止与回收

```bash
# 停止
sudo pkill -f capture_one.sh
sudo pkill -f 'tcpdump.*8.138.147.186'

# 打包（每节点一份）
sudo tar czf /data/yq_$(hostname)_$(date +%m%d).tgz -C /data/pcap_yq .

# 清理
sudo rm -rf /data/pcap_yq
```

### 5.7 注意事项

| 风险 | 处理 |
|---|---|
| pod 重启 → PID 失效 | 脚本写 `error.log` 后退出，重跑 `capture_all.sh` |
| pod 漂移到其它节点 | 原节点抓不到，在新节点重跑即可 |
| `/data` 空间不足 | 降 `-s 96`，或把 `HOURS` 调到 4 |
| 节点时间不准 | 抓包前 `date` 确认与日志时区一致（CST） |

---

## 六、判读标准

### 6.1 抓包维度

对每条连接看：**发出请求后，20 秒内是否收到任何回程数据包**。

| 抓包现象 | 结论 | 责任 |
|---|---|---|
| 有出向数据，20s 内**零回程** | 我方已发出，对端未返回任何字节 | 对端入口或其内部 |
| 有回程数据，但应用未收到 | 数据到网卡，TLS/应用层问题 | 需进一步排查（可能性极低） |
| SYN 无 SYN-ACK | 连接未建立 | 网络中间或对端 |
| 有 RST/FIN | 对端主动断连 | 对端 |

### 6.2 与对端日志交叉

| 我方抓包 | 对端 `$request_time` | 结论 |
|---|---|---|
| 零回程 | ≈20s | 卡在**对端网关写回**，与我方无关 |
| 零回程 | ≈1s 且 `$body_bytes_sent` 很小 | Nginx 已交出，但数据未离开；继续看对端出口 |
| 零回程 | ≈1s 且响应体较大 | Nginx 已把响应写入内核，丢在回程 → 双方同时抓包 |
| 有回程 | — | 数据已到我们网卡，转我方应用层排查 |

### 6.3 连接归组

同一源端口出现多次 `failed` → 证明**同一条连接被反复复用**，坐实连接级故障。
不同源端口 → 多条连接先后出问题，指向对端按连接/实例处理。

---

## 七、时间计划

| 阶段 | 时间 | 动作 |
|---|---|---|
| 阶段 0 | 立即（09:15 前后） | 全节点启动 8 小时抓包，验证进程与落盘 |
| 阶段 1 | 10:15 前后 | 重点观察，记录复现时刻 |
| 阶段 2 | 复现后 30 分钟内 | 定位对应小时分片，跑分析脚本 |
| 阶段 3 | 当日 | 发邮件索取 `$request_time` |
| 阶段 4 | 证据齐备后 | 三方（我方/对端/网络）对表，定责 |
| 阶段 5 | 收尾 | 停抓包、打包归档、清理 `/data` |

> 昨日高发点为 **10:15–10:30**，当前启动 8 小时窗口（09:15–17:15）正好覆盖。

---

## 八、附录

### 8.1 分析脚本

`analyze_yq.sh`（位于 `/Users/zhaoxin/code/inner/analyze_yq.sh`），用于找出「已发出数据但长时间无回程」的连接。

```bash
sudo TH=15 bash /data/analyze_yq.sh /data/pcap_yq/<pod>/yq_20261125_1015.pcap
```

输出示例：

```
客户端                    服务端                出向包 回向包 最长空窗 空窗数 RST/FIN
10.1.2.3.54321           8.138.147.186.443        2      2    20.0s      1      1
空窗明细（> 15s）:
  - 20.00s 空窗, 起于 +5.1s
```

### 8.2 连接参数现状

`GosOkHttpAbsClient.initBuilder()`：

| 参数 | 值 |
|---|---|
| connectTimeout | 10s |
| writeTimeout | 20s |
| readTimeout | 20s |
| ConnectionPool | 200 个 / 5 分钟 keepAlive |
| retryOnConnectionFailure | true |
| pingInterval | **未配置** |
| OkHttp 版本 | 4.9.3 |

### 8.3 相关文件

| 文件 | 说明 |
|---|---|
| `/Users/zhaoxin/code/inner/capture_yq.sh` | 本机抓包（macOS，环形滚动） |
| `/Users/zhaoxin/code/inner/analyze_yq.sh` | pcap 分析（macOS / Linux 通用） |

### 8.4 后续优化建议（非本次范围）

| 措施 | 目的 |
|---|---|
| 幂等接口单独配 5s 读超时 + 重试 | 把 20s 挂起压到 5s |
| `pingInterval(10s)` | 死连接被判定后不再复用 |
| `callTimeout(25s)` | 防重试叠加拖长总耗时 |
| 对端应答超时告警 | 提前发现同类问题 |
