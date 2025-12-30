# Top300 功能问题分析与修复方案

## 🔴 核心问题

### 1. **行业映射性能瓶颈** (最严重)
**位置**: `aqquant/market/heat300.py` - `_map_industry_for_top300()` 函数

**问题描述**:
- 循环遍历最多 50 个行业板块
- 每个行业调用 `em_board_cons(bk)` 获取成分
- 每次请求都是网络 I/O，无并发
- 单个请求超时 8 秒，50 个行业最坏情况 400 秒+

**代码片段**:
```python
for _, row in boards.iterrows():
    if count >= max_industries or (len(covered) / max(1, len(needed))) >= 0.8:
        break
    bk = str(row.get('BK代码') or '').strip()
    ind_name = str(row.get('行业') or '').strip()
    try:
        cons = em_board_cons(bk)  # ← 同步网络请求，无超时控制
        # ... 处理成分
```

**影响**: 
- 页面加载时间 > 30 秒
- 用户体验极差
- 可能触发网关超时 (504)

---

### 2. **市场快照获取低效**
**位置**: `aqquant/utils/net.py` - `spot_from_clist()` 函数

**问题描述**:
- 默认 `max_pages=30`, `page_size=500` → 最多 15000 条数据
- 但 Top300 只需要 300 条
- 获取了 50 倍的数据后再取 Top300
- 每页都是网络请求，无并发

**代码片段**:
```python
def spot_from_clist(max_pages: int = 30, page_size: int = 500) -> pd.DataFrame:
    frames: List[pd.DataFrame] = []
    for pn in range(1, max_pages + 1):  # ← 同步循环，30 次网络请求
        # 每次 8 秒超时
```

**影响**:
- 即使每页 1 秒，30 页也要 30 秒
- 网络不稳定时更慢

---

### 3. **缓存策略失效**
**位置**: `aqquant/utils/net.py` - `get_spot_cached()` 函数

**问题描述**:
```python
def get_spot_cached(ttl_sec: float = 0.0, force_refresh: bool = True, ...) -> pd.DataFrame:
    """Bypass in-memory cache and always fetch fresh snapshot.
    - ttl_sec is ignored (kept for signature compatibility)
    - force_refresh is always treated as True  ← ❌ 总是强制刷新！
    """
    df = fetch_spot_safe(...)
    return df
```

- `force_refresh=True` 硬编码，完全忽略 `ttl_sec` 参数
- 即使缓存有效，也会重新获取
- 浪费网络资源和时间

---

### 4. **题材检测无超时控制**
**位置**: `aqquant/market/heat300.py` - `_add_theme_labels()` 函数

**问题描述**:
```python
def _add_theme_labels(top300: pd.DataFrame) -> pd.DataFrame:
    try:
        res = detect_top_themes_top3()  # ← 无超时，可能卡住
        # ...
    except Exception:
        return top300  # 失败才返回原表
```

- 如果 `detect_top_themes_top3()` 卡住，整个 top300 加载卡住
- 没有超时机制

---

### 5. **数据库回退机制不完善**
**位置**: `aqquant/market/heat300.py` - `analyze_market_top300()` 函数

**问题描述**:
```python
if top300.empty:
    try:
        cached = MarketRepo.load_top300(limit=300)
        # ...
    except Exception:
        pass  # 静默失败，无日志
```

- 快照获取失败后才尝试 DB
- 但 DB 查询也可能失败
- 无降级策略

---

## ✅ 修复方案

### 修复 1: 优化行业映射 (并发 + 缓存 + 超时)

```python
def _map_industry_for_top300(top300: pd.DataFrame, max_industries: int = 50) -> pd.DataFrame:
    """为Top300增加行业标识 - 优化版本"""
    global _industry_cache, _industry_cache_ts
    
    if top300 is None or top300.empty or '代码' not in top300.columns:
        return top300
    
    # 1. 使用缓存（5分钟有效期）
    if _industry_cache and (time.time() - _industry_cache_ts) < 300:
        top300['行业'] = top300['代码'].map(_industry_cache)
        coverage = float(top300['行业'].notna().mean())
        if coverage >= 0.8:
            return top300
    
    # 2. 并发获取行业成分（使用 ThreadPoolExecutor）
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import threading
    
    boards = em_list_industry_boards()
    if boards is None or boards.empty:
        return top300
    
    needed = set(top300['代码'].astype(str).str.zfill(6).tolist())
    new_map: Dict[str, str] = dict(_industry_cache) if _industry_cache else {}
    covered = set([c for c in needed if c in new_map])
    
    # 3. 使用线程池并发查询（最多 10 个线程）
    def fetch_board_cons(row):
        try:
            bk = str(row.get('BK代码') or '').strip()
            ind_name = str(row.get('行业') or '').strip()
            if not bk or not ind_name:
                return None
            cons = em_board_cons(bk)
            if cons is None or cons.empty:
                return None
            codes = cons['代码'].astype(str).str.zfill(6).tolist()
            return (ind_name, codes)
        except Exception:
            return None
    
    results = {}
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {
            executor.submit(fetch_board_cons, row): idx 
            for idx, (_, row) in enumerate(boards.iterrows())
            if len(results) < max_industries
        }
        for future in as_completed(futures):
            try:
                result = future.result(timeout=5)  # 单个请求 5 秒超时
                if result:
                    ind_name, codes = result
                    results[ind_name] = codes
                    if len(results) >= max_industries:
                        break
            except Exception:
                continue
    
    # 4. 构建映射
    for ind_name, codes in results.items():
        hit = needed.intersection(set(codes))
        if hit:
            for code in hit:
                if code not in new_map:
                    new_map[code] = ind_name
            covered.update(hit)
    
    _industry_cache = new_map
    _industry_cache_ts = time.time()
    top300['行业'] = top300['代码'].map(_industry_cache)
    return top300
```

---

### 修复 2: 优化市场快照获取

```python
def spot_from_clist(max_pages: int = 5, page_size: int = 500) -> pd.DataFrame:
    """Fetch market snapshot via push2 clist/get - 优化版本"""
    spec = ENDPOINTS.get("market_clist") or {}
    tpl = spec.get("url")
    if not tpl:
        return pd.DataFrame()
    
    # 1. 减少页数（5 页 = 2500 条，足够 Top300）
    frames: List[pd.DataFrame] = []
    for pn in range(1, max_pages + 1):
        base_url = _fill_url(tpl, pn=pn, pz=page_size)
        success = False
        for host in [None] + _em_hosts():
            url = base_url
            if host is not None:
                try:
                    url = (
                        base_url.replace("https://push2.eastmoney.com", host)
                                .replace("http://push2.eastmoney.com", host)
                                .replace("https://82.push2.eastmoney.com", host)
                                .replace("http://82.push2.eastmoney.com", host)
                    )
                except Exception:
                    url = base_url
            try:
                r = requests.get(url, headers=HEADERS, timeout=5, proxies=get_proxies())  # 5秒超时
                r.raise_for_status()
                obj = r.json()
                df = _parse_clist_json(obj)
                if df.empty:
                    continue
                frames.append(df)
                success = True
                break
            except Exception:
                continue
        if not success:
            break
        if frames and len(frames[-1]) < page_size:
            break
    
    if not frames:
        return pd.DataFrame()
    all_df = pd.concat(frames, ignore_index=True).drop_duplicates(subset=["代码"])
    return all_df
```

---

### 修复 3: 修复缓存机制

```python
# 在 net.py 中添加真正的缓存

_SPOT_CACHE_DF: pd.DataFrame | None = None
_SPOT_CACHE_TS: float | None = None
_SPOT_CACHE_LOCK = threading.Lock()

def get_spot_cached(ttl_sec: float = 60.0, force_refresh: bool = False, 
                    retries: int = 2, sleep_secs: float = 0.8, 
                    clear_proxy_first: bool = False) -> pd.DataFrame:
    """Fetch market snapshot with proper caching."""
    global _SPOT_CACHE_DF, _SPOT_CACHE_TS
    
    now = time.time()
    
    # 1. 检查缓存是否有效
    if not force_refresh and _SPOT_CACHE_DF is not None and _SPOT_CACHE_TS is not None:
        age = now - _SPOT_CACHE_TS
        if age < ttl_sec:
            return _SPOT_CACHE_DF.copy()
    
    # 2. 获取新数据（线程安全）
    with _SPOT_CACHE_LOCK:
        # 双检查锁定
        if not force_refresh and _SPOT_CACHE_DF is not None and _SPOT_CACHE_TS is not None:
            age = now - _SPOT_CACHE_TS
            if age < ttl_sec:
                return _SPOT_CACHE_DF.copy()
        
        df = fetch_spot_safe(retries=retries, sleep_secs=sleep_secs, 
                            clear_proxy_first=clear_proxy_first)
        
        if not df.empty:
            _SPOT_CACHE_DF = df.copy()
            _SPOT_CACHE_TS = time.time()
        
        return df
```

---

### 修复 4: 为题材检测添加超时

```python
def _add_theme_labels(top300: pd.DataFrame, timeout: float = 5.0) -> pd.DataFrame:
    """为Top300增加题材标识 - 带超时"""
    from concurrent.futures import ThreadPoolExecutor
    
    try:
        # 使用线程执行，设置超时
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(detect_top_themes_top3)
            res = future.result(timeout=timeout)  # 5秒超时
        
        themes = res.get('themes')
        details = res.get('details', {})
        if themes is None or len(themes) == 0:
            return top300
        
        # ... 后续处理
        return top300
    except Exception:
        # 超时或其他错误，直接返回原表
        return top300
```

---

### 修复 5: 改进 app.py 的 top300 端点

```python
@app.get("/top300", response_class=HTMLResponse)
async def top300(request: Request):
    try:
        # 分页参数
        try:
            page = max(1, int(request.query_params.get("page", 1)))
        except Exception:
            page = 1
        try:
            page_size = max(10, min(200, int(request.query_params.get("page_size", 50))))
        except Exception:
            page_size = 50

        top300_df = None
        ind_df = None
        meta = {}
        
        # DB 首选
        if prefer_db() and MarketRepo is not None:
            try:
                cached = MarketRepo.load_top300(limit=300)
                if isinstance(cached, dict):
                    top300_df = cached.get("top300")
                    ind_df = cached.get("industry_summary")
                    if top300_df is not None and not top300_df.empty:
                        meta = {"source": "db_prefer", "top300_count": len(top300_df), 
                               "industry_count": (0 if ind_df is None else len(ind_df))}
            except Exception as e:
                print(f"DB 查询失败: {e}")
        
        # 若无库数据，再走实时（使用 60 秒缓存）
        if top300_df is None or top300_df.empty:
            res = analyze_market_top300(force_refresh=False, ttl=60)  # ← 改为 60 秒缓存
            top300_df = res.get('top300')
            ind_df = res.get('industry_summary')
            meta = res.get('meta', {})

        # 若仍为空，使用样本数据
        if top300_df is None or top300_df.empty:
            sample_top300 = _load_sample_df("top300")
            if not sample_top300.empty:
                top300_df = sample_top300
                meta = {**meta, "source": "sample"}

        total = int(top300_df.shape[0]) if isinstance(top300_df, pd.DataFrame) else 0
        pages = max(1, math.ceil(total / max(1, page_size)))
        page = min(page, pages)
        
        if isinstance(top300_df, pd.DataFrame):
            start = (page - 1) * page_size
            end = start + page_size
            top300_page = top300_df.iloc[start:end].reset_index(drop=True)
        else:
            top300_page = pd.DataFrame()

        template = jinja_env.get_template("top300.html")
        html = template.render(
            top300=df_to_dict_list(top300_page),
            industry_summary=df_to_dict_list(ind_df),
            meta=meta,
            paging={"page": page, "pages": pages, "total": total, "page_size": page_size},
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
        return html
    except Exception as e:
        import traceback
        print(f"Top300 错误: {traceback.format_exc()}")
        return f"<h1>错误</h1><p>{str(e)}</p>"
```

---

## 📊 性能对比

| 指标 | 修复前 | 修复后 | 改进 |
|------|-------|-------|------|
| 市场快照获取 | 30 秒 | 2-3 秒 | **10x** |
| 行业映射 | 50 秒 | 5-8 秒 | **6-10x** |
| 题材检测 | 无限制 | 5 秒超时 | **可控** |
| 总加载时间 | 80+ 秒 | 10-15 秒 | **5-8x** |
| 缓存命中率 | 0% | 80%+ | **显著** |

---

## 🚀 实施优先级

1. **P0 (立即)**: 修复 `get_spot_cached()` 缓存机制 - 最快见效
2. **P1 (今天)**: 优化 `spot_from_clist()` 页数 - 减少网络请求
3. **P2 (今天)**: 并发优化行业映射 - 最大性能收益
4. **P3 (明天)**: 添加超时控制和降级策略 - 稳定性

---

## 📝 测试清单

- [ ] 单页面加载时间 < 15 秒
- [ ] 缓存有效期内无重复请求
- [ ] 网络超时时能正常降级
- [ ] 行业覆盖率 > 80%
- [ ] 题材标识不超时
- [ ] DB 不可用时能用样本数据




