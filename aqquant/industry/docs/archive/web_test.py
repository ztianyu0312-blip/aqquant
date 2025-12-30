"""
热门题材 Top3 Web 测试服务（Flask）
- 端口: 8501（与常见可视化端口保持一致）
- 页面: http://localhost:8501/
"""
from flask import Flask, jsonify, render_template_string, request
from aqquant.industry.shenwan import (
    get_hot_themes_top3,
    clear_hot_themes_cache,
)

app = Flask(__name__)

HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>热门题材 Top3（当日）</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; margin: 0; padding: 20px; background: #f6f7fb; }
    .wrap { max-width: 1100px; margin: 0 auto; }
    h1 { margin: 0 0 12px; }
    .toolbar { display: flex; gap: 10px; flex-wrap: wrap; margin: 12px 0 20px; }
    button { padding: 10px 16px; border: none; border-radius: 8px; cursor: pointer; font-weight: 600; }
    .primary { background: #4CAF50; color: #fff; }
    .secondary { background: #2196F3; color: #fff; }
    .danger { background: #f44336; color: #fff; }
    .card { background: #fff; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); padding: 16px; margin-bottom: 16px; }
    table { width: 100%; border-collapse: collapse; }
    th, td { text-align: left; padding: 10px; border-bottom: 1px solid #eee; }
    th { background: #fafafa; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; }
    .kpi { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: #fff; border-radius: 10px; padding: 14px; }
    .kpi .rank { font-size: 22px; font-weight: 700; }
    .muted { color: #666; }
    .meta { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 8px; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 12px; color: #fff; margin-left: 6px; }
    .ok { background: #4CAF50; } .warn { background: #ff9800; } .err { background: #f44336; }
    .errbox { background: #ffebee; border: 1px solid #ef5350; color: #b71c1c; border-radius: 8px; padding: 10px; margin-top: 8px; }
    .small { font-size: 12px; color: #888; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>🔥 热门题材 Top3（当日）</h1>
    <div class="small">端口 8501 · 如需刷新或清空缓存请使用下方按钮</div>
    <div class="toolbar">
      <button class="primary" onclick="fetchData()">📊 获取数据</button>
      <button class="secondary" onclick="forceRefresh()">🔄 强制刷新</button>
      <button class="danger" onclick="clearCache()">🗑️ 清空缓存</button>
    </div>

    <div id="content"></div>
  </div>

<script>
function fmt(n, d=2){ if(n===null||n===undefined||Number.isNaN(n)) return '-'; if(typeof n==='number') return n.toFixed(d); return n; }
function heatColor(v){ if(v>=75) return '#4CAF50'; if(v>=50) return '#FFC107'; if(v>=25) return '#FF9800'; return '#f44336'; }

function render(data){
  const top3 = data.top3 || [];
  const all = data.all_themes || [];
  const meta = data.meta || { source: '-', cache_hit: false, timestamp: 0, errors: [] };
  let html = '';

  // Top3
  html += '<div class="card"><h3>🏆 Top3 热门题材</h3>';
  if(top3.length===0){ html += '<div class="muted">暂无数据</div>'; }
  else{
    html += '<div class="grid">';
    top3.forEach((r,i)=>{
      html += `<div class="kpi"><div class="rank">#${i+1} ${r.题材}</div>
        <div>热度: <b style="color:${heatColor(r.热度)}">${fmt(r.热度)}</b></div>
        <div>涨幅: ${fmt(r.涨幅)}%</div>
        <div>净流入: ${fmt(r.净流入)} 亿</div>
        <div>涨停率: ${fmt(r.涨停率)}%</div>
        <div>成分数: ${r.成分数}</div>
      </div>`;
    });
    html += '</div>';
  }
  html += '</div>';

  // 全部
  html += '<div class="card"><h3>📈 全部题材（前20）</h3>';
  if(all.length===0){ html += '<div class="muted">暂无数据</div>'; }
  else{
    html += '<table><thead><tr><th>#</th><th>题材</th><th>热度</th><th>涨幅%</th><th>净流入(亿)</th><th>涨停率%</th><th>成分数</th></tr></thead><tbody>';
    all.slice(0,20).forEach((r,i)=>{
      html += `<tr><td>${i+1}</td><td>${r.题材}</td><td><b style="color:${heatColor(r.热度)}">${fmt(r.热度)}</b></td><td>${fmt(r.涨幅)}</td><td>${fmt(r.净流入)}</td><td>${fmt(r.涨停率)}</td><td>${r.成分数}</td></tr>`;
    });
    html += '</tbody></table>';
  }
  html += '</div>';

  // 诊断
  html += '<div class="card"><h3>📋 诊断信息</h3>';
  const sb = meta.source ? 'ok' : 'err';
  const cb = meta.cache_hit ? 'ok' : 'warn';
  const dt = meta.timestamp ? new Date(meta.timestamp*1000).toLocaleString() : '-';
  html += `<div class="meta">
    <div>数据源: ${meta.source || '-'} <span class="badge ${sb}">${meta.source||'失败'}</span></div>
    <div>缓存命中: ${meta.cache_hit} <span class="badge ${cb}">${meta.cache_hit?'命中':'未命中'}</span></div>
    <div>更新时间: ${dt}</div>
    <div>错误数: ${meta.errors?.length||0}</div>
  </div>`;
  if(meta.errors && meta.errors.length){
    html += '<div class="errbox">⚠️ 错误（最多展示 5 条）<br>' + meta.errors.slice(0,5).map(e=>`• ${e}`).join('<br>') + (meta.errors.length>5?`<br>... 还有 ${meta.errors.length-5} 条`:'') + '</div>';
  }
  html += '</div>';

  document.getElementById('content').innerHTML = html;
}

async function fetchJSON(url, opts){ const r = await fetch(url, opts); if(!r.ok) throw new Error(await r.text()); return r.json(); }
async function fetchData(){ const j = await fetchJSON('/api/hot-themes/top3'); render(j); }
async function forceRefresh(){ const j = await fetchJSON('/api/hot-themes/refresh', {method:'POST'}); render(j); }
async function clearCache(){ await fetchJSON('/api/hot-themes/clear-cache', {method:'POST'}); await fetchData(); }

window.onload = fetchData;
</script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/api/hot-themes/top3')
def api_top3():
    result = get_hot_themes_top3(force_refresh=False, ttl=30.0)
    return jsonify({
        "code": 0,
        "message": "success",
        "top3": result["top3"].to_dict(orient="records"),
        "all_themes": result["all_themes"].to_dict(orient="records"),
        "meta": result["meta"],
    })

@app.route('/api/hot-themes/refresh', methods=['POST'])
def api_refresh():
    result = get_hot_themes_top3(force_refresh=True, ttl=30.0)
    return jsonify({
        "code": 0,
        "message": "refreshed",
        "top3": result["top3"].to_dict(orient="records"),
        "all_themes": result["all_themes"].to_dict(orient="records"),
        "meta": result["meta"],
    })

@app.route('/api/hot-themes/clear-cache', methods=['POST'])
def api_clear_cache():
    clear_hot_themes_cache()
    return jsonify({"code": 0, "message": "cache cleared"})

if __name__ == '__main__':
    # 监听 0.0.0.0:8501，便于容器/远程访问
    app.run(host='0.0.0.0', port=8501, debug=False)