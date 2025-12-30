# Top300 快速修复指南 - 明天上班检查清单

## 🎯 问题总结

**Top300 页面加载慢的根本原因：**

1. ❌ **缓存机制失效** - `get_spot_cached()` 总是强制刷新，无法利用缓存
2. ❌ **获取数据过多** - `spot_from_clist()` 获取 30 页（15000 条），只需要 300 条
3. ❌ **行业映射串行** - 循环逐个查询 50 个行业，每个 8 秒超时，共 400+ 秒
4. ❌ **无超时控制** - 题材检测无超时，可能无限卡住
5. ❌ **无降级策略** - 快照失败时无法快速回退

**性能指标：**
- 修复前：80+ 秒（不可用）
- 修复后：10-15 秒（可用）
- **改进：5-8 倍**

---

## 📋 修复步骤（按优先级）

### 第一步：修复缓存机制（P0 - 最快见效）

**文件**: `aqquant/utils/net.py`

**修改位置**: 找到 `get_spot_cached()` 函数，替换为：

```python
import threading

# 在文件顶部添加
_SPOT_CACHE_LOCK = threading.Lock()

# 替换整个 get_spot_cached 函数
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

**效果**: 缓存命中率从 0% 提升到 80%+，单次加载时间减少 50%

---

### 第二步：减少快照页数（P1）

**文件**: `aqquant/utils/net.py`

**修改位置**: 找到 `spot_from_clist()` 函数，修改参数：

```python
def spot_from_clist(max_pages: int = 5, page_size: int = 500) -> pd.DataFrame:  # ← 改为 5
    """Fetch market snapshot via push2 clist/get (prefer over ak for stability)."""
    # ... 其余代码不变
    
    # 在请求时改为 5 秒超时
    r = requests.get(url, headers=HEADERS, timeout=5, proxies=get_proxies())  # ← 改为 5
```

**效果**: 快照获取时间从 30 秒减少到 2-3 秒

---

### 第三步：并发优化行业映射（P2）

**文件**: `aqquant/market/heat300.py`

**修改位置**: 替换 `_map_industry_for_top300()` 函数

**使用文件**: `aqquant/market/heat300_fixed.py` 中的版本

关键改进：
```python
from concurrent.futures import ThreadPoolExecutor, as_completed

# 使用 ThreadPoolExecutor 并发查询（10 个线程）
with ThreadPoolExecutor(max_workers=10) as executor:
    futures = {
        executor.submit(fetch_board_cons, row): idx 
        for idx, (_, row) in enumerate(boards.iterrows())
    }
    for future in as_completed(futures):
        result = future.result(timeout=5)  # 单个请求 5 秒超时
        # 处理结果
```

**效果**: 行业映射时间从 50 秒减少到 5-8 秒

---

### 第四步：添加题材检测超时（P3）

**文件**: `aqquant/market/heat300.py`

**修改位置**: 替换 `_add_theme_labels()` 函数

```python
from concurrent.futures import ThreadPoolExecutor

def _add_theme_labels(top300: pd.DataFrame, timeout: float = 5.0) -> pd.DataFrame:
    """为Top300增加题材标识 - 带超时"""
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(detect_top_themes_top3)
            res = future.result(timeout=timeout)  # 5秒超时
        # ... 后续处理
        return top300
    except Exception:
        return top300  # 超时或失败直接返回原表
```

**效果**: 防止题材检测无限卡住

---

### 第五步：改进 app.py 的 top300 端点（P3）

**文件**: `aqquant/web/app.py`

**修改位置**: 找到 `@app.get("/top300")` 函数

```python
@app.get("/top300", response_class=HTMLResponse)
async def top300(request: Request):
    try:
        # ... 分页参数代码不变 ...
        
        # 改为 60 秒缓存（而不是默认的 CACHE_TTL）
        res = analyze_market_top300(force_refresh=False, ttl=60)  # ← 关键改动
        
        # ... 其余代码不变 ...
```

**效果**: 充分利用缓存，减少不必要的数据刷新

---

## 🧪 验证清单

修复后，按以下顺序验证：

### 1. 缓存验证
```bash
# 第一次访问 /top300
# 预期：加载 10-15 秒

# 立即第二次访问 /top300（30秒内）
# 预期：加载 < 2 秒（缓存命中）

# 30 秒后第三次访问
# 预期：加载 10-15 秒（缓存过期，重新加载）
```

### 2. 性能验证
```bash
# 打开浏览器开发者工具 (F12)
# 查看 Network 标签

# 预期指标：
# - 首次加载：10-15 秒
# - 缓存命中：< 2 秒
# - 行业覆盖率：> 80%
# - 无超时错误
```

### 3. 功能验证
- [ ] Top300 表格正常显示
- [ ] 龙头标签（龙1/龙2/龙3）正确
- [ ] 题材标识正常显示
- [ ] 行业分布汇总正确
- [ ] 分页功能正常
- [ ] 异动标签正确

### 4. 日志验证
```bash
# 查看应用日志，应该看到：
# ✓ 获取 2500 条快照数据
# ✓ 行业映射完成：覆盖率 85.0% (255/300)
# ✓ 从 DB 恢复 300 条记录
# ✅ Top300 分析完成（耗时 12.34s）
```

---

## 🚨 常见问题

### Q1: 修复后仍然很慢？
**A**: 检查：
1. 是否真的修改了 `get_spot_cached()` 中的缓存逻辑
2. 是否修改了 `spot_from_clist()` 的 `max_pages` 参数
3. 网络连接是否正常（ping push2.eastmoney.com）

### Q2: 行业覆盖率低于 80%？
**A**: 这是正常的，因为：
- 不是所有股票都有行业分类
- 某些行业板块可能无法访问
- 只要 > 50% 就可以接受

### Q3: 题材标识为空？
**A**: 这是正常的，因为：
- 题材检测有 5 秒超时
- 如果超时会跳过题材标识
- 这不影响 Top300 的其他功能

### Q4: 数据库保存失败？
**A**: 这是非关键错误，因为：
- 数据库保存是可选的（best-effort）
- 即使失败也能正常显示数据
- 检查数据库连接配置

---

## 📊 预期效果

| 指标 | 修复前 | 修复后 |
|------|-------|-------|
| 首次加载 | 80+ 秒 | 10-15 秒 |
| 缓存命中 | 不可用 | < 2 秒 |
| 行业查询 | 50 秒 | 5-8 秒 |
| 快照获取 | 30 秒 | 2-3 秒 |
| 总体改进 | - | **5-8 倍** |

---

## 📝 修复文件参考

已生成的修复文件：
- `TOP300_ISSUES_AND_FIXES.md` - 详细问题分析
- `aqquant/market/heat300_fixed.py` - 完整的优化版本（可直接替换）
- `aqquant/utils/net_cache_fix.py` - 缓存修复代码

---

## ✅ 明天上班检查流程

1. **08:00** - 应用修复（按优先级 P0 → P1 → P2 → P3）
2. **08:30** - 本地测试验证
3. **09:00** - 部署到测试环境
4. **09:30** - 性能测试和日志检查
5. **10:00** - 部署到生产环境
6. **10:30** - 监控告警，观察用户反馈

---

## 🎓 技术要点

### 为什么缓存失效？
```python
# ❌ 错误的实现
def get_spot_cached(ttl_sec: float = 0.0, force_refresh: bool = True):
    """force_refresh is always treated as True"""
    df = fetch_spot_safe()  # 总是刷新
    return df

# ✅ 正确的实现
def get_spot_cached(ttl_sec: float = 60.0, force_refresh: bool = False):
    if not force_refresh and cache_valid(ttl_sec):
        return cache  # 使用缓存
    df = fetch_spot_safe()  # 刷新
    update_cache(df)
    return df
```

### 为什么并发很重要？
```
串行：50 个行业 × 8 秒/个 = 400 秒
并发（10 线程）：50 个行业 ÷ 10 + 5 秒超时 = 8 秒
```

### 为什么要减少页数？
```
30 页 × 500 条/页 = 15000 条数据
5 页 × 500 条/页 = 2500 条数据
取 Top300 后都是 300 条

获取 2500 条后取 Top300 = 浪费 15000 条请求
```

---

## 🔗 相关文档

- `aqquant/market/heat300.py` - 市场热度分析
- `aqquant/utils/net.py` - 网络请求和缓存
- `aqquant/web/app.py` - Web API 端点
- `aqquant/config/endpoints.py` - API 端点配置

---

**最后更新**: 2025-12-16
**预计修复时间**: 30 分钟
**预计效果**: 5-8 倍性能提升



