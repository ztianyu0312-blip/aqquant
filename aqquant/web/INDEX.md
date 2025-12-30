# 申万行业分析 Web 应用 - 完整索引

## 🚀 快速导航

### 🎯 我想要...

#### 快速开始（5 分钟）
→ [QUICKSTART.md](QUICKSTART.md)
- 安装依赖
- 启动应用
- 访问页面

#### 了解功能（15 分钟）
→ [README.md](README.md)
- 功能特性
- 页面说明
- API 接口
- 常见问题

#### 理解架构（30 分钟）
→ [STRUCTURE.md](STRUCTURE.md)
- 项目结构
- 文件说明
- 数据流向
- 技术点

#### 部署到服务器（1 小时）
→ [DEPLOYMENT.md](DEPLOYMENT.md)
- 本地开发
- Docker 部署
- 生产部署
- 故障排查

#### 了解项目概况（20 分钟）
→ [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)
- 项目概述
- 技术栈
- 工作流程
- 学习路径

#### 查看文件清单（10 分钟）
→ [FILES_MANIFEST.md](FILES_MANIFEST.md)
- 文件列表
- 文件说明
- 统计信息

#### 查看完成报告（15 分钟）
→ [COMPLETION_REPORT.md](COMPLETION_REPORT.md)
- 完成情况
- 功能清单
- 项目统计

---

## 📚 文档导航

### 用户文档

| 文档 | 用途 | 阅读时间 |
|------|------|---------|
| [QUICKSTART.md](QUICKSTART.md) | 5 分钟快速开始 | 5 分钟 |
| [README.md](README.md) | 完整功能说明 | 15 分钟 |

### 开发文档

| 文档 | 用途 | 阅读时间 |
|------|------|---------|
| [STRUCTURE.md](STRUCTURE.md) | 项目结构说明 | 30 分钟 |
| [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) | 项目总结 | 20 分钟 |

### 部署文档

| 文档 | 用途 | 阅读时间 |
|------|------|---------|
| [DEPLOYMENT.md](DEPLOYMENT.md) | 详细部署指南 | 1 小时 |

### 参考文档

| 文档 | 用途 | 阅读时间 |
|------|------|---------|
| [FILES_MANIFEST.md](FILES_MANIFEST.md) | 文件清单 | 10 分钟 |
| [COMPLETION_REPORT.md](COMPLETION_REPORT.md) | 完成报告 | 15 分钟 |
| [INDEX.md](INDEX.md) | 完整索引（本文） | 5 分钟 |

---

## 🗂️ 文件导航

### 核心应用文件

| 文件 | 说明 | 行数 |
|------|------|------|
| [app.py](app.py) | FastAPI 应用主文件 | ~250 |
| [run.py](run.py) | 启动脚本 | ~20 |
| [requirements.txt](requirements.txt) | Python 依赖 | ~10 |

### 模板文件

| 文件 | 说明 | 行数 |
|------|------|------|
| [templates/base.html](templates/base.html) | 基础模板 | ~200 |
| [templates/index.html](templates/index.html) | 首页 | ~300 |
| [templates/industry_detail.html](templates/industry_detail.html) | 详情页 | ~350 |

### 配置文件

| 文件 | 说明 | 行数 |
|------|------|------|
| [docker-compose.yml](docker-compose.yml) | Docker 编排 | ~30 |

---

## 🎯 功能导航

### 首页功能

| 功能 | 说明 | 位置 |
|------|------|------|
| 市场概览 | 4 个统计卡片 | 页面顶部 |
| 热门题材 Top3 | 3 个热门题材卡片 | 市场概览下方 |
| 行业 Top10 | 10 行行业数据表格 | 页面中部 |
| 龙头榜 | 2 列龙头股卡片 | 页面下部 |
| 使用说明 | 评级说明和热度说明 | 页面最下方 |

### 行业详情页功能

| 功能 | 说明 | 位置 |
|------|------|------|
| 关键指标 | 4 个指标卡片 | 页面顶部 |
| 成分股表格 | 完整的成分股列表 | 页面上部 |
| 龙头股分析 | 2 列龙头股详情 | 页面中部 |
| 涨停板分析 | 涨停股详情表格 | 页面中部 |
| 炸板风险 | 高风险股票列表 | 页面下部 |
| 投资建议 | 自动生成的建议 | 页面最下方 |

### API 功能

| API | 说明 | 参数 |
|-----|------|------|
| GET /api/industries | 获取行业数据 | 无 |
| GET /api/hot-themes | 获取热门题材 | 无 |
| GET /api/limit-up | 获取涨停分析 | industry (可选) |
| GET /health | 健康检查 | 无 |

---

## 💡 常见问题导航

### 安装和启动

**Q: 如何安装依赖？**
→ [QUICKSTART.md - 第 1 步](QUICKSTART.md#第-1-步安装依赖2-分钟)

**Q: 如何启动应用？**
→ [QUICKSTART.md - 第 2 步](QUICKSTART.md#第-2-步启动应用1-分钟)

**Q: 如何访问应用？**
→ [QUICKSTART.md - 第 3 步](QUICKSTART.md#第-3-步访问应用1-分钟)

### 功能使用

**Q: 各个页面有什么功能？**
→ [README.md - 页面说明](README.md#-页面说明)

**Q: 评级是什么意思？**
→ [README.md - 评级说明](README.md#-评级说明)

**Q: 热度评分怎么计算的？**
→ [README.md - 热度评分](README.md#热度评分)

**Q: 涨停强度怎么评估的？**
→ [README.md - 涨停强度评级](README.md#涨停强度评级)

### 开发和扩展

**Q: 项目结构是什么样的？**
→ [STRUCTURE.md - 项目结构](STRUCTURE.md#完整的目录树)

**Q: 如何添加新页面？**
→ [STRUCTURE.md - 扩展点](STRUCTURE.md#扩展点)

**Q: 如何修改样式？**
→ [QUICKSTART.md - 常见问题](QUICKSTART.md#q3-如何修改样式)

**Q: 数据流向是什么？**
→ [STRUCTURE.md - 数据流向](STRUCTURE.md#数据流向)

### 部署和运维

**Q: 如何部署到服务器？**
→ [DEPLOYMENT.md - 生产环境部署](DEPLOYMENT.md#生产环境部署)

**Q: 如何使用 Docker 部署？**
→ [DEPLOYMENT.md - Docker 部署](DEPLOYMENT.md#docker-部署)

**Q: 如何监控应用？**
→ [DEPLOYMENT.md - 监控和日志](DEPLOYMENT.md#监控和日志)

**Q: 应用出错怎么办？**
→ [DEPLOYMENT.md - 故障排查](DEPLOYMENT.md#故障排查)

---

## 🔍 按主题导航

### 技术栈

**FastAPI**
→ [README.md - 技术栈](README.md#-技术栈)
→ [PROJECT_SUMMARY.md - 技术栈](PROJECT_SUMMARY.md#-技术栈)

**Jinja2**
→ [STRUCTURE.md - Jinja2](STRUCTURE.md#jinja2)
→ [templates/base.html](templates/base.html)

**TailwindCSS**
→ [STRUCTURE.md - TailwindCSS](STRUCTURE.md#tailwindcss)
→ [templates/base.html](templates/base.html)

**Alpine.js**
→ [STRUCTURE.md - Alpine.js](STRUCTURE.md#alpinejs)
→ [templates/base.html](templates/base.html)

### 数据处理

**数据源**
→ [README.md - 数据来源](README.md#-数据来源)
→ [STRUCTURE.md - 数据源](STRUCTURE.md#数据源)

**数据转换**
→ [app.py - df_to_dict_list()](app.py)
→ [STRUCTURE.md - 数据处理](STRUCTURE.md#数据处理)

**缓存策略**
→ [README.md - 缓存策略](README.md#缓存策略)
→ [DEPLOYMENT.md - 缓存配置](DEPLOYMENT.md#1-缓存配置)

### 安全性

**XSS 防护**
→ [README.md - 安全性](README.md#-安全性)
→ [STRUCTURE.md - 安全考虑](STRUCTURE.md#安全考虑)

**CORS 配置**
→ [app.py](app.py)
→ [DEPLOYMENT.md - 安全加固](DEPLOYMENT.md#安全加固)

**敏感信息**
→ [DEPLOYMENT.md - 环境变量保护](DEPLOYMENT.md#3-环境变量保护)

### 性能优化

**前端优化**
→ [README.md - 性能优化](README.md#-性能优化)
→ [STRUCTURE.md - 前端优化](STRUCTURE.md#前端优化)

**后端优化**
→ [README.md - 性能优化](README.md#-性能优化)
→ [DEPLOYMENT.md - 性能优化](DEPLOYMENT.md#性能优化)

---

## 📊 按用户角色导航

### 👤 普通用户

**我想快速开始**
1. [QUICKSTART.md](QUICKSTART.md) - 5 分钟快速开始
2. 访问 http://localhost:8000
3. 浏览首页和行业详情页

**我想了解功能**
1. [README.md](README.md) - 完整功能说明
2. [README.md - 页面说明](README.md#-页面说明)
3. [README.md - 常见问题](README.md#-常见问题)

### 👨‍💻 开发者

**我想理解架构**
1. [STRUCTURE.md](STRUCTURE.md) - 项目结构
2. [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 项目总结
3. [app.py](app.py) - 代码实现

**我想添加新功能**
1. [STRUCTURE.md - 扩展点](STRUCTURE.md#扩展点)
2. [app.py](app.py) - 学习现有代码
3. 参考现有功能实现新功能

**我想修改样式**
1. [templates/base.html](templates/base.html) - 基础模板
2. [templates/index.html](templates/index.html) - 首页样式
3. [QUICKSTART.md - 修改样式](QUICKSTART.md#q3-如何修改样式)

### 🚀 运维人员

**我想部署应用**
1. [DEPLOYMENT.md - 本地开发](DEPLOYMENT.md#本地开发环境)
2. [DEPLOYMENT.md - Docker 部署](DEPLOYMENT.md#docker-部署)
3. [DEPLOYMENT.md - 生产部署](DEPLOYMENT.md#生产环境部署)

**我想监控应用**
1. [DEPLOYMENT.md - 监控和日志](DEPLOYMENT.md#监控和日志)
2. [DEPLOYMENT.md - 故障排查](DEPLOYMENT.md#故障排查)
3. [DEPLOYMENT.md - 性能优化](DEPLOYMENT.md#性能优化)

**我想备份数据**
1. [DEPLOYMENT.md - 备份和恢复](DEPLOYMENT.md#备份和恢复)
2. [DEPLOYMENT.md - 数据库备份](DEPLOYMENT.md#1-数据库备份)

### 📚 学习者

**我想学习 FastAPI**
1. [STRUCTURE.md - FastAPI](STRUCTURE.md#fastapi)
2. [app.py](app.py) - 代码实现
3. [PROJECT_SUMMARY.md - 工作流程](PROJECT_SUMMARY.md#-工作流程)

**我想学习 Jinja2**
1. [STRUCTURE.md - Jinja2](STRUCTURE.md#jinja2)
2. [templates/base.html](templates/base.html) - 基础模板
3. [templates/index.html](templates/index.html) - 实际应用

**我想学习 TailwindCSS**
1. [STRUCTURE.md - TailwindCSS](STRUCTURE.md#tailwindcss)
2. [templates/base.html](templates/base.html) - 样式实现
3. [README.md - UI/UX 特性](README.md#-uiux-特性)

---

## 🎓 学习路径

### 初级（1-2 小时）
1. ✅ [QUICKSTART.md](QUICKSTART.md) - 快速开始
2. ✅ [README.md](README.md) - 功能说明
3. ✅ 启动应用并浏览页面

### 中级（3-5 小时）
1. ✅ [STRUCTURE.md](STRUCTURE.md) - 项目结构
2. ✅ [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 项目总结
3. ✅ 阅读源代码（app.py、模板）
4. ✅ 尝试修改样式

### 高级（6-10 小时）
1. ✅ [DEPLOYMENT.md](DEPLOYMENT.md) - 部署指南
2. ✅ 部署到本地 Docker
3. ✅ 部署到服务器
4. ✅ 添加新功能

### 专家（10+ 小时）
1. ✅ 深入研究源代码
2. ✅ 优化性能
3. ✅ 添加高级功能
4. ✅ 贡献代码

---

## 🔗 相关链接

### 官方文档
- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [Jinja2 文档](https://jinja.palletsprojects.com/)
- [TailwindCSS 文档](https://tailwindcss.com/)
- [Alpine.js 文档](https://alpinejs.dev/)

### 依赖库
- [Pandas 文档](https://pandas.pydata.org/)
- [NumPy 文档](https://numpy.org/)
- [akshare 文档](https://akshare.akfamily.xyz/)

### 工具
- [Docker 文档](https://docs.docker.com/)
- [Nginx 文档](https://nginx.org/en/docs/)
- [Gunicorn 文档](https://gunicorn.org/)

---

## 📞 获取帮助

### 查看文档
1. 查看相关文档（README.md、QUICKSTART.md 等）
2. 使用本索引快速定位
3. 查看代码注释

### 常见问题
- [README.md - 常见问题](README.md#-常见问题)
- [QUICKSTART.md - 常见问题](QUICKSTART.md#常见问题)
- [DEPLOYMENT.md - 故障排查](DEPLOYMENT.md#故障排查)

### 联系方式
- 📧 邮件：support@example.com
- 💬 讨论：GitHub Discussions
- 🐛 Bug：GitHub Issues

---

## 📋 文档速查表

### 我想要... → 查看...

| 需求 | 文档 | 章节 |
|------|------|------|
| 快速开始 | QUICKSTART.md | 全文 |
| 功能说明 | README.md | 功能特性、页面说明 |
| 项目结构 | STRUCTURE.md | 项目结构、文件说明 |
| 部署指南 | DEPLOYMENT.md | 全文 |
| API 文档 | README.md | API 接口 |
| 常见问题 | README.md / QUICKSTART.md | 常见问题 |
| 故障排查 | DEPLOYMENT.md | 故障排查 |
| 文件清单 | FILES_MANIFEST.md | 全文 |
| 项目统计 | COMPLETION_REPORT.md | 项目统计 |
| 学习路径 | PROJECT_SUMMARY.md | 学习路径 |

---

## 🎯 快速链接

### 最常用的 5 个文档
1. [QUICKSTART.md](QUICKSTART.md) - 快速开始
2. [README.md](README.md) - 完整说明
3. [STRUCTURE.md](STRUCTURE.md) - 项目结构
4. [DEPLOYMENT.md](DEPLOYMENT.md) - 部署指南
5. [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - 项目总结

### 最常用的 3 个文件
1. [app.py](app.py) - 应用代码
2. [templates/index.html](templates/index.html) - 首页
3. [docker-compose.yml](docker-compose.yml) - Docker 配置

---

## 📊 文档统计

| 指标 | 数值 |
|------|------|
| 总文档数 | 7 个 |
| 总行数 | ~2300 |
| 平均文档大小 | ~330 行 |
| 最大文档 | DEPLOYMENT.md (~500 行) |
| 最小文档 | FILES_MANIFEST.md (~200 行) |

---

## ✅ 检查清单

### 文档完整性
- [x] QUICKSTART.md - 快速开始
- [x] README.md - 完整文档
- [x] STRUCTURE.md - 结构说明
- [x] DEPLOYMENT.md - 部署指南
- [x] PROJECT_SUMMARY.md - 项目总结
- [x] FILES_MANIFEST.md - 文件清单
- [x] COMPLETION_REPORT.md - 完成报告
- [x] INDEX.md - 完整索引

### 功能完整性
- [x] 行业 Top10 分析
- [x] 热门题材识别
- [x] 龙头股分析
- [x] 涨停板分析
- [x] 炸板风险检测
- [x] API 接口
- [x] 深色模式
- [x] 响应式设计

---

**最后更新**：2024-01-15
**版本**：1.0.0

祝你使用愉快！🚀

