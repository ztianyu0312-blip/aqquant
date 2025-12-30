"""
盘后日报 HTML 生成器（Jinja2 模板）

功能:
- 汇总 市场热度Top300（行业分布/净流入/异动）
- 汇总 申万一级行业Top10（驱动因素/龙头股/轮动）
- 可选: 个人持仓分析（若提供CSV/JSON positions）

用法（CLI）：
    aqquant-report --out reports/daily.html --positions my_holdings.csv

用法（SDK）：
    from aqquant.report.daily import generate_daily_report
    html_path = generate_daily_report(output_path="reports/daily.html", positions_df=df)
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Dict, Any
import os
import pandas as pd

from jinja2 import Environment, BaseLoader

from aqquant.market.heat300 import analyze_market_top300
from aqquant.industry.shenwan import analyze_shenwan_top10
from aqquant.portfolio import analyze_holdings


BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AQQuant 盘后日报 - {{ date }}</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'PingFang SC', 'Noto Sans', 'Microsoft Yahei', sans-serif; margin: 0; padding: 24px; background: #f7f9fc; color: #1f2937; }
    h1, h2, h3 { margin: 12px 0; }
    .section { background: #fff; border-radius: 10px; padding: 16px 20px; margin: 18px 0; box-shadow: 0 1px 3px rgba(0,0,0,0.06); }
    .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
    .card { background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 8px; padding: 12px; }
    table { border-collapse: collapse; width: 100%; }
    th, td { border-bottom: 1px solid #e5e7eb; padding: 8px 6px; text-align: left; font-size: 13px; }
    th { background: #f3f4f6; }
    .small { color: #6b7280; font-size: 12px; }
    .pill { display: inline-block; padding: 2px 8px; border-radius: 9999px; background: #eef2ff; color: #3730a3; font-size: 12px; margin-right: 6px; }
  </style>
</head>
<body>
  <h1>AQQuant 盘后日报 <span class="small">{{ date }}</span></h1>

  <div class="section">
    <h2>市场热度 Top300</h2>
    <div class="small">依据换手率/成交额/涨跌幅/主力净流入综合评分</div>
    <div class="grid">
      <div class="card">
        <h3>行业分布（前20）</h3>
        <table>
          <tr><th>行业</th><th>数量</th><th>净流入(亿元)</th><th>平均涨跌幅</th></tr>
          {% for r in ind_sum %}
            <tr>
              <td>{{ r['行业'] }}</td>
              <td>{{ r['数量'] }}</td>
              <td>{{ '%.2f'|format(r.get('净流入', 0)/1e8) }}</td>
              <td>{{ '%.2f%%'|format(r.get('平均涨跌幅', 0)) }}</td>
            </tr>
          {% endfor %}
        </table>
      </div>
      <div class="card">
        <h3>异动识别（示例 20）</h3>
        <table>
          <tr><th>代码</th><th>名称</th><th>行业</th><th>涨跌幅</th><th>异动</th></tr>
          {% for r in anomalies %}
            <tr>
              <td>{{ r['代码'] }}</td>
              <td>{{ r['名称'] }}</td>
              <td>{{ r.get('行业','') }}</td>
              <td>{{ '%.2f%%'|format(r.get('涨跌幅', 0)) }}</td>
              <td>{{ r.get('异动','') }}</td>
            </tr>
          {% endfor %}
        </table>
      </div>
      <div class="card">
        <h3>热度Top20</h3>
        <table>
          <tr><th>代码</th><th>名称</th><th>行业</th><th>涨跌幅</th><th>热度评分</th></tr>
          {% for r in top_heat %}
            <tr>
              <td>{{ r['代码'] }}</td>
              <td>{{ r['名称'] }}</td>
              <td>{{ r.get('行业','') }}</td>
              <td>{{ '%.2f%%'|format(r.get('涨跌幅', 0)) }}</td>
              <td>{{ '%.2f'|format(r.get('热度评分', 0)) }}</td>
            </tr>
          {% endfor %}
        </table>
      </div>
    </div>
  </div>

  <div class="section">
    <h2>申万一级行业 Top10</h2>
    <div class="small">按 {{ '净流入' if sw_method=='inflow' else '热度评分' }} 排序</div>
    <div class="grid">
      <div class="card">
        <h3>行业概览</h3>
        <table>
          <tr><th>行业</th><th>成分数</th><th>净流入(亿元)</th><th>平均涨跌幅</th><th>上涨占比</th><th>驱动因素</th></tr>
          {% for r in sw_inds %}
            <tr>
              <td>{{ r['行业'] }}</td>
              <td>{{ r.get('成分数','') }}</td>
              <td>{{ '%.2f'|format(r.get('净流入', 0)/1e8) }}</td>
              <td>{{ '%.2f%%'|format(r.get('平均涨跌幅', 0)) }}</td>
              <td>{{ '%.0f%%'|format((r.get('上涨占比', 0)*100)) }}</td>
              <td>{{ r.get('驱动因素','') }}</td>
            </tr>
          {% endfor %}
        </table>
      </div>
      <div class="card">
        <h3>行业龙头</h3>
        <table>
          <tr><th>行业</th><th>龙头-流入</th><th>龙头-涨幅</th></tr>
          {% for r in sw_leaders %}
            <tr>
              <td>{{ r['行业'] }}</td>
              <td>{{ r.get('龙头-流入','') }}</td>
              <td>{{ r.get('龙头-涨幅','') }}</td>
            </tr>
          {% endfor %}
        </table>
      </div>
      <div class="card">
        <h3>行业明细（示例）</h3>
        <div class="small">展示首个行业 Top20</div>
        <table>
          <tr><th>代码</th><th>名称</th><th>涨跌幅</th><th>主力净流入(亿元)</th></tr>
          {% for r in sw_detail_sample %}
            <tr>
              <td>{{ r['代码'] }}</td>
              <td>{{ r['名称'] }}</td>
              <td>{{ '%.2f%%'|format(r.get('涨跌幅', 0)) }}</td>
              <td>{{ '%.2f'|format(r.get('主力净流入', 0)/1e8) }}</td>
            </tr>
          {% endfor %}
        </table>
      </div>
    </div>
  </div>

  {% if holdings %}
  <div class="section">
    <h2>个人持仓（可选）</h2>
    <div class="grid">
      <div class="card">
        <h3>概览</h3>
        <div class="grid" style="grid-template-columns: repeat(4, 1fr);">
          <div><div class="small">总市值</div><div><strong>{{ '%.0f'|format(holdings.summary['总市值']) }}</strong></div></div>
          <div><div class="small">总浮动盈亏</div><div><strong>{{ '%.0f'|format(holdings.summary['总浮动盈亏']) }}</strong></div></div>
          <div><div class="small">总盈亏率</div><div><strong>{{ '%.2f%%'|format(holdings.summary['总盈亏率']*100) }}</strong></div></div>
          <div><div class="small">持仓数量(只)</div><div><strong>{{ holdings.summary['持仓数量(只)'] }}</strong></div></div>
        </div>
      </div>
      <div class="card">
        <h3>前15权重</h3>
        <table>
          <tr><th>代码</th><th>名称</th><th>权重</th><th>盈亏率</th><th>建议</th></tr>
          {% for r in holdings.top15 %}
            <tr>
              <td>{{ r['代码'] }}</td>
              <td>{{ r.get('名称','') }}</td>
              <td>{{ '%.2f%%'|format((r.get('权重',0)*100)) }}</td>
              <td>{{ '%.2f%%'|format((r.get('盈亏率',0)*100)) }}</td>
              <td>{{ r.get('建议','') }}</td>
            </tr>
          {% endfor %}
        </table>
      </div>
      <div class="card">
        <h3>调仓提示（示例）</h3>
        <div class="small">基于盈亏率/RSI/均线与主力流入的启发式建议</div>
        <ul>
          <li>高位且RSI偏热（>70）：考虑分批减仓</li>
          <li>下跌但趋势转上且有净流入：考虑逆向加仓</li>
          <li>趋势下行且RSI<40：观望或止损</li>
        </ul>
      </div>
    </div>
  </div>
  {% endif %}

  <div class="small">数据来源：AKShare。仅供参考，不构成投资建议。</div>
</body>
</html>
"""


def _to_records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    return [
        {k: (v.item() if hasattr(v, "item") else v) for k, v in row.items()}
        for row in df.to_dict(orient="records")
    ]


def generate_daily_report(output_path: Optional[str] = None, positions_df: Optional[pd.DataFrame] = None, shenwan_method: str = "inflow") -> str:
    """
    生成盘后日报HTML
    Args:
        output_path: 输出路径，默认 reports/daily_YYYYMMDD.html
        positions_df: 可选，个人持仓（列：代码, 数量, 成本价）
        shenwan_method: 行业排序依据 inflow|heat
    Returns:
        保存后的文件路径
    """
    date_str = datetime.now().strftime("%Y-%m-%d")

    # 市场热度
    mk = analyze_market_top300()
    top300 = mk["top300"].copy()
    ind_sum = mk["industry_summary"].sort_values(["数量", "净流入"], ascending=False).head(20)
    anomalies = top300[top300["异动"].astype(str).str.len() > 0].head(20)
    top_heat = top300.sort_values("热度评分", ascending=False).head(20)

    # 申万行业
    sw = analyze_shenwan_top10(method=shenwan_method)
    sw_inds = sw["industries"]
    sw_leaders = sw["leaders"]
    sw_detail_sample = []
    if sw.get("details"):
        first = sw["details"][0]
        sw_detail_sample = _to_records(first.get("明细").head(20)) if isinstance(first.get("明细"), pd.DataFrame) else []

    # 持仓可选
    holdings_ctx = None
    if positions_df is not None:
        hold = analyze_holdings(positions_df)
        positions = hold["positions"]
        holdings_ctx = {
            "summary": hold["summary"],
            "top15": _to_records(positions.sort_values("权重", ascending=False).head(15))
        }

    env = Environment(loader=BaseLoader(), autoescape=True)
    template = env.from_string(BASE_TEMPLATE)
    html = template.render(
        date=date_str,
        ind_sum=_to_records(ind_sum),
        anomalies=_to_records(anomalies),
        top_heat=_to_records(top_heat),
        sw_method=shenwan_method,
        sw_inds=_to_records(sw_inds),
        sw_leaders=_to_records(sw_leaders),
        sw_detail_sample=sw_detail_sample,
        holdings=holdings_ctx,
    )

    if output_path is None:
        os.makedirs("reports", exist_ok=True)
        output_path = os.path.join("reports", f"daily_{datetime.now().strftime('%Y%m%d')}.html")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return output_path


def cli(argv: Optional[list[str]] = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(prog="aqquant-report", description="Generate AQQuant daily HTML report")
    parser.add_argument("--out", dest="out", type=str, default=None, help="output html path, default reports/daily_YYYYMMDD.html")
    parser.add_argument("--positions", dest="positions", type=str, default=None, help="CSV path with columns: 代码,数量,成本价")
    parser.add_argument("--method", dest="method", type=str, default="inflow", choices=["inflow", "heat"], help="shenwan ranking basis")
    args = parser.parse_args(argv)

    positions_df = None
    if args.positions:
        positions_df = pd.read_csv(args.positions)

    out = generate_daily_report(output_path=args.out, positions_df=positions_df, shenwan_method=args.method)
    print(f"[AQQuant] Report generated: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())


