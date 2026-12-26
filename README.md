# Cross-Border AI & Multi-Protocol Proxy Benchmark Suite

**一套用来长时对比不同国家 VPS、不同代理协议（`VLESS-Reality` / `AnyTLS` / `Hysteria2` / `CF-WS`）在晚高峰真实吞吐、延迟、丢包率与 AI 接口（Google / OpenAI / Claude / Gemini）连通性的零依赖 Python 压测工具 + 交互式 HTML 图表看板。**

---

## 一、先看现成实测看板（无需自己跑也能直接参考）

仓库已经内置了一份基于 **北京联通 AS4837 晚高峰（19:30–19:45 UTC+8，500M 下行 / 70M 上行）** 的完整实测数据与交互式图表看板：

- **在线看板（GitHub Pages）：** <https://sixgod-code.github.io/cross-border-ai-bench/>
- **本地离线查看：** 克隆本仓库后，直接用浏览器双击打开 `docs/index.html` 即可交互筛选、点击表头排序与查看柱状图。

### 北京联通 AS4837 晚高峰核心结论速览

> 以下数据来自本仓库实测快照 [`data/beijing_unicom_20261223.json`](data/beijing_unicom_20261223.json)（`sing-box 1.14` + BBR，覆盖东京 / 伦敦 / 新加坡 / 西雅图 / 洛杉矶 / GCP 俄勒冈 6 个区域）。它们反映本次北京联通晚高峰环境的实测记录，不保证在其他运营商、路由或时段完全一致。

| 对比维度 | 实测结论（北京联通 AS4837 晚高峰） |
|---|---|
| **下载吞吐王者（Hysteria2）** | 5 个 Vultr 地区全部跑出 **96–116 Mbps 下行 / 21–37 Mbps 上行**；在晚高峰丢包链路上比 Reality 快 **4–9 倍**；**伦敦峰值 116.2 Mbps 且 0% 丢包** |
| **AI 接口首字延迟王者（AnyTLS）** | 在**所有测试节点**上全面击败 Reality，Google / OpenAI TTFB 降低 **35%–55%**；**东京 AnyTLS** 跑出全场最快 **Google 422 ms / OpenAI 547 ms** |
| **直连路由黑马（欧洲 vs 美西）** | 直连探针显示 **伦敦 181 ms / 0% 丢包**、**阿姆斯特丹 160 ms / 0% 丢包**，比美西（西雅图 231 ms / 洛杉矶 236 ms / GCP 俄勒冈 266 ms）快 **50–85 ms**；首尔路由绕路严重（299 ms / 25% 丢包） |
| **晚高峰踩坑预警（CF-WS）** | 未做优选的 `CF-WS` 在 **6 个地区中有 5 个下行崩到 0 Mbps**（仅洛杉矶跑出 36.95 Mbps，但延迟超 2000 ms） |

---

## 二、小白如何用它测自己的节点（4 步搞定）

### Step 1：克隆仓库（无需 `pip install`）

本工具仅依赖 **Python 3.10+** 标准库，以及操作系统自带的 `ping` 和 `curl` 命令，**不需要安装任何第三方 Python 包**。

```bash
git clone https://github.com/sixgod-Code/cross-border-ai-bench.git
cd cross-border-ai-bench

# 检查 Python 和 curl 是否就绪
python3 --version
curl --version
```

> Windows 用户在 PowerShell 里把下面命令中的 `python3` 替换为 `python` 即可（Windows 10/11 已自带 `curl.exe`）。

---

### Step 2：准备 `nodes.json` 配置文件（逐字段详解）

复制示例文件，或者用脚本自带命令生成模板：

```bash
# 方式 A：直接复制仓库里的示例配置
cp nodes.example.json nodes.json

# 方式 B：用脚本命令生成初始模板
python3 bench_72h.py --init-config nodes.json
```

打开 `nodes.json`，你会看到如下结构：

```json
{
  "regions": ["Asia", "Europe", "Americas"],
  "nodes": [
    {
      "name": "jp-tokyo",
      "region": "Asia",
      "host": "your-jp-node.example.com",
      "url": "https://api.openai.com/v1/models",
      "protocols": [
        { "label": "JP Tokyo", "protocol": "Reality" },
        { "label": "JP Tokyo", "protocol": "AnyTLS" },
        { "label": "JP Tokyo", "protocol": "Hysteria2" },
        { "label": "JP Tokyo", "protocol": "CF-WS" }
      ]
    }
  ]
}
```

#### 逐字段讲解

| 字段 | 作用与填写说明 |
|---|---|
| `regions` | 地区分组列表（如 `"Asia"`、`"Europe"`、`"Americas"`），方便归类你的节点 |
| `nodes[].name` | 节点代号（如 `"jp-tokyo"`、`"uk-london"`），会显示在表格的 `Node` 列 |
| `nodes[].region` | 节点所属地区，用于看板柱状图按 `Region × Protocol` 分组汇总 |
| `nodes[].host` | 用于 ICMP `ping` 测直连 RTT 延迟的服务器域名或 IP（如果服务器禁 Ping 可留空 `""`） |
| `nodes[].url` | 用于 `curl` 测 HTTP 首字节响应时间（`http_ttfb_ms`）的目标地址，例如 `https://www.google.com/generate_204` 或 `https://api.openai.com/v1/models` |
| `nodes[].protocols` | 该节点关联的协议标签数组，每项包含 `label`（展示名）和 `protocol`（协议名，如 `Reality` / `AnyTLS` / `Hysteria2` / `CF-WS`）；你也可以在这里附加自定义字段，都会原样写入输出日志 |

#### 如何通过本地 Clash / sing-box 代理端口进行测试？

`bench_72h.py` 内部通过调用 `curl` 发起 HTTP 探测。**`curl` 会自动识别系统代理环境变量**，你只需把你本地 Clash / sing-box 暴露的 SOCKS5 或 HTTP 端口设成环境变量再运行脚本即可：

- **macOS / Linux（假设本地 Clash 混合端口为 `7890`，或 sing-box SOCKS5 为 `10808`）：**
  ```bash
  # 使用 SOCKS5 代理（推荐 socks5h，让远程节点解析 DNS）
  export ALL_PROXY="socks5h://127.0.0.1:10808"

  # 或者使用 HTTP 代理（如 Clash 默认 7890）
  export HTTPS_PROXY="http://127.0.0.1:7890"
  export HTTP_PROXY="http://127.0.0.1:7890"
  ```
- **Windows PowerShell：**
  ```powershell
  # SOCKS5 示例
  $env:ALL_PROXY = "socks5h://127.0.0.1:10808"

  # 或 Clash HTTP 端口示例
  $env:HTTPS_PROXY = "http://127.0.0.1:7890"
  ```

> **进阶提示：** 如果你像作者一样分别对多台 VPS + 多种协议做了完整测速（含 `down_mbps`、`up_mbps`、`google_ttfb_ms`、`openai_ttfb_ms`、`ip_purity`、`ai_unlock`），可以直接复制 [`data/beijing_unicom_20261223.json`](data/beijing_unicom_20261223.json) 为 `my_snapshot.json`，按相同结构填入你的实测数据，再用下面的 `--build-html` 生成完整的图表看板。

---

### Step 3：先单轮试跑验证，再启动长时压测

#### 3.1 单轮试跑（强烈建议先跑一次，确认配置无报错）

```bash
python3 bench_72h.py --run --config nodes.json --out results.jsonl --once
```

跑完后查看 `results.jsonl`，确认 `ping_ms`、`http_ttfb_ms` 等字段已有数值（不是全 `null`）：

```bash
cat results.jsonl
```

#### 3.2 启动多轮 / 72 小时定时压测

验证没问题后，就可以开启长时定时测速（例如每隔 60 分钟测一轮，持续 72 小时）：

```bash
python3 bench_72h.py --run \
  --config nodes.json \
  --out results.jsonl \
  --interval-min 60 \
  --hours 72
```

如果只想测试 6 小时、每 15 分钟测一轮：

```bash
python3 bench_72h.py --run --config nodes.json --out results.jsonl --interval-min 15 --hours 6
```

#### `bench_72h.py` 全部命令行参数速查

| 参数 | 默认值 | 说明 |
|---|---|---|
| `--init-config <路径>` | — | 生成示例配置文件（例如 `--init-config nodes.json`） |
| `--run` | `False` | 启动节点探测并将结果以 JSONL 追加写入 `--out` |
| `--config <路径>` | `nodes.json` | `--run` 读取的节点配置文件路径 |
| `--out <路径>` | `results.jsonl` | `--run` 输出的 JSONL 数据文件路径 |
| `--once` | `False` | 搭配 `--run` 使用，只执行 1 轮立即退出 |
| `--interval-min <分钟>` | `60` | 多轮探测的间隔时间（分钟，支持小数） |
| `--hours <小时>` | `72` | 压测总时长（小时，支持小数） |
| `--build-html` | `False` | 生成交互式 Chart.js HTML 看板 |
| `--snapshot <路径>` | `data.json` | 快照 JSON 路径（需包含 `timestamp_utc8`、`isp_context`、`direct_probe`、`ip_purity`、`ai_unlock`、`protocol_benchmarks` 六个键；可直接用 `data/beijing_unicom_20261223.json`） |
| `--input <路径>` | `results.jsonl` | 追加合并进看板的 JSONL 实测日志（文件不存在时自动跳过） |
| `--html <路径>` | `docs/index.html` | 生成的 HTML 看板保存路径 |
| `--title <标题>` | `Network Benchmark Dashboard` | 网页标题与顶部大标题 |

---

### Step 4：生成并本地预览交互式 HTML 图表看板

运行 `--build-html`，把快照数据和你的 `results.jsonl` 渲染成单文件交互看板：

```bash
python3 bench_72h.py --build-html \
  --snapshot data/beijing_unicom_20261223.json \
  --input results.jsonl \
  --html docs/index.html \
  --title "我的跨境 AI 代理测速看板"
```

预览方式任选其一：

1. **最简单：** 直接在文件管理器中双击打开 `docs/index.html`。
2. **本地 HTTP 服务预览（推荐）：**
   ```bash
   python3 -m http.server 8000 -d docs
   ```
   然后浏览器访问 `http://127.0.0.1:8000` 即可看到完整看板（顶部 4 张 KPI 卡片、下载吞吐与 OpenAI TTFB 分组柱状图、可实时搜索与点击排序的详细数据表）。

---

## 三、把你的测速看板免费发布到 GitHub Pages（3 步点鼠标）

想把自己的测速结果做成一个带网址的在线看板？用 GitHub Pages 完全免费：

1. **确保看板文件位于 `docs/index.html` 并推送到你的 GitHub 仓库：**
   > ⚠️ **推送前隐私自查：** 请确认 `nodes.json`、`results.jsonl` 和快照 JSON 中**没有真实服务器 IP、订阅链接或代理密码**（参考 `data/beijing_unicom_20261223.json` 使用 `REDACTED-...` 脱敏）。
   ```bash
   git add docs/index.html
   git commit -m "docs: update benchmark dashboard"
   git push
   ```
2. **在 GitHub 网页开启 Pages：**
   - 打开你的仓库主页，点击顶部菜单 **Settings**（设置）
   - 在左侧栏找到并点击 **Pages**
   - 在 **Build and deployment → Source** 下选择 **Deploy from a branch**
   - 在 **Branch** 选择你的主分支（通常是 **`main`**），右侧目录选 **`/docs`**，点击 **Save**
3. **等待 1–2 分钟刷新页面：**
   - 页面顶部会出现你的专属在线看板地址：`https://<你的GitHub用户名>.github.io/<仓库名>/`，点开就能直接看图！

---

## 四、常见小白问题 FAQ

### Q1：运行 `--run` 后结果全是 `null` 或超时失败，怎么排查？

按顺序检查以下 4 点：
1. **先测本地代理端口通不通：** 如果你要走 Clash / sing-box 测试，先在终端手动验证一次：
   ```bash
   curl -v --proxy socks5h://127.0.0.1:10808 https://www.google.com/generate_204
   ```
   如果这条命令本身就报错，说明代理客户端没开、端口填错或节点本身已失效。
2. **检查环境变量是否生效：** 确认你在**同一个终端窗口**里 `export` 了 `ALL_PROXY` / `HTTPS_PROXY`（新开窗口不会继承旧窗口的临时环境变量）。
3. **`ping_ms` 为 `null` 但 `http_ttfb_ms` 正常：** 很多云主机安全组默认禁止 ICMP（禁 Ping），或者走了代理后本机无法直连目标 IP，这不影响 HTTP/AI 接口探测。
4. **Windows 系统提示找不到 `curl`：** 确认系统已内置 `curl.exe`；`bench_72h.py` 内部通过 `subprocess` 直接调系统 `curl`，Windows 10/11 默认自带。

### Q2：跑 72 小时测速会不会把我的 VPS 流量耗光？

- 如果只跑 `bench_72h.py --run` 默认的 `ping` + `curl` TTFB 探测（只请求小页面/API 头），每小时一轮几乎**不耗流量**（72 小时总计几 MB 到几十 MB）。
- 但如果你自己扩展了**大文件下载/上传测速**（例如单协议每次测 25 MB，4 协议 × 5 节点 × 每小时 1 轮 × 72 小时 ≈ **36 GB**），务必提前确认你的 VPS 月流量配额，按需调大 `--interval-min`（如 `120` 或 `240`）或缩短 `--hours`（如 `12` 或 `24`），避免超流量停机或产生高额账单。

### Q3：为什么晚高峰 `Reality` 掉速那么狠，而 `Hysteria2` 还能跑接近 100 Mbps？

用最通俗的话解释：
- **Reality / AnyTLS 底层走的是 TCP：** 跨境晚高峰国际出口拥塞时（哪怕只丢 5%–12% 的包），标准 TCP 拥塞控制会认为网络严重堵车，主动大幅降低发送窗口，导致单线程吞吐骤降（即便开了 BBR 也会受丢包影响）。
- **Hysteria2 底层走的是 QUIC (UDP) + 激进拥塞控制（Brutal）：** 它不会因为少量丢包就立刻“踩急刹车”，能够按设定带宽持续发包并快速重传，所以在晚高峰高丢包线路上大文件下载优势极大（实测快 4–9 倍）。
- **那为什么 AI 对话反而推荐 AnyTLS？** 因为调用 ChatGPT / Claude / OpenAI API 属于**小包、高频率短连接请求**，瓶颈不在 100 Mbps 下载带宽而在握手与首字节延迟（TTFB）；AnyTLS 对连接复用和握手开销做了针对性优化，因此实测 OpenAI TTFB 比 Reality 明显更快，且不易受到部分地区运营商对 UDP 的 QOS 限速影响。

### Q4：运行 `--build-html` 时报错 `snapshot missing required key` 怎么办？

`--build-html` 默认读取当前目录下的 `data.json`，而仓库自带的示例快照路径是 `data/beijing_unicom_20261223.json`。请显式传入 `--snapshot` 参数：

```bash
python3 bench_72h.py --build-html --snapshot data/beijing_unicom_20261223.json --input results.jsonl --html docs/index.html
```

---

## 开源协议

MIT License — 详见 [`LICENSE`](LICENSE)。
