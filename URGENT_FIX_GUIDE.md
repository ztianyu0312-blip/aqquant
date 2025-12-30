# 🚨 紧急修复指南 - 页面打开报错

**问题**: 页面打开报错  
**原因**: Jinja2 模板中使用了不存在的过滤器  
**状态**: ✅ 已修复

---

## 🔧 快速修复

### 方法 1: 一键启动（推荐）

```bash
# 进入项目目录
cd /Users/zhangtianyu/lianghua

# 运行快速启动脚本
python FIX_AND_START.py
```

### 方法 2: 手动启动

```bash
# 1. 配置环境变量
export MYSQL_HOST=127.0.0.1
export MYSQL_USER=root
export MYSQL_PASSWORD=root
export MYSQL_DB=aqquant

# 2. 清理旧进程
pkill -f "uvicorn app:app"
pkill -f "aqquant.api.server"
sleep 2

# 3. 启动 Web 应用
cd aqquant/web
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload &

# 4. 启动 API 服务
cd ../..
python -m aqquant.api.server --port 8080 &

# 5. 访问应用
open http://localhost:8000
```

---

## ✅ 修复内容

### 问题 1: Jinja2 模板错误
**错误信息**: `No filter named 'string.startswith'`

**原因**: Jinja2 没有 `string.startswith` 过滤器

**修复**: 
- 文件: `aqquant/web/templates/index.html`
- 修改: 第 135 行
- 从: `{{ inflow|string.startswith('-') and 'text-green-500' or 'text-red-500' }}`
- 到: `{% if '-' in inflow|string %}text-green-500{% else %}text-red-500{% endif %}`

### 问题 2: 端口被占用
**错误信息**: `[Errno 48] Address already in use`

**原因**: 旧的 Python 进程仍在占用 8000 端口

**修复**: 
```bash
pkill -f "uvicorn app:app"
sleep 2
```

---

## 📊 验证修复

### 检查 Web 应用
```bash
curl http://localhost:8000/health
# 预期输出: {"status":"ok","timestamp":"..."}
```

### 检查 API 服务
```bash
curl http://localhost:8080/health
# 预期输出: {"status":"ok","version":"..."}
```

### 访问主页
```bash
open http://localhost:8000
# 或使用浏览器访问: http://localhost:8000
```

---

## 🎯 现在应该看到

✅ **Web 应用主页**
- 行业 Top10 表格
- 热门题材卡片
- 实时数据展示

✅ **API 文档**
- http://localhost:8080/docs
- 完整的 API 端点列表

✅ **数据库**
- MySQL 中有采集的数据
- 表结构已创建

---

## 📝 后续步骤

### 1. 验证数据
```bash
python << 'EOF'
import os
os.environ['MYSQL_HOST'] = '127.0.0.1'
os.environ['MYSQL_USER'] = 'root'
os.environ['MYSQL_PASSWORD'] = 'root'
os.environ['MYSQL_DB'] = 'aqquant'

from aqquant.utils.db import get_store
store = get_store()

for table in ["shenwan_top10", "shenwan_leaders", "shenwan_details"]:
    if store.has_table(table):
        df = store.load_df(table)
        print(f"✅ {table}: {len(df)} 行数据")
EOF
```

### 2. 查看日志
```bash
# Web 应用日志
tail -f aqquant/web/web.log

# API 服务日志
tail -f api.log
```

### 3. 停止服务
```bash
pkill -f "uvicorn app:app"
pkill -f "aqquant.api.server"
```

---

## 🆘 如果仍有问题

### 问题: 页面仍然报错
```bash
# 1. 检查模板文件
cat aqquant/web/templates/index.html | grep -n "startswith"
# 应该没有输出（已修复）

# 2. 重启 Web 应用
pkill -f "uvicorn app:app"
sleep 2
cd aqquant/web
python -m uvicorn app:app --port 8000 --reload
```

### 问题: 无法连接到 MySQL
```bash
# 1. 检查 MySQL 是否运行
mysql -h 127.0.0.1 -u root -p

# 2. 检查环境变量
echo $MYSQL_HOST
echo $MYSQL_USER
echo $MYSQL_DB
```

### 问题: 端口仍然被占用
```bash
# 1. 查看占用的进程
lsof -i :8000
lsof -i :8080

# 2. 强制杀死进程
kill -9 <PID>

# 3. 使用不同的端口
python -m uvicorn app:app --port 8001
```

---

## 📞 获取帮助

1. 查看完整文档: [README_SOLUTION.md](./README_SOLUTION.md)
2. 查看实施指南: [IMPLEMENTATION_GUIDE.md](./IMPLEMENTATION_GUIDE.md)
3. 查看快速索引: [QUICK_INDEX.md](./QUICK_INDEX.md)

---

**修复完成！** 🎉

现在应该可以正常访问应用了。

**下一步**: 打开浏览器访问 http://localhost:8000

