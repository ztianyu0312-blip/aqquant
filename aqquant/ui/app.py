import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO
import os
import sys
import time
import re
import json
import requests

from aqquant.portfolio import analyze_holdings
from aqquant.market.heat300 import analyze_market_top300
from aqquant.industry.shenwan import analyze_shenwan_top10
from aqquant.topics.auto import detect_top_themes_top3
from aqquant.replay.replay import analyze_replay
from aqquant.config.endpoints import ENDPOINTS
try:
    from aqquant.utils.net import net_diagnostics, clear_proxies, fetch_spot_with_meta, spot_cache_info
except Exception as e:
    import aqquant.utils.net as _net
    IMPORT_ERR_MSG = str(e)
    def net_diagnostics():
        fn = getattr(_net, "net_diagnostics", None)
        return fn() if callable(fn) else {"last_error": IMPORT_ERR_MSG, "env": {}, "last_ok_rows": None}
    def clear_proxies():
        fn = getattr(_net, "clear_proxies", None)
        return fn() if callable(fn) else None
    def fetch_spot_with_meta(*args, **kwargs):
        df_fn = getattr(_net, "fetch_spot_safe", None)
        if not callable(df_fn):
            return (pd.DataFrame(), {"ok": False, "rows": 0, "last_error": "fetch_spot_safe missing", "env": {}, "env_after": {}})
        df = df_fn()
        return df, {"ok": (not df.empty), "rows": int(df.shape[0]) if isinstance(df, pd.DataFrame) else 0, "last_error": IMPORT_ERR_MSG, "env": {}, "env_after": {}}
    def spot_cache_info():
        return {"ts": None, "age": None, "rows": None}

st.set_page_config(page_title="AQQuant - A股量化分析", layout="wide")


def _df_download_button(df: pd.DataFrame, label: str, filename: str):
    buf = BytesIO()
    df.to_csv(buf, index=False, encoding="utf-8-sig")
    st.download_button(label=label, data=buf.getvalue(), file_name=filename, mime="text/csv")


def _fill_url(tpl: str, defaults: dict) -> str:
    ts = str(int(time.time() * 1000))
    data = {"ts": ts}
    if defaults:
        data.update(defaults)
    return tpl.format(**data)


def _fetch_endpoint(name: str, url: str) -> dict:
    headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://quote.eastmoney.com/"}
    meta = {"name": name, "url": url}
    try:
        r = requests.get(url, headers=headers, timeout=8)
        text = (r.text or "").strip()
        meta.update({
            "status": r.status_code,
            "ok": r.ok,
            "length": len(text),
        })
        # 解析 JSON/JSONP
        m = re.match(r'^[a-zA-Z_\$][\w\$]*\((.*)\)\;?$', text)
        if m:
            try:
                data = json.loads(m.group(1))
                meta["parsed"] = True
                meta["keys"] = list(data.keys())[:5]
            except Exception:
                meta["parsed"] = False
        else:
            try:
                data = r.json()
                meta["parsed"] = True
                meta["keys"] = list(data.keys())[:5]
            except Exception:
                meta["parsed"] = False
    except requests.exceptions.ProxyError as e:
        meta.update({"ok": False, "error": f"ProxyError: {e}"})
    except Exception as e:
        meta.update({"ok": False, "error": f"{type(e).__name__}: {e}"})
    return meta


def common_menu():
    """公共菜单 - 缓存和刷新配置"""
    st.sidebar.markdown("---")
    st.sidebar.subheader("⚙️ 公共配置")
    
    # 缓存TTL设置（默认2小时 = 7200秒）
    ttl_default = int(st.session_state.get("ttl_sec", 7200))
    ttl = st.sidebar.number_input(
        "缓存TTL(秒)", 
        min_value=0, 
        max_value=86400, 
        value=ttl_default, 
        step=300,
        help="默认2小时。在TTL内重复进入页面不再请求网络"
    )
    st.session_state["ttl_sec"] = int(ttl)
    
    # 刷新按钮
    if st.sidebar.button("🔄 刷新所有数据", width='stretch'):
        st.session_state["force_refresh"] = True
        st.toast("已标记刷新，将强制拉取实时数据")
        st.rerun()

    # 立即重启按钮
    if st.sidebar.button("🔁 立即重启应用", width='stretch'):
        st.toast("正在重启…")
        st.rerun()



def debug_panel():
    with st.sidebar.expander("调试 / 网络", expanded=False):
        st.caption("若出现‘实时数据获取失败或被代理拦截’，在此自检/清理并重试。")
        # 环境概览
        diag = net_diagnostics()
        st.write("Python:", sys.executable)
        st.write("最近一次OK行数:", diag.get("last_ok_rows"))
        st.write("最近错误:")
        st.code(str(diag.get("last_error")))
        env = diag.get("env", {}) or {}
        st.write("关键环境变量:")
        st.json({k: env.get(k) for k in ["HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY","http_proxy","https_proxy","all_proxy","no_proxy"]})

        # 选项：禁用示例回退
        st.checkbox("仅显示实时数据（禁用示例回退）", key="no_demo_fallback", value=st.session_state.get("no_demo_fallback", False))

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("连通性自检", width='stretch'):
                with st.status("正在检测数据源…", expanded=True):
                    df, meta = fetch_spot_with_meta(retries=1, sleep_secs=0.5, clear_proxy_first=False)
                    st.write({k: meta.get(k) for k in ["ok","rows","last_error"]})
                    st.json({"env": meta.get("env"), "env_after": meta.get("env_after")})
                    if meta.get("ok"):
                        st.success("数据源正常")
                        st.toast("自检通过，正在重启以应用修复…")
                        st.rerun()
                    else:
                        st.error("仍无法获取实时数据，请尝试‘清理代理并重启’或检查网络/公司代理。")
        with col_b:
            if st.button("清理代理并重启", width='stretch'):
                clear_proxies()
                st.toast("已清理代理并扩充 NO_PROXY，正在重载…")
                st.rerun()

        # 新增：东财端点连通测试按钮
        if st.button("东财端点连通测试", width='stretch'):
            with st.status("正在测试东财端点…", expanded=True):
                results = []
                for key, spec in ENDPOINTS.items():
                    url = _fill_url(spec["url"], spec.get("defaults", {}))
                    meta = _fetch_endpoint(key, url)
                    results.append(meta)
                    st.write({
                        "name": meta.get("name"),
                        "status": meta.get("status"),
                        "ok": meta.get("ok"),
                        "parsed": meta.get("parsed"),
                        "length": meta.get("length"),
                        "keys": meta.get("keys"),
                        "error": meta.get("error"),
                    })
                ok_cnt = sum(1 for m in results if m.get("ok"))
                st.write(f"SUMMARY: {ok_cnt}/{len(results)} endpoints OK")
                if ok_cnt == len(results):
                    st.success("端点连通正常")
                    if st.session_state.get("auto_restart_on_fix", True):
                        st.toast("端点自检通过，正在重启以应用修复…")
                        st.rerun()
                else:
                    st.warning("部分端点不可达，请确认 NO_PROXY/公司代理放行 .eastmoney.com 与 82.push2.eastmoney.com")


def page_holdings():
    st.header("个人持仓深度分析")
    st.caption("上传持仓CSV（列：代码, 数量, 成本价），自动计算盈亏、技术指标与调仓建议")

    up = st.file_uploader("上传持仓CSV", type=["csv"]) 
    example = st.checkbox("使用示例数据")

    df_in = None
    if example:
        df_in = pd.DataFrame({
            "代码": ["600000", "000858", "000651"],
            "数量": [1000, 500, 2000],
            "成本价": [10.5, 120.0, 8.7],
        })
    elif up is not None:
        df_in = pd.read_csv(up)

    if df_in is not None:
        with st.spinner("正在分析，请稍候…"):
            res = analyze_holdings(df_in)
        pos = res["positions"]
        summ = res["summary"]

        # 概览指标（兼容新版与旧版字段）
        c1, c2, c3, c4 = st.columns(4)
        total_value = float(summ.get('总市值') or summ.get('总市值(估)') or 0)
        total_pnl = float(summ.get('总浮动盈亏') if '总浮动盈亏' in summ else summ.get('总盈亏', 0) or 0)
        total_ratio = float(summ.get('总盈亏率') or 0)
        hold_cnt = int(summ.get('持仓数量(只)') or summ.get('持仓数量') or len(pos))
        c1.metric("总市值", f"{total_value:.0f}")
        c2.metric("总浮动盈亏", f"{total_pnl:.0f}")
        c3.metric("总盈亏率", f"{total_ratio*100:.2f}%")
        c4.metric("持仓数量(只)", f"{hold_cnt}")

        # 新增：强弱/风险概览（若有）
        extra_cols = st.columns(3)
        if all(k in summ for k in ['强势个股','弱势个股','高风险个股']):
            extra_cols[0].metric("强势个股", f"{int(summ['强势个股'])}只")
            extra_cols[1].metric("弱势个股", f"{int(summ['弱势个股'])}只")
            extra_cols[2].metric("高风险个股", f"{int(summ['高风险个股'])}只")

        st.subheader("持仓明细")
        # 展示列：优先新版字段，兼容旧版
        display_cols = [
            # 基础
            "代码","名称","数量","成本价","最新价","盈亏率","浮动盈亏","权重","涨跌幅","主力净流入","成交额",
            # 趋势/强弱
            "MA5","MA20","MA60","趋势","Alpha_7d","强弱",
            # 风险
            "ATR","风险评分","止损价","止盈价",
            # 行业
            "行业","行业热度",
            # 旧版兼容
            "市盈率-动态","市净率","RSI14","买入区间","止盈目标1","止盈目标2","建议仓位","资金风险预警","建议"
        ]
        show_cols = [c for c in display_cols if c in pos.columns]
        if not show_cols:
            st.warning("未检测到新版字段（如 强弱/ATR/风险评分/行业等）。如刚升级，请在左侧点击‘🔁 立即重启应用’后重试。")
            show_cols = [c for c in ["代码","名称","数量","成本价","最新价","盈亏率","权重"] if c in pos.columns]
        st.dataframe(pos[show_cols], width="stretch", height=520)
        _df_download_button(pos[show_cols], "下载持仓分析CSV", "holdings_analysis.csv")

        # 权重饼图
        if "权重" in pos.columns:
            fig = px.pie(pos.head(15), names="名称" if "名称" in pos.columns else "代码", values="权重", title="前15持仓权重")
            st.plotly_chart(fig, width='stretch')


def _demo_top300() -> pd.DataFrame:
    data = []
    for i in range(1, 21):
        code = f"60{str(1000+i).zfill(4)}"
        data.append({
            "代码": code,
            "名称": f"示例股{i}",
            "行业": "示例行业" if i % 2 else "示例行业B",
            "最新价": 10 + i * 0.5,
            "涨跌幅": (-1)**i * (i % 7),
            "换手率": 5 + (i % 12),
            "成交额": 1e8 * (1 + i/10),
            "主力净流入": 1e7 * ((i % 5) - 2),
            "热度评分": 0.6 + (i / 100),
            "异动": "高换手" if (i % 3 == 0) else ("大幅波动" if (i % 5 == 0) else ""),
        })
    return pd.DataFrame(data)


def page_heat300():
    st.header("市场热度Top300 分析")
    st.caption("基于换手率、成交额、涨跌幅、主力净流入的综合热度评分，辅以行业分布与异动识别")

    # 使用全局缓存配置
    ttl = int(st.session_state.get("ttl_sec", 7200))
    force = bool(st.session_state.get("force_refresh", False))

    with st.spinner("正在计算市场热度…"):
        res = analyze_market_top300(force_refresh=force, ttl=float(ttl))
    # 用过一次后复位全局强制刷新标记
    if st.session_state.get("force_refresh"):
        st.session_state["force_refresh"] = False

    top300 = res.get("top300")
    ind_sum = res.get("industry_summary")

    if top300 is None or top300.empty:
        if st.session_state.get("no_demo_fallback"):
            st.error("实时数据获取失败或被代理拦截。已关闭示例回退。请在左侧‘调试/网络’里点击‘清理代理并重启’或‘连通性自检’后刷新。")
            return
        st.warning("实时数据获取失败或被代理拦截。以下为示例数据，网络恢复后刷新即可回到实时。")
        top300 = _demo_top300()
        ind_sum = top300.groupby('行业').agg(数量=('代码','count'), 净流入=('主力净流入','sum'), 平均涨跌幅=('涨跌幅','mean')).reset_index()

    st.subheader("Top300 股票列表")
    st.dataframe(top300, width="stretch", height=420)
    _df_download_button(top300, "下载Top300", "top300.csv")

    st.subheader("行业分布与净流入")
    col1, col2 = st.columns(2)
    with col1:
        if not ind_sum.empty:
            fig1 = px.bar(ind_sum.sort_values("数量", ascending=False).head(20), x="行业", y="数量", title="Top300 行业分布（数量）")
            st.plotly_chart(fig1, width='stretch')
    with col2:
        if not ind_sum.empty and "净流入" in ind_sum.columns:
            fig2 = px.bar(ind_sum.sort_values("净流入", ascending=False).head(20), x="行业", y="净流入", title="Top300 行业净流入")
            st.plotly_chart(fig2, width='stretch')

    # 异动筛选
    st.subheader("异动识别")
    anomalies = top300[top300["异动"].astype(str).str.len() > 0]
    st.dataframe(anomalies, width="stretch", height=320)


def page_shenwan():
    st.header("申万一级行业 Top10 分析")
    method = st.selectbox("排序依据", ["inflow", "heat"], format_func=lambda x: "净流入优先" if x=="inflow" else "热度评分优先")

    # 使用全局缓存配置
    ttl = int(st.session_state.get("ttl_sec", 7200))
    force = bool(st.session_state.get("force_refresh", False))

    with st.spinner("正在分析申万行业…"):
        res = analyze_shenwan_top10(method=method, force_refresh=force, ttl=float(ttl))

    if st.session_state.get("force_refresh"):
        st.session_state["force_refresh"] = False

    inds = res.get("industries")
    leaders = res.get("leaders")
    meta = res.get("meta", {})

    # 诊断提示条
    if isinstance(meta, dict):
        src = meta.get("source") or "unknown"
        ind_cnt = meta.get("industry_count")
        cons_cnt = meta.get("cons_count")
        errs = meta.get("errors") or []
        msg = f"来源: {src} | 行业数: {ind_cnt} | 成分抓取总量: {cons_cnt}"
        if isinstance(inds, pd.DataFrame) and len(inds) > 0:
            st.info(msg)
            if errs:
                with st.expander("申万行业诊断 - 错误详情", expanded=False):
                    for e in errs[:10]:
                        st.write("- ", e)
        else:
            st.warning("当前无申万行业数据。" + " " + msg)
            if errs:
                with st.expander("申万行业诊断 - 错误详情", expanded=True):
                    for e in errs[:10]:
                        st.write("- ", e)

    st.subheader("Top10 行业概览")
    st.dataframe(inds, width="stretch", height=380)
    _df_download_button(inds, "下载行业概览", "shenwan_top10.csv")

    if not inds.empty:
        metric_cols = st.columns(3)
        total_inflow = float(inds.get("净流入", pd.Series([0])).sum())
        avg_pct = float(inds.get("平均涨跌幅", pd.Series([0])).mean())
        avg_heat = float(inds.get("热度评分", pd.Series([0])).mean()) if "热度评分" in inds.columns else 0
        metric_cols[0].metric("Top10净流入(亿元)", f"{total_inflow/1e8:.2f}")
        metric_cols[1].metric("平均涨跌幅", f"{avg_pct:.2f}%")
        metric_cols[2].metric("平均热度评分", f"{avg_heat:.2f}")

        fig = px.bar(inds, x="行业", y="净流入", title="Top10 行业净流入") if "净流入" in inds.columns else None
        if fig:
            st.plotly_chart(fig, width='stretch')

    st.subheader("行业龙头")
    st.dataframe(leaders, width="stretch", height=260)


def page_themes_top3():
    st.header("自动热门题材 Top3（当日）")
    st.caption("自动从概念/行业榜单检测。热度 = 涨幅(趋势)×资金×涨停强度。支持手动刷新与TTL缓存。")

    # 使用全局缓存配置
    ttl = int(st.session_state.get("ttl_sec", 7200))
    force = bool(st.session_state.get("force_refresh", False))

    with st.spinner("正在检测当日热门题材…"):
        res = detect_top_themes_top3(force_refresh=force, ttl=float(ttl))

    if st.session_state.get("force_refresh"):
        st.session_state["force_refresh"] = False

    themes = res.get("themes", pd.DataFrame())
    source = res.get("source", "")
    details = res.get("details", {})

    if themes is None or themes.empty:
        st.warning("暂未获取到实时题材榜（可能被代理拦截）。请稍后重试或切换网络。")
        return

    st.info(f"数据来源: {'概念' if source=='concept' else ('行业' if source=='industry' else '未知')}")

    st.subheader("Top3 题材概览")
    st.dataframe(themes, width="stretch", height=240)

    for idx, row in themes.iterrows():
        name = row["题材"]
        st.markdown(f"### {idx+1}. {name}")
        d = details.get(name, {})
        leaders_inflow = d.get("leaders_by_inflow")
        leaders_pct = d.get("leaders_by_pct")
        if isinstance(leaders_inflow, pd.DataFrame) and not leaders_inflow.empty:
            st.write("净流入领先（Top5）")
            st.dataframe(leaders_inflow, width="stretch", height=200)
        if isinstance(leaders_pct, pd.DataFrame) and not leaders_pct.empty:
            st.write("涨幅领先（Top5）")
            st.dataframe(leaders_pct, width="stretch", height=200)


def page_replay():
    st.header("复盘：涨停 / 炸板 / 龙虎榜")
    st.caption("来源优先 AkShare；支持手动刷新与TTL缓存；给出‘为何涨停/炸板’与‘是否可介入’简易建议。")

    import datetime as _dt
    
    # 使用全局缓存配置
    ttl = int(st.session_state.get("ttl_sec", 7200))
    force = bool(st.session_state.get("force_refresh", False))
    
    today = _dt.date.today()
    default_date = today
    if today.weekday() >= 5:  # 周末回看上一个交易日（周五）
        default_date = today - _dt.timedelta(days=today.weekday() - 4)
    the_date = st.date_input("交易日", value=default_date)

    with st.spinner("正在抓取复盘数据…"):
        res = analyze_replay(date=the_date, force_refresh=force, ttl=float(ttl))

    if st.session_state.get("force_refresh"):
        st.session_state["force_refresh"] = False

    up_df = res.get("limit_up", pd.DataFrame())
    dn_df = res.get("limit_down", pd.DataFrame())
    zb_df = res.get("zhaban", pd.DataFrame())
    lhb = res.get("lhb", {}) or {}
    lhb_sum = lhb.get("summary", pd.DataFrame())
    lhb_det = lhb.get("details", pd.DataFrame())

    tabs = st.tabs(["涨停池", "炸板池", "跌停池", "龙虎榜-汇总", "龙虎榜-明细"])    

    with tabs[0]:
        st.subheader("涨停池（含理由/建议）")
        if up_df.empty:
            st.warning("暂无涨停数据（可能是网络问题或数据源不可用）。")
        else:
            show_cols = [c for c in ["代码","名称","连板数","行业","题材","主力净流入","涨跌幅","涨停理由","入场建议"] if c in up_df.columns]
            st.dataframe(up_df[show_cols], width='stretch', height=420)
            _df_download_button(up_df[show_cols], "下载涨停池", "limit_up.csv")

    with tabs[1]:
        st.subheader("炸板池（含原因/建议）")
        if zb_df.empty:
            st.warning("暂无炸板数据。")
        else:
            show_cols = [c for c in ["代码","名称","行业","题材","主力净流入","涨跌幅","炸板原因","入场建议"] if c in zb_df.columns]
            st.dataframe(zb_df[show_cols], width='stretch', height=420)
            _df_download_button(zb_df[show_cols], "下载炸板池", "zhaban.csv")

    with tabs[2]:
        st.subheader("跌停池（含建议）")
        if dn_df.empty:
            st.warning("暂无跌停数据。")
        else:
            show_cols = [c for c in ["代码","名称","行业","题材","主力净流入","涨跌幅","入场建议"] if c in dn_df.columns]
            st.dataframe(dn_df[show_cols], width='stretch', height=420)
            _df_download_button(dn_df[show_cols], "下载跌停池", "limit_down.csv")

    with tabs[3]:
        st.subheader("龙虎榜 - 汇总（含建议）")
        if lhb_sum.empty:
            st.warning("暂无龙虎榜汇总。")
        else:
            filt_pos = st.checkbox("仅看净买额>0", value=True)
            show = lhb_sum.copy()
            if filt_pos and "净买额" in show.columns:
                show = show[pd.to_numeric(show["净买额"], errors='coerce') > 0]
            show_cols = [c for c in ["代码","名称","净买额","买方席位Top1","卖方席位Top1","机构参与","游资活跃","行业","题材","入场建议"] if c in show.columns]
            st.dataframe(show[show_cols], width='stretch', height=420)
            _df_download_button(show[show_cols], "下载龙虎榜汇总", "lhb_summary.csv")

    with tabs[4]:
        st.subheader("龙虎榜 - 明细")
        if lhb_det.empty:
            st.warning("暂无龙虎榜明细。")
        else:
            st.dataframe(lhb_det, width='stretch', height=420)
            _df_download_button(lhb_det, "下载龙虎榜明细", "lhb_details.csv")

# Sidebar Navigation
st.sidebar.title("AQQuant")
debug_panel()
common_menu()

nav = st.sidebar.radio("功能导航", ["持仓分析", "市场热度Top300", "申万行业Top10", "热门题材Top3", "复盘：涨停/炸板/龙虎榜"])

if nav == "持仓分析":
    page_holdings()
elif nav == "市场热度Top300":
    page_heat300()
elif nav == "申万行业Top10":
    page_shenwan()
elif nav == "热门题材Top3":
    page_themes_top3()
else:
    # 复盘页面
    page_replay()
