#!/bin/bash

# AQQuant 快速启动脚本 - 一键启动所有服务

echo "========================================"
echo "  🚀 AQQuant 快速启动"
echo "========================================"
echo ""

# 配置 MySQL 环境变量
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3306
export MYSQL_USER=root
export MYSQL_PASSWORD=root
export MYSQL_DB=aqquant

echo "✅ 步骤 1: 配置 MySQL 环境变量"
echo "   主机: $MYSQL_HOST"
echo "   用户: $MYSQL_USER"
echo "   数据库: $MYSQL_DB"
echo ""

# 清理旧进程
echo "✅ 步骤 2: 清理旧进程"
pkill -f "uvicorn app:app" 2>/dev/null
pkill -f "aqquant.api.server" 2>/dev/null
sleep 2
echo "   旧进程已清理"
echo ""

# 启动 Web 应用
echo "✅ 步骤 3: 启动 Web 应用"
cd aqquant/web
nohup python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload > web.log 2>&1 &
WEB_PID=$!
sleep 3
echo "   Web 应用 PID: $WEB_PID"
echo "   📍 访问地址: http://localhost:8000"
echo ""

# 启动 API 服务
echo "✅ 步骤 4: 启动 API 服务"
cd ../..
nohup python -m aqquant.api.server --port 8080 > api.log 2>&1 &
API_PID=$!
sleep 2
echo "   API 服务 PID: $API_PID"
echo "   📍 访问地址: http://localhost:8080/docs"
echo ""

# 验证服务
echo "✅ 步骤 5: 验证服务"
echo ""

# 检查 Web 应用
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "   ✅ Web 应用已启动"
else
    echo "   ⚠️  Web 应用启动中..."
fi

# 检查 API 服务
if curl -s http://localhost:8080/health > /dev/null 2>&1; then
    echo "   ✅ API 服务已启动"
else
    echo "   ⚠️  API 服务启动中..."
fi

echo ""
echo "========================================"
echo "  🎉 所有服务已启动！"
echo "========================================"
echo ""
echo "📍 访问地址:"
echo "   Web 应用: http://localhost:8000"
echo "   API 服务: http://localhost:8080"
echo "   API 文档: http://localhost:8080/docs"
echo ""
echo "📊 查看日志:"
echo "   Web 日志: tail -f aqquant/web/web.log"
echo "   API 日志: tail -f api.log"
echo ""
echo "🛑 停止服务:"
echo "   kill $WEB_PID  # 停止 Web 应用"
echo "   kill $API_PID  # 停止 API 服务"
echo ""
echo "✅ 现在可以打开浏览器访问 http://localhost:8000"
echo ""

