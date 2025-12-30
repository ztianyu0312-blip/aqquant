# 安装和运行指南

## 系统要求

- **Python**: 3.7 或更高版本
- **操作系统**: Windows, macOS, Linux
- **网络**: 需要稳定的网络连接

## 安装步骤

### 1️⃣ 检查Python版本

```bash
python --version
# 或
python3 --version
```

确保版本 >= 3.7

### 2️⃣ 克隆或下载项目

```bash
# 如果使用git
git clone <项目地址>
cd 项目目录

# 或直接下载解压
```

### 3️⃣ 创建虚拟环境（推荐）

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 4️⃣ 安装依赖

```bash
pip install -r requirements.txt
```

或单独安装：

```bash
pip install akshare pandas numpy schedule openpyxl
```

### 5️⃣ 验证安装

```bash
python -c "import akshare; print('✅ 安装成功')"
```

## 快速开始

### 方式1: 交互式菜单（推荐）

```bash
python quick_start.py
```

然后按照菜单提示选择功能。

### 方式2: 运行示例

```bash
python examples.py
```

### 方式3: Python交互式

```python
from quant_tool import QuantTool

tool = QuantTool()
tool.get_market_summary()
tool.get_top_inflow(10)
```

## 常见问题

### Q1: 导入错误 - ModuleNotFoundError

**问题**: `ModuleNotFoundError: No module named 'akshare'`

**解决**:
```bash
pip install akshare
```

### Q2: 网络错误

**问题**: 获取数据时超时或连接错误

**解决**:
- 检查网络连接
- 尝试更新akshare: `pip install --upgrade akshare`
- 检查akshare服务是否可用

### Q3: 数据为空

**问题**: 获取的数据为None或空

**解决**:
- 确保在交易时间内（周一-周五 9:30-15:00）
- 检查日期格式是否正确（YYYYMMDD）
- 尝试重新运行

### Q4: 导出失败

**问题**: `PermissionError: [Errno 13] Permission denied`

**解决**:
- 关闭已打开的CSV文件
- 确保有写入权限
- 检查文件路径是否正确

### Q5: 内存不足

**问题**: 获取数据时内存溢出

**解决**:
- 减少查询范围
- 关闭其他应用
- 分批处理数据

## 升级和更新

### 更新akshare库

```bash
pip install --upgrade akshare
```

### 更新所有依赖

```bash
pip install --upgrade -r requirements.txt
```

## 卸载

```bash
pip uninstall akshare pandas numpy schedule openpyxl
```

或删除虚拟环境：

```bash
# Windows
rmdir /s venv

# macOS/Linux
rm -rf venv
```

## 性能优化

### 1. 使用虚拟环境

```bash
python -m venv venv
source venv/bin/activate  # macOS/Linux
# 或
venv\Scripts\activate  # Windows
```

### 2. 减少导入时间

```python
# 只导入需要的模块
from quant_tool import QuantTool
# 而不是
# import *
```

### 3. 缓存数据

```python
tool = QuantTool()
tool.fetch_spot_data()  # 只获取一次

# 多次使用
top_inflow = tool.get_top_inflow(10)
top_outflow = tool.get_top_outflow(10)
```

## 代理设置（如需要）

如果在中国大陆使用，可能需要配置代理：

```python
import os
os.environ['HTTP_PROXY'] = 'http://proxy.example.com:8080'
os.environ['HTTPS_PROXY'] = 'http://proxy.example.com:8080'
```

## Docker 运行（可选）

### 创建 Dockerfile

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "quick_start.py"]
```

### 构建和运行

```bash
docker build -t quant-tool .
docker run -it quant-tool
```

## 故障排除

### 检查清单

- [ ] Python版本 >= 3.7
- [ ] 所有依赖已安装
- [ ] 网络连接正常
- [ ] 在交易时间内运行
- [ ] 没有防火墙阻止

### 调试模式

```python
import logging
logging.basicConfig(level=logging.DEBUG)

from quant_tool import QuantTool
tool = QuantTool()
tool.fetch_spot_data()
```

### 获取帮助

```python
from quant_tool import QuantTool
help(QuantTool)
help(QuantTool.filter_by_criteria)
```

## 配置文件

编辑 `config.py` 自定义设置：

```python
# 常用板块
SECTORS = {
    '电子': '电子',
    '医药': '医药生物',
    # 添加更多板块
}

# 显示设置
DISPLAY_SETTINGS = {
    'top_n': 10,
    'decimal_places': 2,
}
```

## 定时运行

### 使用 schedule 库

```python
import schedule
import time
from quant_tool import QuantTool

def job():
    tool = QuantTool()
    tool.get_market_summary()

schedule.every().day.at("09:30").do(job)

while True:
    schedule.run_pending()
    time.sleep(60)
```

### 使用系统任务计划

**Windows (Task Scheduler)**:
```
python C:\path\to\script.py
```

**Linux/macOS (crontab)**:
```bash
30 9 * * 1-5 /usr/bin/python3 /path/to/script.py
```

## 性能基准

| 操作 | 时间 | 内存 |
|------|------|------|
| 获取全市场数据 | 5-10秒 | 50MB |
| 分析处理 | 1-2秒 | 10MB |
| 导出CSV | <1秒 | 5MB |
| 总耗时 | ~10秒 | ~65MB |

## 最佳实践

### ✅ 推荐

```python
# 1. 使用虚拟环境
python -m venv venv
source venv/bin/activate

# 2. 一次获取，多次使用
tool = QuantTool()
tool.fetch_spot_data()
data1 = tool.get_top_inflow(10)
data2 = tool.get_top_outflow(10)

# 3. 错误处理
try:
    tool.get_market_summary()
except Exception as e:
    print(f"错误: {e}")

# 4. 定期更新库
pip install --upgrade akshare
```

### ❌ 不推荐

```python
# 1. 频繁创建新实例
tool1 = QuantTool()
tool1.get_top_inflow(10)
tool2 = QuantTool()
tool2.get_top_outflow(10)

# 2. 忽视错误
tool.get_market_summary()  # 无错误处理

# 3. 频繁调用API
for i in range(100):
    QuantTool().fetch_spot_data()  # 可能被限流
```

## 支持的操作系统

| 系统 | 支持 | 备注 |
|------|------|------|
| Windows 10/11 | ✅ | 推荐使用 |
| macOS 10.14+ | ✅ | 推荐使用 |
| Linux (Ubuntu 18.04+) | ✅ | 推荐使用 |
| 树莓派 | ⚠️ | 需要Python 3.7+ |

## 下一步

安装完成后：

1. 阅读 [README.md](README.md) 了解项目
2. 查看 [QUICK_REFERENCE.md](QUICK_REFERENCE.md) 快速参考
3. 运行 `python quick_start.py` 开始使用
4. 查看 [examples.py](examples.py) 学习示例

## 获取帮助

- 📖 查看文档: README.md, USAGE_GUIDE.md
- 💻 运行示例: `python examples.py`
- 🎯 交互式菜单: `python quick_start.py`
- 🔍 查看源码: quant_tool.py, advanced_analysis.py

---

**祝您安装顺利！** 🎉

如有问题，请查看常见问题部分或提交Issue。


