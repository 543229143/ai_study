# youqianshenghuo 20 秒超时 —— 运维抓包

> 日期：2026-11-25
> 只跑下面这一个脚本。不用进 pod，不用改业务。

goa 调用 `8.138.147.186:443` 会偶发正好 20 秒读超时。请在**改源地址的那一跳**抓包，确认响应报文有没有进我们的网络。

抓包是旁路，不改路由、不改超时，调用不受影响。每个包只留 128 字节。这个地址全站大约 1 QPS，抓一整天大约几十到一两百 MB。缓冲区满了只丢抓包副本，业务包照常转发。

---

## 1. 先确认抓在哪

在一台正在跑 goa 的节点上：

```bash
date
ip route get 8.138.147.186
sudo conntrack -L -p tcp -d 8.138.147.186 2>/dev/null | head
```

- 会话里能看到 pod 源地址（`172.20.*` 这类）：SNAT 在本机。用 `kubectl get pod -A -o wide | grep goa` 找出节点，**每台都跑**第 2 节的脚本。
- 下一跳是防火墙或专线，本机会话里没有 pod 源地址：只在那一台设备上抓。设备不能跑 tcpdump 时，导出到 `8.138.147.186:443` 的会话，看回复方向的 packets。不用在节点上跑脚本。

`date` 应为北京时间。

---

## 2. 安装并启动

在上一节确定的 Linux 设备上整段执行：

```bash
sudo mkdir -p /data/pcap_yq
sudo tee /data/capture_edge.sh >/dev/null <<'EOF'
#!/bin/bash
# 在改源地址的那一跳上执行。一个设备一份 tcpdump + 一份 conntrack。
# 用法: capture_edge.sh {start|status|stop}
set -u
HOST="${HOST:-8.138.147.186}"
PORT="${PORT:-443}"
IFACE="${IFACE:-}"
D=/data/pcap_yq
ACTION="${1:-start}"
mkdir -p "$D"

if [ "$(id -u)" -ne 0 ]; then
  echo "需要 root" >&2
  exit 1
fi

TCPDUMP=$(command -v tcpdump || true)
[ -z "$TCPDUMP" ] && TCPDUMP=/usr/sbin/tcpdump
CT=$(command -v conntrack || true)
[ -z "$CT" ] && CT=/usr/sbin/conntrack

stop_one() {
  local pf="$1"
  if [ -f "$pf" ]; then
    kill "$(cat "$pf")" 2>/dev/null || true
    rm -f "$pf"
  fi
}

case "$ACTION" in
start)
  if [ ! -x "$TCPDUMP" ]; then
    echo "没有 tcpdump" >&2
    exit 1
  fi
  if [ -z "$IFACE" ]; then
    IFACE=$(ip route get "$HOST" | awk '{for (i=1;i<=NF;i++) if ($i=="dev") {print $(i+1); exit}}')
  fi
  if [ -z "$IFACE" ]; then
    echo "找不到出口网卡，请 IFACE=网卡名 $0 start" >&2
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
  ;;
status)
  if [ -f "$D/edge.pid" ] && kill -0 "$(cat "$D/edge.pid")" 2>/dev/null; then
    ps -fp "$(cat "$D/edge.pid")"
  else
    echo "tcpdump 未运行"
  fi
  if [ -f "$D/ct.pid" ] && kill -0 "$(cat "$D/ct.pid")" 2>/dev/null; then
    ps -fp "$(cat "$D/ct.pid")"
  else
    echo "conntrack 未运行"
  fi
  ls -lh "$D"
  echo "---- conntrack 尾部 ----"
  tail -n 5 "$D/conntrack_$(hostname).log" 2>/dev/null || true
  ;;
stop)
  stop_one "$D/edge.pid"
  stop_one "$D/ct.pid"
  out="/data/yq_$(hostname)_$(date +%m%d_%H%M).tgz"
  tar czf "$out" -C /data pcap_yq
  echo "已打包 $out"
  echo "先不要删 /data/pcap_yq"
  ;;
*)
  echo "用法: $0 {start|status|stop}" >&2
  exit 1
  ;;
esac
EOF
sudo chmod +x /data/capture_edge.sh
df -h /data
sudo /data/capture_edge.sh start
sudo /data/capture_edge.sh status
```

`status` 里 tcpdump 那一行还在，就说明抓上了。conntrack 没起来时看日志，tcpdump 不用停。

conntrack 正常时，一条连接有两段地址。前一段是 pod，后一段是 NAT 之后：

```
src=172.20.7.62 dst=8.138.147.186 sport=54321 dport=443
src=8.138.147.186 dst=公网IP sport=443 dport=40001
```

长时间没有这种行，说明 SNAT 不在这台机器上，改到第 1 节的下一跳。

---

## 3. 停止并回传

两段高发窗口都结束后：

```bash
sudo /data/capture_edge.sh stop
```

把生成的 `/data/yq_<主机名>_*.tgz` 发回来。里面应有：

| 文件 | 内容 |
|---|---|
| `edge_*.pcap` | 出口抓包 |
| `conntrack_*.log` | NAT 前后地址对照 |
| `route_*.txt` | 出口网卡和路由 |
| `edge_*.log` | 启动报错（正常时几乎为空） |

包发回之前不要删 `/data/pcap_yq`。
