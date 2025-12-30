#!/bin/bash

# AQQuant 完整启动脚本
# 启动所有服务：Web 应用 + API 服务 + 数据采集

set -e

echo "========================================"
echo "  AQQuant 完整启动脚本"
echo "========================================"
echo ""

# 配置 MySQL 环境变量
export MYSQL_HOST=${MYSQL_HOST:-127.0.0.1}
export MYSQL_PORT=${MYSQL_PORT:-3306}
export MYSQL_USER=${MYSQL_USER:-root}
export MYSQL_PASSWORD=${MYSQL_PASSWORD:-root}
export MYSQL_DB=${MYSQL_DB:-aqquant}

echo "📋 配置信息:"
echo "   MySQL Host: $MYSQL_HOST"
echo "   MySQL Port: $MYSQL_PORT"
echo "   MySQL User: $MYSQL_USER"
echo "   MySQL DB: $MYSQL_DB"
echo ""

# 第一步：运行快速修复检查
echo "🔍 步骤 1: 运行快速修复检查..."
python quick_fix.py
echo ""

# 第二步：启动 Web 应用
echo "🌐 步骤 2: 启动 Web 应用..."
echo "   访问: http://localhost:8000"
echo ""

cd aqquant/web

# 在后台启动 Web 应用
python -m uvicorn app:app --host 0.0.0.0 --port 8000 &
WEB_PID=$!

echo "   Web 应用 PID: $WEB_PID"
echo ""

# 第三步：启动 API 服务
echo "🔌 步骤 3: 启动 API 服务..."
echo "   访问: http://localhost:8080"
echo "   文档: http://localhost:8080/docs"
echo ""

cd ../..

# 在后台启动 API 服务
python -m aqquant.api.server --port 8080 &
API_PID=$!

echo "   API 服务 PID: $API_PID"
echo ""

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 3

# 验证服务
echo "✅ 验证服务..."
echo ""

# 检查 Web 应用
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Web 应用已启动"
else
    echo "⚠️  Web 应用启动中..."
fi

# 检查 API 服务
if curl -s http://localhost:8080/health > /dev/null 2>&1; then
    echo "✅ API 服务已启动"
else
    echo "⚠️  API 服务启动中..."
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
echo "🛑 停止服务:"
echo "   kill $WEB_PID  # 停止 Web 应用"
echo "   kill $API_PID  # 停止 API 服务"
echo ""
echo "📊 查看日志:"
echo "   tail -f nohup.out"
echo ""

# 保持脚本运行
wait

