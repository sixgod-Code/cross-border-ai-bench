 # Cross-Border AI & Multi-Protocol Proxy Benchmark Suite

**A 72-hour benchmark suite and interactive dashboard for comparing cross-border proxy performance and AI-service connectivity.**  
**一套用于比较跨境代理性能与 AI 服务连通性的 72 小时基准测试工具及交互式仪表盘。**

> **Headline results · Beijing Unicom / 中国联通北京出口**  
> Measurements below reflect the supplied **China Unicom AS4837 evening-peak** results. They are observations from this test setup—not guarantees for other networks, routes, or times.  
> 以下结果为所提供的**中国联通 AS4837 晚高峰**实测数据。它们反映本次测试环境，不代表其他网络、路由或时段的表现。

## Highlights / 核心发现

- **Protocols / 协议：** `VLESS-Reality`, `AnyTLS`, `Hysteria2 (gecko)`, and `CF-WS`; tested with `sing-box 1.14` and BBR.
- **Benchmark regions / 测试区域：** Tokyo (JP), London (UK), Singapore (SG), Seattle (US), Los Angeles (US), and GCP Oregon (US). London is outside the EU; this is a geographic distinction, not a legal determination of whether EU rules apply.
- **Peak-hour throughput / 晚高峰吞吐：** `Hysteria2 (gecko)` delivered **96–116 Mbps down** and **21–37 Mbps up** across all five Vultr regions. On lossy links, it was **4–9× faster than Reality**. London peaked at **116.2 Mbps with 0% packet loss**.
- **AI-service TTFB / AI 服务首字节时间：** `AnyTLS` beat `Reality` on **every tested server**, reducing Google and OpenAI TTFB by **35%–55%**. Tokyo AnyTLS measured **422 ms to Google** and **547 ms to the OpenAI API**—the fastest overall in this test.
- **Europe routing / 欧洲路由：** Direct China Unicom AS4837 route probes measured **London at 181 ms / 0% loss** and **Amsterdam at 160 ms / 0% loss**, **50–85 ms faster** than the measured US West routes (**231–266 ms**). Seoul routed poorly at **299 ms / 25% loss**. Amsterdam and Seoul are supplemental route-probe results, not additional benchmark regions listed above.
- **Evening-peak failure / 晚高峰失效：** Unoptimized `CF-WS` collapsed to **0 Mbps in 5 of 6 regions**.

## What this project does / 项目简介

Run repeatable, long-duration tests across regions and protocols, then build an interactive HTML dashboard to inspect the results. The suite is intended to help compare throughput, latency, packet loss, and AI-service responsiveness under real-world cross-border network conditions.

本项目可跨区域、跨协议运行可重复的长时测试，并生成交互式 HTML 仪表盘，用于查看吞吐量、延迟、丢包率及 AI 服务响应表现，帮助评估真实跨境网络环境下的连接质量。

## Quickstart / 快速开始

Use Python in a checkout of this repository. Install the project’s dependencies using the repository’s dependency manifest or setup instructions, if provided.

在本仓库目录中使用 Python 运行。若仓库提供依赖清单或安装说明，请先按其说明安装依赖。

```bash
# 1. Initialize the benchmark configuration
python bench_72h.py --init-config

# 2. Edit the generated configuration for your test environment,
#    then start the 72-hour run
python bench_72h.py --run

# 3. Build the interactive HTML dashboard from the available results
python bench_72h.py --build-html
```

The exact configuration fields and generated artifact location are defined by the script and repository files. Review them before running, and avoid committing credentials or other secrets.

具体配置字段和生成文件位置以脚本及仓库文件为准。运行前请检查配置内容，并避免将凭据或其他敏感信息提交到仓库。

## Deploy the dashboard with GitHub Pages / 使用 GitHub Pages 部署仪表盘

1. Run `python bench_72h.py --build-html`.
2. Check the generated HTML output and make sure the page entry point is named `index.html`. If needed, place or rename the generated dashboard as `docs/index.html`.
3. Commit and push the dashboard files to your GitHub repository.
4. In **Settings → Pages**, choose **Deploy from a branch**, select your publishing branch, and set the folder to **`/docs`**.
5. Open the Pages URL shown in repository settings and confirm the dashboard loads.

1. 运行 `python bench_72h.py --build-html`。
2. 检查生成的 HTML 文件，并确保入口文件名为 `index.html`。如有需要，可将仪表盘文件放入 `docs/index.html`。
3. 将仪表盘文件提交并推送到 GitHub 仓库。
4. 进入 **Settings → Pages**，选择 **Deploy from a branch**，再选择发布分支和 **`/docs`** 目录。
5. 打开仓库设置中显示的 Pages 地址，确认仪表盘可以正常加载。

## Interpreting the results / 如何理解测试结果

These results are specific to the tested routes, servers, software versions, and Beijing Unicom evening-peak conditions. Performance can vary with congestion, packet loss, configuration, and time of day. Treat the figures as a measured snapshot, not a universal ranking.

这些结果仅适用于本次测试的路由、服务器、软件版本及中国联通北京晚高峰环境。网络拥塞、丢包、配置和时段都可能影响表现。请将这些数据视为特定环境下的实测记录，而非普遍适用的排名。

## Cloud/VPS comparison guides & affiliate disclosure / 云服务与 VPS 对比指南及联盟披露

> **Affiliate disclosure / 联盟披露：** `[Add any applicable affiliate links and clearly disclose whether this project may earn a commission from qualifying purchases. If no affiliate relationship applies, state that clearly.]`
>
> **联盟披露：** `[在此添加适用的联盟链接，并明确说明项目是否可能从符合条件的购买中获得佣金。如果不存在联盟关系，请明确说明。]`

Keep comparison-guide recommendations separate from benchmark measurements, and disclose any sponsorships, free services, or other material relationships that could affect how a provider is presented.

对比指南中的推荐应与基准测试数据明确区分；如存在赞助、免费服务或其他可能影响供应商呈现方式的利益关系，请予以披露。

## Contributing / 参与贡献

Contributions that improve reproducibility, documentation, protocol coverage, and dashboard usability are welcome. Please avoid submitting secrets or publishing private network details.

欢迎提交有助于提升可复现性、文档质量、协议覆盖范围和仪表盘易用性的贡献。请勿提交敏感信息或公开私有网络细节。