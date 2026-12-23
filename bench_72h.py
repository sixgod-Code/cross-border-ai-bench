#!/usr/bin/env python3
import argparse
import html
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path


CONFIG_TEMPLATE = {
    "regions": ["Asia", "Europe", "Americas"],
    "nodes": [
        {
            "name": "example-node",
            "region": "Asia",
            "host": "example.com",
            "url": "https://example.com/",
            "protocols": [
                {"label": "Reality placeholder", "protocol": "Reality"},
                {"label": "AnyTLS placeholder", "protocol": "AnyTLS"},
                {"label": "Hysteria2 placeholder", "protocol": "Hysteria2"},
                {"label": "CF-WS placeholder", "protocol": "CF-WS"},
            ],
        }
    ],
}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def init_config(path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as f:
        json.dump(CONFIG_TEMPLATE, f, indent=2, ensure_ascii=False)
        f.write("\n")


def ping_host(host):
    if not host:
        return None
    flag = "-n" if platform.system().lower() == "windows" else "-c"
    try:
        result = subprocess.run(
            ["ping", flag, "1", str(host)],
            capture_output=True, text=True, timeout=8,
        )
        text = result.stdout + result.stderr
        match = re.search(r"time[=<]([\d.]+)\s*ms", text, re.I)
        return float(match.group(1)) if result.returncode == 0 and match else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def curl_ttfb(url):
    if not url:
        return None
    try:
        result = subprocess.run(
            ["curl", "-L", "-sS", "-o", os.devnull, "-w", "%{time_starttransfer}",
             "--connect-timeout", "8", "--max-time", "20", str(url)],
            capture_output=True, text=True, timeout=25,
        )
        value = float(result.stdout.strip())
        return round(value * 1000, 2) if result.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def run_benchmarks(args):
    config = read_json(args.config)
    nodes = config.get("nodes", [])
    if not isinstance(nodes, list):
        raise ValueError("config 'nodes' must be a list")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + args.hours * 3600
    while True:
        with open(args.out, "a", encoding="utf-8") as out:
            for node in nodes:
                if not isinstance(node, dict):
                    continue
                base = {
                    "timestamp_utc": utc_now(),
                    "node": node.get("name", node.get("host", "unknown")),
                    "region": node.get("region", "Unknown"),
                    "host": node.get("host"),
                    "ping_ms": ping_host(node.get("host")),
                    "http_ttfb_ms": curl_ttfb(node.get("url")),
                }
                protocols = node.get("protocols") or [{"label": "default", "protocol": "HTTP"}]
                for proto in protocols:
                    row = dict(base)
                    if isinstance(proto, dict):
                        row.update(proto)
                    row.setdefault("label", row.get("protocol", "default"))
                    row.setdefault("protocol", "unknown")
                    out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            os.fsync(out.fileno())
        if args.once or time.monotonic() >= deadline:
            break
        time.sleep(max(1, args.interval_min * 60))


def load_results(path):
    if not path or not Path(path).exists():
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                item = json.loads(line)
                if isinstance(item, dict):
                    rows.append(item)
            except json.JSONDecodeError:
                continue
    return rows


def display_value(value):
    if value is None or value == "":
        return "—"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def build_html(args):
    snapshot = read_json(args.snapshot) if args.snapshot else {}
    required = ("timestamp_utc8", "isp_context", "direct_probe", "ip_purity",
                "ai_unlock", "protocol_benchmarks")
    for key in required:
        if key not in snapshot:
            raise ValueError("snapshot missing required key: " + key)
    benchmarks = snapshot["protocol_benchmarks"]
    if not isinstance(benchmarks, list):
        raise ValueError("protocol_benchmarks must be a list")
    rows = [r for r in benchmarks if isinstance(r, dict)]
    rows.extend(load_results(args.input))
    purity = snapshot.get("ip_purity")
    unlock = snapshot.get("ai_unlock")

    def badge_text(value):
        if isinstance(value, dict):
            return display_value(value.get("status", value.get("result", value)))
        return display_value(value)

    def numeric(key):
        values = []
        for row in rows:
            try:
                n = float(row.get(key))
                if n >= 0:
                    values.append(n)
            except (TypeError, ValueError):
                pass
        return values

    downloads, uploads, ttfs = numeric("down_mbps"), numeric("up_mbps"), numeric("openai_ttfb_ms")
    total = len(rows)
    kpis = [
        ("Fastest OpenAI TTFB", f"{min(ttfs):.1f} ms" if ttfs else "—"),
        ("Peak Download Mbps", f"{max(downloads):.1f}" if downloads else "—"),
        ("Peak Upload Mbps", f"{max(uploads):.1f}" if uploads else "—"),
        ("Total Combos", str(total)),
    ]
    regions = sorted({str(r.get("region", "Unknown")) for r in rows})
    protocols = sorted({str(r.get("protocol", "Unknown")) for r in rows})

    def chart_data(field):
        datasets = []
        for protocol in protocols:
            data = []
            for region in regions:
                vals = []
                for row in rows:
                    if str(row.get("region", "Unknown")) == region and str(row.get("protocol", "Unknown")) == protocol:
                        try:
                            vals.append(float(row[field]))
                        except (TypeError, ValueError, KeyError):
                            pass
                data.append(sum(vals) / len(vals) if vals else None)
            datasets.append({"label": protocol, "data": data})
        return {"labels": regions, "datasets": datasets}

    table_rows = []
    columns = ["node", "region", "label", "protocol", "ok", "google_ttfb_ms",
               "openai_ttfb_ms", "down_mbps", "up_mbps"]
    for row in rows:
        cells = [html.escape(display_value(row.get(col))) for col in columns]
        cells.append(html.escape(badge_text(purity)))
        cells.append(html.escape(badge_text(unlock)))
        table_rows.append("<tr>" + "".join("<td>" + x + "</td>" for x in cells) + "</tr>")

    cards = "".join(
        '<article class="card"><span>' + html.escape(label) + '</span><strong>' +
        html.escape(value) + "</strong></article>" for label, value in kpis
    )
    context = html.escape(display_value(snapshot.get("isp_context")))
    direct = html.escape(display_value(snapshot.get("direct_probe")))
    title = html.escape(args.title)
    safe_json = lambda obj: json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")
    headers = columns + ["Scamalytics purity", "AI unlock"]
    head = "".join("<th>" + html.escape(c.replace("_", " ").title()) + "</th>" for c in headers)
    page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>""" + title + """</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root{color-scheme:dark;--bg:#0b1020;--panel:#141c30;--line:#25314a;--muted:#91a0bb;--text:#edf3ff;--accent:#71d7c1}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at top,#172744,var(--bg) 55%);color:var(--text);font:14px system-ui,sans-serif}
main{max-width:1440px;margin:auto;padding:36px 24px}h1{font-size:30px;margin:0 0 8px}.sub{color:var(--muted);margin-bottom:26px}
.cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.card,.panel{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px;box-shadow:0 12px 30px #0002}
.card span{display:block;color:var(--muted);font-size:12px}.card strong{display:block;font-size:25px;margin-top:9px}
.context{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:16px 0}.context .panel{color:var(--muted);overflow-wrap:anywhere}.context b{color:var(--text)}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:16px 0}.panel h2{font-size:16px;margin:0 0 16px}.chartbox{height:310px}
.tools{display:flex;justify-content:space-between;gap:12px;margin:0 0 12px}.tools input{background:#0d1527;color:var(--text);border:1px solid var(--line);padding:10px 12px;border-radius:8px;width:min(360px,100%)}
.tablewrap{overflow:auto;max-height:65vh;border:1px solid var(--line);border-radius:10px}table{border-collapse:collapse;width:100%;white-space:nowrap}th,td{text-align:left;padding:11px 13px;border-bottom:1px solid var(--line)}th{position:sticky;top:0;background:#1b2740;cursor:pointer;color:#cbd8ef}tbody tr:hover{background:#ffffff08}.badge{color:var(--accent)}
@media(max-width:800px){.cards{grid-template-columns:repeat(2,1fr)}.charts,.context{grid-template-columns:1fr}}@media(max-width:480px){main{padding:22px 12px}.cards{grid-template-columns:1fr 1fr}.card{padding:14px}}
</style></head><body><main><h1>""" + title + """</h1>
<div class="sub">Snapshot: """ + html.escape(display_value(snapshot.get("timestamp_utc8"))) + """</div>
<section class="cards">""" + cards + """</section>
<section class="context"><div class="panel"><b>ISP context</b><br>""" + context + """</div>
<div class="panel"><b>Direct probe</b><br>""" + direct + """</div></section>
<section class="charts"><div class="panel"><h2>Download Mbps by Region × Protocol</h2><div class="chartbox"><canvas id="download"></canvas></div></div>
<div class="panel"><h2>OpenAI TTFB by Region × Protocol</h2><div class="chartbox"><canvas id="ttfb"></canvas></div></div></section>
<section class="panel"><h2>Benchmark results</h2><div class="tools"><input id="filter" placeholder="Filter results…"><span id="count"></span></div>
<div class="tablewrap"><table id="results"><thead><tr>""" + head + """</tr></thead><tbody>""" + "".join(table_rows) + """</tbody></table></div></section>
</main><script>
const downloadData=""" + safe_json(chart_data("down_mbps")) + """;
const ttfbData=""" + safe_json(chart_data("openai_ttfb_ms")) + """;
const colors=['#71d7c1','#8ba7ff','#f6bd60','#f28482','#c3a6ff','#65c7f7'];
function draw(id,data){data.datasets.forEach((d,i)=>{d.backgroundColor=colors[i%colors.length]});
new Chart(document.getElementById(id),{type:'bar',data,options:{responsive:true,maintainAspectRatio:false,
plugins:{legend:{labels:{color:'#dce6f7'}}},scales:{x:{ticks:{color:'#aab8d0'},grid:{color:'#25314a'}},
y:{beginAtZero:true,ticks:{color:'#aab8d0'},grid:{color:'#25314a'}}}}})}
draw('download',downloadData);draw('ttfb',ttfbData);
const body=document.querySelector('#results tbody'), filter=document.getElementById('filter');
function count(){document.getElementById('count').textContent=[...body.rows].filter(r=>r.style.display!=='none').length+' rows'}
filter.addEventListener('input',()=>{const q=filter.value.toLowerCase();for(const r of body.rows)r.style.display=r.textContent.toLowerCase().includes(q)?'':'none';count()});
document.querySelectorAll('#results th').forEach((th,i)=>th.addEventListener('click',()=>{const rows=[...body.rows],asc=th.dataset.asc!=='1';th.dataset.asc=asc?'1':'0';rows.sort((a,b)=>{let x=a.cells[i].textContent,y=b.cells[i].textContent,nx=Number(x),ny=Number(y);return Number.isFinite(nx)&&Number.isFinite(ny)?(nx-ny)*(asc?1:-1):x.localeCompare(y)*(asc?1:-1)});rows.forEach(r=>body.appendChild(r));count()}));count();
</script></body></html>"""
    target = Path(args.html)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Node network benchmark and dashboard generator")
    parser.add_argument("--init-config")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--config", default="nodes.json")
    parser.add_argument("--out", default="results.jsonl")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--interval-min", type=float, default=60)
    parser.add_argument("--hours", type=float, default=72)
    parser.add_argument("--build-html", action="store_true")
    parser.add_argument("--html", default="docs/index.html")
    parser.add_argument("--input", default="results.jsonl")
    parser.add_argument("--snapshot", default="data.json")
    parser.add_argument("--title", default="Network Benchmark Dashboard")
    args = parser.parse_args()
    try:
        if args.init_config:
            init_config(args.init_config)
        elif args.run:
            run_benchmarks(args)
        elif args.build_html:
            build_html(args)
        else:
            parser.error("choose --init-config, --run, or --build-html")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())