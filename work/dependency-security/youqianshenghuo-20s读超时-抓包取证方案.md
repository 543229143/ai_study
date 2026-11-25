# youqianshenghuo 接口 20s 读超时 —— 抓包取证方案

> 版本：v1.1
> 日期：2026-11-25
> 变更：主证据改为最外层出口；对端没有 access log；pod 抓包改为补充，允许遗漏。
> 目标：证明响应报文有没有进入我方网络。最外层 20 秒没有响应报文，材料即可交给对端。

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
- **没有 access log**，拿不到 `$request_time`、`$body_bytes_sent`、`$remote_port`

业务日志只说明应用收到了请求。响应字节有没有写上线路，对端证明不了。

### 1.5 我方已排除的因素

| 检查项 | 结论 |
|---|---|
| 该 pod 调用其它机构 | 全部正常 → 排除该 pod 网络栈整体故障 |
| 同期其它 pod 调用该机构 | 正常（毫秒级）→ 排除出口 IP 被限流、专线整体中断 |
| 调用量 | 该机构全部接口 69 次/分钟 ≈ 1.15 QPS → 排除「我方压垮对端」 |
| 失败形态 | 故障 pod 在故障区间内成功数为 0，同期其它 pod 仍成功 → 排除对端整体故障 |
| 本机公网直连测试 | 5 秒 26 次全部成功（TCP 37ms / TLS ~90ms），公网路径可达 |

同期正常的那些 pod 是否和故障 pod 在同一节点，还没核对。

### 1.6 当前结论与边界

**已成立**：

- 10/11 有对端业务日志，应用侧 1 秒内处理完。另外 1 笔没有业务日志，单独列，不和这 10 笔写成同一个结论
- 我方应用是精确 20 秒读超时。链路上有没有回程报文，还没有抓包
- kr2pb 在 08:38:16–08:38:35 的 11 笔全部超时，发起时间落在约 19 秒内，是多条连接一起失败

**本次要证**：

响应报文有没有进入我方最外层设备（改源地址的那一跳）。

---

## 二、卡点分层模型

```
goa pod → 节点 → 我方 NAT/防火墙（最外层） → 专线/公网 → 对端入口 → 对端应用
```

| 层 | 已有信息 | 本次怎么证 |
|---|---|---|
| 对端应用 | 10/11 有业务日志，1 秒内完成 | 不再向对端要 access log |
| 对端入口到我方最外层 | 没有 access log，写没写出未知 | **最外层抓包 / 会话表** |
| 最外层到节点 | 未看 | 最外层有回程、节点出口没有 |
| 节点到 pod | 应用读超时 | 节点出口有回程时，再看 pod 抓包 |

pod 网卡上的零回程，包可能丢在我方 NAT 或防火墙。定责要看最外层。

---

## 三、目标

1. 在改源地址的那一跳，抓到「请求已离开、20 秒没有响应报文」
2. 用 conntrack 把 NAT 后的地址和端口对回 pod、源端口和发起时刻
3. 形成可以发给机构的材料
4. 若回程已经进入我方，分出是防火墙到节点，还是节点到 pod

**非目标**：不压测对端、不用真实业务请求做长跑、不改业务逻辑。容器重启不用处理，个别连接漏抓不影响结论。

---

## 四、方案总览

| 手段 | 必要性 | 作用 |
|---|---|---|
| **最外层抓包** | **必须** | 响应报文有没有进入我方网络 |
| **这一跳的 conntrack** | **必须** | NAT 前后五元组对照；回复方向 packets 是否为 0 |
| pod 抓包 | 补充 | 仅当最外层已经看到响应 payload，还要往里拆时使用 |
| 对端 access log | 没有 | 不再作为证据 |

OkHttp `EventListener` 本次不启用。

---

## 五、抓包方案

### 5.1 先定位最外层

在一台正在跑 goa 的节点上：

```bash
date
ip route get 8.138.147.186
sudo conntrack -L -p tcp -d 8.138.147.186 2>/dev/null | head
```

- 会话里能看到 pod 源地址：SNAT 在本机，**每台跑 goa 的节点**都执行 5.2。节点名单用 `kubectl get pod -A -o wide | grep goa` 去重。
- 路由下一跳是防火墙或专线设备，本机会话里没有 pod 源地址：只在**那一台设备**上抓。设备不能跑 tcpdump 时，导出同一条会话，看回复方向的 packets。

下面的脚本按「本机就是最外层」来写。防火墙换成该设备上等价的抓包或会话导出，过滤条件相同。

### 5.2 最外层抓包

在最外层设备上创建 `/data/capture_edge.sh`：

```bash
sudo tee /data/capture_edge.sh >/dev/null <<'EOF'
#!/bin/bash
# 在改源地址的那一跳上执行。一个设备一份 tcpdump + 一份 conntrack。
set -u
HOST="${HOST:-8.138.147.186}"
PORT="${PORT:-443}"
IFACE="${IFACE:-}"
D=/data/pcap_yq
mkdir -p "$D"

if [ "$(id -u)" -ne 0 ]; then
  echo "需要 root" >&2
  exit 1
fi

TCPDUMP=$(command -v tcpdump || true)
[ -z "$TCPDUMP" ] && TCPDUMP=/usr/sbin/tcpdump
if [ ! -x "$TCPDUMP" ]; then
  echo "没有 tcpdump" >&2
  exit 1
fi

if [ -z "$IFACE" ]; then
  IFACE=$(ip route get "$HOST" | awk '{for (i=1;i<=NF;i++) if ($i=="dev") {print $(i+1); exit}}')
fi
if [ -z "$IFACE" ]; then
  echo "找不到出口网卡，请 IFACE=网卡名 bash $0" >&2
  exit 1
fi

{
  echo "==== $(date '+%F %T') ===="
  ip route get "$HOST"
  echo "iface=$IFACE"
} | tee "$D/route_$(hostname).txt"

if [ -f "$D/edge.pid" ] && kill -0 "$(cat "$D/edge.pid")" 2>/dev/null; then
  echo "tcpdump 已在运行 pid=$(cat "$D/edge.pid")"
else
  nohup "$TCPDUMP" -i "$IFACE" -nn -s 128 -U \
    -w "$D/edge_$(hostname)_$(date +%Y%m%d_%H%M%S).pcap" \
    "host $HOST and port $PORT" \
    >"$D/edge_$(hostname).log" 2>&1 &
  echo $! > "$D/edge.pid"
  sleep 0.5
  if ! kill -0 "$(cat "$D/edge.pid")" 2>/dev/null; then
    echo "tcpdump 启动失败" >&2
    cat "$D/edge_$(hostname).log" >&2
    exit 1
  fi
  echo "tcpdump pid=$(cat "$D/edge.pid") iface=$IFACE"
fi

CT=$(command -v conntrack || true)
[ -z "$CT" ] && CT=/usr/sbin/conntrack
if [ ! -x "$CT" ]; then
  echo "没有 conntrack，会话对照缺失。tcpdump 继续。" | tee -a "$D/edge_$(hostname).log"
elif [ -f "$D/ct.pid" ] && kill -0 "$(cat "$D/ct.pid")" 2>/dev/null; then
  echo "conntrack 已在运行 pid=$(cat "$D/ct.pid")"
else
  nohup "$CT" -E -p tcp -d "$HOST" -o timestamp \
    >>"$D/conntrack_$(hostname).log" 2>&1 &
  echo $! > "$D/ct.pid"
  sleep 0.5
  if ! kill -0 "$(cat "$D/ct.pid")" 2>/dev/null; then
    echo "conntrack 未运行，见 $D/conntrack_$(hostname).log。tcpdump 继续。" >&2
  else
    echo "conntrack pid=$(cat "$D/ct.pid")"
  fi
fi
EOF
sudo chmod +x /data/capture_edge.sh
```

`-nn` 保证端口保持数字 `443`。`-U` 让抓包过程中文件就可读。不按小时切文件，避免没流量时进程不轮转。

### 5.3 启动与检查

```bash
df -h /data
date
sudo /data/capture_edge.sh

# 进程还在，日志里没有报错
ps -fp "$(cat /data/pcap_yq/edge.pid)"
ls -lh /data/pcap_yq/
tail -n 5 /data/pcap_yq/conntrack_$(hostname).log
```

conntrack 里一条连接有两段地址。前一段是 pod，后一段是 NAT 之后，对端如果能看到源端口，看到的是后一段的 `dport`：

```
src=172.20.7.62 dst=8.138.147.186 sport=54321 dport=443
src=8.138.147.186 dst=公网IP sport=443 dport=40001
```

抓包里的客户端是 `公网IP.40001`，对回 `172.20.7.62:54321`。

### 5.4 停止与回收

```bash
kill "$(cat /data/pcap_yq/edge.pid)" "$(cat /data/pcap_yq/ct.pid)" 2>/dev/null
for p in /data/pcap_yq/pod_*.pid; do
  [ -f "$p" ] && kill "$(cat "$p")" 2>/dev/null
done

sudo tar czf /data/yq_$(hostname)_$(date +%m%d).tgz -C /data/pcap_yq .
# 分析完成后再删
# sudo rm -rf /data/pcap_yq
```

### 5.5 pod 抓包（补充）

最外层已经看到响应 payload、还要区分「节点到 pod」时才需要。漏抓、容器重启导致中断，都不影响 5.2 的结论。一个 pod 只起一份，写的是 pod 网络命名空间。

```bash
sudo tee /data/capture_pod.sh >/dev/null <<'EOF'
#!/bin/bash
set -u
HOST="${HOST:-8.138.147.186}"
FILTER="${1:-goa}"
D=/data/pcap_yq
mkdir -p "$D"
command -v jq >/dev/null || { echo "需要 jq" >&2; exit 1; }
command -v crictl >/dev/null || { echo "需要 crictl" >&2; exit 1; }

n=0
for CPID in $(crictl ps -q); do
  INFO=$(crictl inspect "$CPID" 2>/dev/null) || continue
  NAME=$(echo "$INFO" | jq -r '.status.labels["io.kubernetes.pod.name"] // empty')
  PID=$(echo "$INFO" | jq -r '.info.pid // empty')
  case "$NAME" in *$FILTER*) ;; *) continue ;; esac
  [ -n "$PID" ] && [ -d "/proc/$PID" ] || continue
  if [ -f "$D/pod_${NAME}.pid" ] && kill -0 "$(cat "$D/pod_${NAME}.pid")" 2>/dev/null; then
    continue
  fi
  nohup nsenter -t "$PID" -n tcpdump -i any -nn -s 128 -U \
    -w "$D/pod_${NAME}.pcap" "host $HOST and port 443" \
    >"$D/pod_${NAME}.log" 2>&1 &
  echo $! > "$D/pod_${NAME}.pid"
  echo "$(date '+%F %T') pod $NAME pid=$PID tcpdump=$!"
  n=$((n + 1))
done
echo "started $n"
EOF
sudo chmod +x /data/capture_pod.sh
sudo /data/capture_pod.sh goa
```

启动后看对应的 `pod_<名字>.log`。有报错就这一份作废，不用补。

### 5.6 注意事项

| 项 | 处理 |
|---|---|
| 抓包中途少几点、容器重启 | 不用处理 |
| 节点时间 | 开抓前 `date`，与业务日志同为 CST |
| `/data` 不够 | 单节点按 1 QPS、`-s 128` 跑一天，体积可以忽略 |
| conntrack 无输出 | 这条路径的 SNAT 不在本机，改到 5.1 的下一跳 |

---

## 六、判读标准

最外层 pcap 和 pod pcap **分开分析**。判读只看最外层那一份。

从请求 payload 发出起，到本端或对端的 FIN/RST，或到抓包结束：

| 最外层现象 | 结论 |
|---|---|
| 无回程（一个回程包都没有） | 响应没进我方网络，材料交给对端 |
| 仅 ACK，没有响应 payload | 请求已被 TCP 确认，响应字节没进我方网络，材料交给对端 |
| 对端 FIN/RST，没有响应 payload | 对端或链路设备拆了连接，没有响应正文。材料交给对端，并附上是对端发出的 FIN/RST |
| 有响应 payload（含迟到） | 响应已经进入我方，转内侧 |

内侧只在最后一行才看：

| 最外层 | 节点出口 | pod 网卡 | 结论 |
|---|---|---|---|
| 有响应 payload | 没有 | — | 丢在防火墙到节点之间 |
| 有响应 payload | 有 | 没有 | 丢在节点到 pod |
| 有响应 payload | 有 | 有 | 报文已进 pod，转应用层 |

本端在读超时后自己会发 FIN/RST。只有对端发出的 FIN/RST 才能算对端断开。

复现时记下故障 pod 所在节点，看同一节点上其它 goa pod 在同一分钟调用这个 IP 是否仍是毫秒级成功。同节点也失败，优先看这台节点的出口会话。

那 1 笔没有业务日志的样本单独附上，不和另外 10 笔写在一起。

对端若要再分「网关没写出」还是「写出后在链路上丢了」，只能他们自己在入口抓包。

---

## 七、时间计划

高发窗口是 **08:38–08:43** 和 **10:15–10:30**。现在启动，保持到下一个这两段结束再停。

| 阶段 | 动作 |
|---|---|
| 启动 | 5.1 定位最外层，跑 `capture_edge.sh`，确认进程和日志 |
| 窗口内 | 复现后记下 pod、节点、发起时刻。抽查同节点其它 pod |
| 窗口后 | 停抓包，只分析最外层 pcap。按第六节出结论 |
| 收尾 | 打包 `/data/pcap_yq`。结论成立后再删 |

---

## 八、附录

### 8.1 分析脚本

`/Users/zhaoxin/code/inner/analyze_yq.sh`，拷到最外层设备的 `/data/analyze_yq.sh`。默认阈值 19 秒。目录模式默认只读 `edge_*.pcap`。

```bash
sudo bash /data/analyze_yq.sh /data/pcap_yq/edge_<主机名>_*.pcap
```

输出示例：

```
握手失败: 1.2.3.4.50002 > 8.138.147.186.443  无响应  首包=2026-11-24 08:40:00.000
握手失败: 1.2.3.4.50004 > 8.138.147.186.443  本端RST  首包=2026-11-24 08:43:20.000
其中 2 条 SYN 无 SYN-ACK：无响应 1，本端RST 1，对端RST 0
共 4 条连接
客户端  服务端  首包  出向数据  回程包  回程数据  空窗  判定  本端FIN  本端RST  对端FIN  对端RST
1.2.3.4.50006  8.138.147.186.443  首包=2026-11-24 08:48:20.000  出向数据=1  回程包=0  回程数据=0  空窗=20.0s  无回程  本端FIN=1  本端RST=0  对端FIN=0  对端RST=0
命中 1 条（空窗 >= 19s）
```

`1.2.3.4` 在最外层抓包里是 NAT 后的公网地址，用 conntrack 对回 pod。带「直至抓包结束」的空窗表示抓到文件末尾仍没有回程，时长算到文件最后一包。本端若发了 FIN，时长截止到这条 FIN。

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
| `/Users/zhaoxin/code/inner/analyze_yq.sh` | pcap 分析。兼容普通网卡和 `-i any` |
| `/Users/zhaoxin/code/inner/capture_yq.sh` | 本机摸底（macOS），不作为定责证据 |

### 8.4 后续优化建议（非本次范围）

| 措施 | 目的 |
|---|---|
| 幂等接口单独配 5s 读超时 + 重试 | 把 20s 挂起压到 5s |
| `pingInterval(10s)` | 死连接被判定后不再复用 |
| `callTimeout(25s)` | 防重试叠加拖长总耗时 |
| 对端应答超时告警 | 提前发现同类问题 |
