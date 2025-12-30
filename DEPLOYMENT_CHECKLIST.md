# AQQuant v1.0 部署检查清单

**项目**: AQQuant 量化分析平台  
**版本**: 1.0.0  
**部署日期**: 2025-12-08

---

## ✅ 前置条件检查

### 环境要求
- [ ] Python 3.8+ 已安装
- [ ] MySQL 5.7+ 已安装并运行
- [ ] pip 包管理器可用
- [ ] 网络连接正常

### 依赖检查
```bash
# 检查 Python 版本
python --version  # 应该是 3.8+

# 检查 MySQL 连接
mysql -h 127.0.0.1 -u root -p

# 检查 pip
pip --version
```

---

## 📦 安装步骤

### 步骤 1: 克隆或获取项目
- [ ] 项目代码已获取
- [ ] 项目目录结构完整
- [ ] 所有文件已就位

```bash
# 验证目录结构
ls -la aqquant/
ls -la aqquant/industry/
ls -la aqquant/web/
ls -la aqquant/api/
```

### 步骤 2: 安装依赖
- [ ] 依赖包已安装

```bash
# 安装依赖
pip install -r requirements.txt

# 或手动安装关键包
pip install fastapi uvicorn pandas pymysql jinja2 akshare
```

### 步骤 3: 配置环境
- [ ] MySQL 环境变量已设置
- [ ] 其他环境变量已配置

```bash
# 设置 MySQL 环境变量
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=root
export MYSQL_DB=aqquant

# 验证环境变量
echo $MYSQL_HOST
echo $MYSQL_USER
```

---

## 🗄️ 数据库检查

### 步骤 1: 验证 MySQL 连接
- [ ] MySQL 服务运行正常
- [ ] 可以连接到 MySQL

```bash
# 测试连接
mysql -h 127.0.0.1 -u root -p -e "SELECT 1;"

# 或使用 Python
python << 'EOF'
from aqquant.utils.db import get_store
store = get_store()
print("✅ MySQL 连接成功" if store.ok() else f"❌ 连接失败: {store.last_error}")
EOF
```

### 步骤 2: 创建数据库
- [ ] aqquant 数据库已创建

```bash
# 创建数据库
mysql -h 127.0.0.1 -u root -p -e "CREATE DATABASE IF NOT EXISTS aqquant DEFAULT CHARACTER SET utf8mb4;"

# 验证
mysql -h 127.0.0.1 -u root -p -e "SHOW DATABASES;" | grep aqquant
```

### 步骤 3: 采集初始数据
- [ ] 申万行业数据已采集
- [ ] 热门题材数据已采集
- [ ] 涨停分析数据已采集

```bash
# 运行数据采集
python quick_fix.py

# 或手动采集
python << 'EOF'
from aqquant.industry.shenwan import (
    analyze_shenwan_top10,
    get_hot_themes_top3,
    analyze_limit_up_comprehensive,
)

result1 = analyze_shenwan_top10(force_refresh=True)
print(f"✅ 申万数据: {result1['meta'].get('db_save', {})}")

result2 = get_hot_themes_top3(force_refresh=True)
print(f"✅ 热门题材: 采集完成")

result3 = analyze_limit_up_comprehensive(force_refresh=True)
print(f"✅ 涨停分析: 采集完成")
EOF
```

### 步骤 4: 验证数据表
- [ ] shenwan_top10 表已创建并有数据
- [ ] shenwan_leaders 表已创建并有数据
- [ ] shenwan_details 表已创建并有数据

```bash
# 验证表结构
mysql -h 127.0.0.1 -u root -p aqquant -e "SHOW TABLES;"

# 验证数据
mysql -h 127.0.0.1 -u root -p aqquant -e "SELECT COUNT(*) FROM shenwan_top10;"
mysql -h 127.0.0.1 -u root -p aqquant -e "SELECT COUNT(*) FROM shenwan_leaders;"
mysql -h 127.0.0.1 -u root -p aqquant -e "SELECT COUNT(*) FROM shenwan_details;"
```

---

## 🌐 Web 应用检查

### 步骤 1: 启动 Web 应用
- [ ] Web 应用已启动
- [ ] 无启动错误

```bash
# 启动 Web 应用
cd aqquant/web
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload

# 预期输出
# Uvicorn running on http://0.0.0.0:8000
```

### 步骤 2: 验证 Web 应用
- [ ] 健康检查通过
- [ ] 主页可访问
- [ ] 行业详情页可访问

```bash
# 健康检查
curl http://localhost:8000/health

# 预期输出
# {"status":"ok","timestamp":"..."}

# 访问主页
open http://localhost:8000

# 或使用 curl
curl http://localhost:8000 | head -20
```

### 步骤 3: 检查页面内容
- [ ] 主页显示行业 Top10
- [ ] 主页显示热门题材
- [ ] 行业详情页显示成分股
- [ ] 所有数据正确显示

```bash
# 检查 API 响应
curl http://localhost:8000/api/industries | python -m json.tool

curl http://localhost:8000/api/hot-themes | python -m json.tool
```

---

## 🔌 API 服务检查

### 步骤 1: 启动 API 服务
- [ ] API 服务已启动
- [ ] 无启动错误

```bash
# 启动 API 服务
python -m aqquant.api.server --port 8080

# 预期输出
# Uvicorn running on http://0.0.0.0:8080
```

### 步骤 2: 验证 API 端点
- [ ] /health 端点正常
- [ ] /market/top300 端点正常
- [ ] /industry/shenwan_top10 端点正常
- [ ] /holdings 端点正常

```bash
# 健康检查
curl http://localhost:8080/health

# 获取行业数据
curl http://localhost:8080/industry/shenwan_top10

# 获取市场数据
curl http://localhost:8080/market/top300

# 持仓分析
curl -X POST http://localhost:8080/holdings \
  -H "Content-Type: application/json" \
  -d '{"positions": [{"代码": "000001", "数量": 100, "成本价": 10.5}]}'
```

### 步骤 3: 检查 API 文档
- [ ] Swagger 文档可访问
- [ ] 所有端点已列出

```bash
# 访问 API 文档
open http://localhost:8080/docs

# 或使用 curl
curl http://localhost:8080/openapi.json | python -m json.tool
```

---

## 🧪 功能测试

### 测试 1: 行业分析
- [ ] 可获取行业 Top10
- [ ] 行业评级正确
- [ ] 龙头股识别正确

```bash
python << 'EOF'
from aqquant.industry.shenwan import analyze_shenwan_top10

result = analyze_shenwan_top10(force_refresh=True)
industries = result["industries"]

print(f"✅ 行业数: {len(industries)}")
print(f"✅ 数据源: {result['meta']['source']}")
print(f"✅ 第一名: {industries.iloc[0]['行业']}")
EOF
```

### 测试 2: 热门题材
- [ ] 可获取热门题材 Top3
- [ ] 热度评分正确
- [ ] 成分数正确

```bash
python << 'EOF'
from aqquant.industry.shenwan import get_hot_themes_top3

result = get_hot_themes_top3(force_refresh=True)
top3 = result["top3"]

print(f"✅ 题材数: {len(top3)}")
print(f"✅ 第一名: {top3.iloc[0]['题材']}")
print(f"✅ 热度: {top3.iloc[0]['热度']:.2f}")
EOF
```

### 测试 3: 涨停分析
- [ ] 可获取涨停股
- [ ] 涨停原因正确
- [ ] 风险评估正确

```bash
python << 'EOF'
from aqquant.industry.shenwan import analyze_limit_up_comprehensive

result = analyze_limit_up_comprehensive(force_refresh=True)
limit_up = result["limit_up"]["stocks"]

print(f"✅ 涨停股数: {len(limit_up)}")
if not limit_up.empty:
    print(f"✅ 第一名: {limit_up.iloc[0]['名称']}")
    print(f"✅ 强度: {limit_up.iloc[0]['涨停强度']}")
EOF
```

### 测试 4: 综合分析
- [ ] 可获取综合分析结果
- [ ] 关联分析正确
- [ ] 建议生成正确

```bash
python << 'EOF'
from aqquant.integrated_analysis import comprehensive_market_analysis

result = comprehensive_market_analysis(force_refresh=True)

print(f"✅ 分析完成")
print(f"✅ 耗时: {result['meta']['duration']:.2f}秒")
print(f"✅ 建议数: {len(result['recommendations'])}")

for rec in result["recommendations"][:3]:
    print(f"   {rec}")
EOF
```

### 测试 5: 缓存机制
- [ ] 缓存正常工作
- [ ] 强制刷新有效

```bash
python << 'EOF'
from aqquant.industry.shenwan import analyze_shenwan_top10
import time

# 第一次调用（无缓存）
start = time.time()
result1 = analyze_shenwan_top10(force_refresh=True, ttl=300)
time1 = time.time() - start

# 第二次调用（有缓存）
start = time.time()
result2 = analyze_shenwan_top10(force_refresh=False, ttl=300)
time2 = time.time() - start

print(f"✅ 第一次耗时: {time1:.2f}秒 (无缓存)")
print(f"✅ 第二次耗时: {time2:.2f}秒 (有缓存)")
print(f"✅ 缓存加速: {time1/time2:.1f}倍")
EOF
```

---

## 📊 性能测试

### 测试 1: 响应时间
- [ ] 行业分析 < 5秒
- [ ] 题材分析 < 3秒
- [ ] 涨停分析 < 5秒
- [ ] 综合分析 < 15秒

```bash
python << 'EOF'
import time
from aqquant.industry.shenwan import (
    analyze_shenwan_top10,
    get_hot_themes_top3,
    analyze_limit_up_comprehensive,
)

tests = [
    ("行业分析", analyze_shenwan_top10),
    ("题材分析", get_hot_themes_top3),
    ("涨停分析", analyze_limit_up_comprehensive),
]

for name, func in tests:
    start = time.time()
    func(force_refresh=True)
    elapsed = time.time() - start
    status = "✅" if elapsed < 10 else "⚠️"
    print(f"{status} {name}: {elapsed:.2f}秒")
EOF
```

### 测试 2: 并发访问
- [ ] 支持多个并发请求
- [ ] 无数据竞争问题

```bash
# 使用 Apache Bench 进行并发测试
ab -n 100 -c 10 http://localhost:8000/health

# 预期：所有请求成功
```

### 测试 3: 数据库性能
- [ ] 查询响应快速
- [ ] 无死锁问题

```bash
python << 'EOF'
from aqquant.utils.db import get_store
import time

store = get_store()

# 测试查询性能
start = time.time()
df = store.load_df("shenwan_top10")
elapsed = time.time() - start

print(f"✅ 查询耗时: {elapsed*1000:.2f}ms")
print(f"✅ 数据行数: {len(df)}")
EOF
```

---

## 🔒 安全性检查

### 步骤 1: 环境变量
- [ ] 敏感信息已隐藏
- [ ] 密码未在代码中硬编码
- [ ] 环境变量已正确设置

```bash
# 检查环境变量
env | grep MYSQL

# 不应该显示密码在代码中
grep -r "password=" aqquant/ --include="*.py" | grep -v "environ" | wc -l
# 应该返回 0
```

### 步骤 2: SQL 注入防护
- [ ] 使用参数化查询
- [ ] 无字符串拼接 SQL

```bash
# 检查 SQL 注入风险
grep -r "execute.*f\"" aqquant/ --include="*.py" | wc -l
# 应该返回 0

grep -r "execute.*%" aqquant/ --include="*.py" | wc -l
# 应该返回 > 0（参数化查询）
```

### 步骤 3: 错误处理
- [ ] 错误信息不泄露敏感信息
- [ ] 异常已正确捕获

```bash
# 检查错误处理
grep -r "except:" aqquant/ --include="*.py" | wc -l
# 应该返回 0（应该指定异常类型）

grep -r "except Exception" aqquant/ --include="*.py" | wc -l
# 应该返回 > 0
```

### 步骤 4: CORS 配置
- [ ] CORS 已正确配置
- [ ] 不允许所有源（生产环境）

```bash
# 检查 CORS 配置
grep -r "allow_origins" aqquant/ --include="*.py"
# 应该看到 CORS 配置
```

---

## 📝 日志检查

### 步骤 1: 启用日志
- [ ] 日志已启用
- [ ] 日志级别正确

```bash
# 检查日志配置
grep -r "logging" aqquant/ --include="*.py" | head -5
```

### 步骤 2: 日志输出
- [ ] 日志文件已创建
- [ ] 日志内容正确

```bash
# 查看日志
tail -f web.log
tail -f api.log
```

---

## 🚀 部署验证

### 最终检查清单
- [ ] 所有依赖已安装
- [ ] MySQL 已配置并运行
- [ ] 初始数据已采集
- [ ] Web 应用已启动
- [ ] API 服务已启动
- [ ] 所有功能已测试
- [ ] 性能指标达标
- [ ] 安全性检查通过
- [ ] 日志正常输出
- [ ] 文档已完整

### 部署完成确认
```bash
# 运行最终检查
python << 'EOF'
import sys

checks = {
    "MySQL 连接": lambda: __import__("aqquant.utils.db", fromlist=["get_store"]).get_store().ok(),
    "Web 应用": lambda: __import__("aqquant.web.app", fromlist=["app"]).app is not None,
    "API 服务": lambda: __import__("aqquant.api.server", fromlist=["app"]).app is not None,
    "行业分析": lambda: callable(__import__("aqquant.industry.shenwan", fromlist=["analyze_shenwan_top10"]).analyze_shenwan_top10),
    "热门题材": lambda: callable(__import__("aqquant.industry.shenwan", fromlist=["get_hot_themes_top3"]).get_hot_themes_top3),
    "综合分析": lambda: callable(__import__("aqquant.integrated_analysis", fromlist=["comprehensive_market_analysis"]).comprehensive_market_analysis),
}

print("🔍 最终部署检查\n")
passed = 0
for name, check in checks.items():
    try:
        if check():
            print(f"✅ {name}")
            passed += 1
        else:
            print(f"❌ {name}")
    except Exception as e:
        print(f"❌ {name}: {e}")

print(f"\n✅ 通过: {passed}/{len(checks)}")
if passed == len(checks):
    print("\n🎉 部署完成！系统已就绪。")
    sys.exit(0)
else:
    print("\n⚠️  部分检查未通过，请检查错误。")
    sys.exit(1)
EOF
```

---

## 📞 部署后支持

### 常见问题
- 见 [IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md)

### 获取帮助
1. 查看相关文档
2. 运行 `quick_fix.py` 诊断
3. 检查日志文件
4. 提交 Issue

### 监控和维护
- 定期检查日志
- 监控数据库大小
- 检查缓存命中率
- 更新数据源

---

## ✅ 部署完成

当所有检查项都标记为完成时，AQQuant v1.0 部署完成！

**部署日期**: ________________  
**部署人员**: ________________  
**部署环境**: ________________  
**备注**: ________________

---

**祝部署顺利！** 🚀

