# AQQuant 快速索引 - 文档导航

**最后更新**: 2025-12-08  
**版本**: 1.0.0

---

## 🎯 我想要...

### 快速开始
- **5分钟快速启动** → [README_SOLUTION.md](./README_SOLUTION.md#-快速启动)
- **一键启动所有服务** → `bash start_all.sh`
- **快速诊断问题** → `python quick_fix.py`

### 解决问题
- **数据库没有数据** → [IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md#问题1️⃣-数据库里面还是没有各个模块的数据)
- **页面无法访问** → [IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md#问题2️⃣-页面现在无法访问)
- **了解模块完成度** → [PROJECT_STATUS_ANALYSIS.md](./PROJECT_STATUS_ANALYSIS.md#问题3️⃣-各个小模块的需求是否完成了)

### 了解项目
- **项目全面概览** → [FINAL_SOLUTION_SUMMARY.md](./FINAL_SOLUTION_SUMMARY.md)
- **项目状态分析** → [PROJECT_STATUS_ANALYSIS.md](./PROJECT_STATUS_ANALYSIS.md)
- **版本发布说明** → [VERSION_1_0_RELEASE.md](./VERSION_1_0_RELEASE.md)

### 部署和维护
- **部署前检查** → [DEPLOYMENT_CHECKLIST.md](./DEPLOYMENT_CHECKLIST.md)
- **逐步实施指南** → [IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md)
- **故障排除** → [README_SOLUTION.md](./README_SOLUTION.md#-故障排除)

### 使用功能
- **行业分析** → [aqquant/industry/docs/01_快速开始.md](./aqquant/industry/docs/01_快速开始.md)
- **API 参考** → [aqquant/industry/docs/03_API参考.md](./aqquant/industry/docs/03_API参考.md)
- **完整指南** → [aqquant/industry/docs/02_完整指南.md](./aqquant/industry/docs/02_完整指南.md)

---

## 📚 文档列表

### 核心文档
| 文档 | 说明 | 优先级 |
|------|------|--------|
| [README_SOLUTION.md](./README_SOLUTION.md) | 完整解决方案 | 🔴 必读 |
| [FINAL_SOLUTION_SUMMARY.md](./FINAL_SOLUTION_SUMMARY.md) | 最终解决方案总结 | 🔴 必读 |
| [IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md) | 实施指南 | 🔴 必读 |
| [DEPLOYMENT_CHECKLIST.md](./DEPLOYMENT_CHECKLIST.md) | 部署检查清单 | 🟠 重要 |
| [PROJECT_STATUS_ANALYSIS.md](./PROJECT_STATUS_ANALYSIS.md) | 项目状态分析 | 🟠 重要 |
| [VERSION_1_0_RELEASE.md](./VERSION_1_0_RELEASE.md) | 版本发布说明 | 🟠 重要 |

### 快速脚本
| 脚本 | 说明 | 用途 |
|------|------|------|
| [quick_fix.py](./quick_fix.py) | 快速修复脚本 | 诊断和修复问题 |
| [start_all.sh](./start_all.sh) | 启动脚本 | 一键启动所有服务 |

### 项目文档
| 文档 | 说明 | 位置 |
|------|------|------|
| 快速开始 | 5分钟上手 | `aqquant/industry/docs/01_快速开始.md` |
| 完整指南 | 详细功能说明 | `aqquant/industry/docs/02_完整指南.md` |
| API 参考 | API 接口文档 | `aqquant/industry/docs/03_API参考.md` |
| 功能增强 | 高级功能 | `aqquant/industry/docs/04_功能增强.md` |
| 项目总结 | 项目总结 | `aqquant/industry/docs/05_项目总结.md` |

---

## 🚀 常见任务

### 任务 1: 启动项目
```bash
# 方式1: 一键启动（推荐）
bash start_all.sh

# 方式2: 分步启动
export MYSQL_HOST=127.0.0.1
export MYSQL_USER=root
export MYSQL_PASSWORD=root
export MYSQL_DB=aqquant

python quick_fix.py  # 采集数据

cd aqquant/web
python -m uvicorn app:app --port 8000 --reload
```

### 任务 2: 验证功能
```bash
# 运行快速检查
python quick_fix.py

# 访问应用
open http://localhost:8000

# 查看 API 文档
open http://localhost:8080/docs
```

### 任务 3: 采集数据
```bash
python << 'EOF'
from aqquant.industry.shenwan import (
    analyze_shenwan_top10,
    get_hot_themes_top3,
    analyze_limit_up_comprehensive,
)

result1 = analyze_shenwan_top10(force_refresh=True)
result2 = get_hot_themes_top3(force_refresh=True)
result3 = analyze_limit_up_comprehensive(force_refresh=True)

print("✅ 数据采集完成")
EOF
```

### 任务 4: 获取分析结果
```python
from aqquant.integrated_analysis import comprehensive_market_analysis

result = comprehensive_market_analysis(force_refresh=True)

# 查看投资建议
for rec in result["recommendations"]:
    print(rec)
```

### 任务 5: 部署到生产
```bash
# 1. 检查部署清单
cat DEPLOYMENT_CHECKLIST.md

# 2. 运行部署检查
python << 'EOF'
# 见 DEPLOYMENT_CHECKLIST.md 中的最终检查
EOF

# 3. 启动服务
bash start_all.sh
```

---

## 🔍 问题快速查找

### 数据库问题
- **MySQL 连接失败** → [IMPLEMENTATION_GUIDE.md#步骤-11-配置-mysql-环境变量](./IMPLEMENTATION_GUIDE.md)
- **数据表不存在** → [IMPLEMENTATION_GUIDE.md#步骤-14-验证数据写入](./IMPLEMENTATION_GUIDE.md)
- **数据为空** → [README_SOLUTION.md#数据为空](./README_SOLUTION.md)

### Web 应用问题
- **页面无法访问** → [IMPLEMENTATION_GUIDE.md#问题2️⃣-页面现在无法访问](./IMPLEMENTATION_GUIDE.md)
- **端口被占用** → [IMPLEMENTATION_GUIDE.md#步骤-24-调试如果出现错误](./IMPLEMENTATION_GUIDE.md)
- **模板错误** → [README_SOLUTION.md#页面显示错误](./README_SOLUTION.md)

### API 问题
- **API 无法访问** → [DEPLOYMENT_CHECKLIST.md#步骤-1-启动-api-服务](./DEPLOYMENT_CHECKLIST.md)
- **API 返回错误** → [DEPLOYMENT_CHECKLIST.md#步骤-2-验证-api-端点](./DEPLOYMENT_CHECKLIST.md)
- **API 文档不显示** → [DEPLOYMENT_CHECKLIST.md#步骤-3-检查-api-文档](./DEPLOYMENT_CHECKLIST.md)

### 功能问题
- **数据采集失败** → [IMPLEMENTATION_GUIDE.md#步骤-13-运行数据采集](./IMPLEMENTATION_GUIDE.md)
- **缓存不工作** → [DEPLOYMENT_CHECKLIST.md#测试-5-缓存机制](./DEPLOYMENT_CHECKLIST.md)
- **性能不达标** → [DEPLOYMENT_CHECKLIST.md#-性能测试](./DEPLOYMENT_CHECKLIST.md)

---

## 📊 模块快速查找

### 行业分析模块
- **文件**: `aqquant/industry/shenwan.py`
- **主要函数**:
  - `analyze_shenwan_top10()` - 行业 Top10
  - `get_hot_themes_top3()` - 热门题材
  - `analyze_limit_up_comprehensive()` - 涨停分析
  - `analyze_longhu_board()` - 龙虎榜分析
- **文档**: [aqquant/industry/docs/](./aqquant/industry/docs/)

### Web 应用模块
- **文件**: `aqquant/web/app.py`
- **路由**:
  - `/` - 主页
  - `/api/industries` - 行业 API
  - `/api/hot-themes` - 题材 API
  - `/details/{industry_name}` - 详情页
- **文档**: [aqquant/web/](./aqquant/web/)

### API 服务模块
- **文件**: `aqquant/api/server.py`
- **端点**:
  - `/health` - 健康检查
  - `/market/top300` - 市场分析
  - `/industry/shenwan_top10` - 行业分析
  - `/holdings` - 持仓分析
- **文档**: [VERSION_1_0_RELEASE.md#3-api-服务模块](./VERSION_1_0_RELEASE.md)

### 数据库模块
- **文件**: `aqquant/utils/db.py`
- **主要类**: `MySQLStore`
- **主要方法**:
  - `get_store()` - 获取数据库连接
  - `save_df()` - 保存 DataFrame
  - `load_df()` - 加载 DataFrame
- **文档**: [VERSION_1_0_RELEASE.md#5-数据库模块](./VERSION_1_0_RELEASE.md)

### 综合分析模块
- **文件**: `aqquant/integrated_analysis.py`
- **主要函数**:
  - `comprehensive_market_analysis()` - 综合分析
  - `portfolio_industry_analysis()` - 持仓分析
- **文档**: [FINAL_SOLUTION_SUMMARY.md#-模块打通方案](./FINAL_SOLUTION_SUMMARY.md)

---

## 💡 最佳实践

### 1. 数据采集
```python
# 使用强制刷新获取最新数据
result = analyze_shenwan_top10(force_refresh=True, ttl=0)

# 使用缓存提高性能
result = analyze_shenwan_top10(force_refresh=False, ttl=300)
```

### 2. 错误处理
```python
result = analyze_shenwan_top10()
if result['meta']['errors']:
    print(f"警告: {result['meta']['errors']}")
```

### 3. 数据验证
```python
industries = result["industries"]
if industries is None or industries.empty:
    print("❌ 数据为空")
else:
    print(f"✅ 获得 {len(industries)} 条数据")
```

### 4. 性能优化
```python
# 使用缓存
result = analyze_shenwan_top10(ttl=300)  # 5分钟缓存

# 异步处理
import asyncio
asyncio.run(async_analysis())
```

### 5. 日志记录
```python
import logging
logger = logging.getLogger(__name__)
logger.info(f"分析完成: {result['meta']}")
```

---

## 🎯 学习路径

### 初级用户
1. 阅读 [README_SOLUTION.md](./README_SOLUTION.md)
2. 运行 `bash start_all.sh`
3. 访问 http://localhost:8000
4. 查看 [aqquant/industry/docs/01_快速开始.md](./aqquant/industry/docs/01_快速开始.md)

### 中级用户
1. 阅读 [IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md)
2. 学习各个模块的用法
3. 查看 [aqquant/industry/docs/02_完整指南.md](./aqquant/industry/docs/02_完整指南.md)
4. 运行示例代码

### 高级用户
1. 阅读 [FINAL_SOLUTION_SUMMARY.md](./FINAL_SOLUTION_SUMMARY.md)
2. 研究源代码
3. 查看 [aqquant/industry/docs/04_功能增强.md](./aqquant/industry/docs/04_功能增强.md)
4. 开发自定义功能

### 运维人员
1. 阅读 [DEPLOYMENT_CHECKLIST.md](./DEPLOYMENT_CHECKLIST.md)
2. 按清单逐项检查
3. 部署到生产环境
4. 监控和维护

---

## 📞 获取帮助

### 快速诊断
```bash
python quick_fix.py
```

### 查看日志
```bash
tail -f web.log
tail -f api.log
```

### 检查配置
```bash
echo $MYSQL_HOST
echo $MYSQL_USER
echo $MYSQL_DB
```

### 测试连接
```bash
mysql -h 127.0.0.1 -u root -p -e "SELECT 1;"
curl http://localhost:8000/health
curl http://localhost:8080/health
```

---

## 🔗 相关链接

- **项目主页**: [README.md](./README.md)
- **行业分析文档**: [aqquant/industry/docs/](./aqquant/industry/docs/)
- **Web 应用文档**: [aqquant/web/README.md](./aqquant/web/README.md)
- **API 服务文档**: [aqquant/api/](./aqquant/api/)

---

## ✅ 检查清单

### 首次使用
- [ ] 阅读 [README_SOLUTION.md](./README_SOLUTION.md)
- [ ] 运行 `python quick_fix.py`
- [ ] 启动 Web 应用
- [ ] 访问 http://localhost:8000
- [ ] 查看 API 文档

### 部署前
- [ ] 阅读 [DEPLOYMENT_CHECKLIST.md](./DEPLOYMENT_CHECKLIST.md)
- [ ] 完成所有检查项
- [ ] 运行最终验证
- [ ] 备份配置文件

### 生产环境
- [ ] 配置 MySQL 备份
- [ ] 设置日志轮转
- [ ] 配置监控告警
- [ ] 制定应急预案

---

**最后更新**: 2025-12-08  
**版本**: 1.0.0  
**状态**: ✅ 完成

**祝你使用愉快！** 🚀

