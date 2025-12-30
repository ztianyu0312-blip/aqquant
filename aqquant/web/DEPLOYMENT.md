# 部署指南

## 本地开发环境

### 1. 环境准备

```bash
# 克隆项目
git clone <repository-url>
cd aqquant

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
pip install -r aqquant/web/requirements.txt
```

### 2. 启动应用

```bash
# 方式一：使用启动脚本
python aqquant/web/run.py

# 方式二：直接使用 uvicorn
cd aqquant/web
uvicorn app:app --reload --host 0.0.0.0 --port 8000

# 方式三：使用 FastAPI CLI
fastapi run app.py
```

### 3. 访问应用

打开浏览器访问：http://localhost:8000

## Docker 部署

### 1. 构建镜像

```bash
# 进入 web 目录
cd aqquant/web

# 构建镜像
docker build -t aqquant-web:latest .
```

### 2. 运行容器

```bash
# 方式一：单独运行
docker run -p 8000:8000 \
  -e MYSQL_HOST=mysql \
  -e MYSQL_USER=root \
  -e MYSQL_PASSWORD=password \
  aqquant-web:latest

# 方式二：使用 docker-compose
docker-compose up -d
```

### 3. 查看日志

```bash
docker logs -f <container-id>
```

## 生产环境部署

### 1. 使用 Gunicorn + Nginx

```bash
# 安装 Gunicorn
pip install gunicorn

# 启动应用
gunicorn -w 4 -b 0.0.0.0:8000 --timeout 120 aqquant.web.app:app
```

### 2. Nginx 配置

```nginx
upstream aqquant_app {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your-domain.com;

    client_max_body_size 10M;

    location / {
        proxy_pass http://aqquant_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
    }

    location /static/ {
        alias /app/aqquant/web/static/;
        expires 30d;
    }
}
```

### 3. Systemd 服务配置

创建 `/etc/systemd/system/aqquant-web.service`：

```ini
[Unit]
Description=AQQuant Web Application
After=network.target

[Service]
Type=notify
User=www-data
WorkingDirectory=/opt/aqquant
Environment="PATH=/opt/aqquant/venv/bin"
ExecStart=/opt/aqquant/venv/bin/gunicorn \
    -w 4 \
    -b 127.0.0.1:8000 \
    --timeout 120 \
    --access-logfile /var/log/aqquant/access.log \
    --error-logfile /var/log/aqquant/error.log \
    aqquant.web.app:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable aqquant-web
sudo systemctl start aqquant-web
sudo systemctl status aqquant-web
```

## 数据库初始化

### 1. MySQL 初始化

```bash
# 创建数据库
mysql -u root -p -e "CREATE DATABASE aqquant DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;"

# 创建用户
mysql -u root -p -e "CREATE USER 'aqquant'@'localhost' IDENTIFIED BY 'password';"
mysql -u root -p -e "GRANT ALL PRIVILEGES ON aqquant.* TO 'aqquant'@'localhost';"
mysql -u root -p -e "FLUSH PRIVILEGES;"
```

### 2. 初始化表结构

应用会自动创建所需的表，首次运行时会执行初始化。

## 监控和日志

### 1. 应用日志

```bash
# 查看实时日志
tail -f /var/log/aqquant/app.log

# 查看错误日志
tail -f /var/log/aqquant/error.log
```

### 2. 性能监控

```bash
# 使用 htop 监控进程
htop -p $(pgrep -f gunicorn)

# 使用 curl 检查健康状态
curl http://localhost:8000/health
```

### 3. 日志轮转

创建 `/etc/logrotate.d/aqquant`：

```
/var/log/aqquant/*.log {
    daily
    rotate 7
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    sharedscripts
    postrotate
        systemctl reload aqquant-web > /dev/null 2>&1 || true
    endscript
}
```

## 性能优化

### 1. 缓存配置

```python
# 在 app.py 中配置 Redis 缓存
from redis import Redis

redis_client = Redis(host='localhost', port=6379, db=0)
```

### 2. 数据库优化

```sql
-- 创建索引
CREATE INDEX idx_industry ON shenwan_top10(行业);
CREATE INDEX idx_timestamp ON shenwan_top10(timestamp);
```

### 3. 静态文件优化

```nginx
# 在 Nginx 配置中启用 gzip
gzip on;
gzip_types text/plain text/css text/javascript application/json;
gzip_min_length 1000;
```

## 故障排查

### 问题 1：应用无法启动

```bash
# 检查端口是否被占用
lsof -i :8000

# 检查依赖是否安装完整
pip list | grep fastapi

# 检查 Python 版本
python --version  # 需要 3.8+
```

### 问题 2：数据库连接失败

```bash
# 检查 MySQL 服务
sudo systemctl status mysql

# 测试连接
mysql -h localhost -u root -p -e "SELECT 1;"
```

### 问题 3：页面加载缓慢

```bash
# 检查网络连接
ping api.akshare.com

# 检查数据源可用性
curl -I https://api.akshare.com/

# 增加缓存 TTL
# 在 app.py 中修改 ttl 参数
```

## 备份和恢复

### 1. 数据库备份

```bash
# 备份数据库
mysqldump -u root -p aqquant > aqquant_backup.sql

# 定时备份（cron）
0 2 * * * mysqldump -u root -p aqquant > /backup/aqquant_$(date +\%Y\%m\%d).sql
```

### 2. 数据库恢复

```bash
# 恢复数据库
mysql -u root -p aqquant < aqquant_backup.sql
```

## 安全加固

### 1. 防火墙配置

```bash
# 只允许特定 IP 访问
sudo ufw allow from 192.168.1.0/24 to any port 8000

# 或使用 iptables
sudo iptables -A INPUT -p tcp --dport 8000 -j ACCEPT
```

### 2. SSL/TLS 配置

```bash
# 使用 Let's Encrypt 获取免费证书
sudo certbot certonly --standalone -d your-domain.com

# 在 Nginx 中配置 HTTPS
listen 443 ssl;
ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
```

### 3. 环境变量保护

```bash
# 不要在代码中硬编码敏感信息
# 使用 .env 文件（不要提交到版本控制）
# 或使用环境变量

# 检查 .env 文件权限
chmod 600 .env
```

## 更新和维护

### 1. 应用更新

```bash
# 拉取最新代码
git pull origin main

# 安装新依赖
pip install -r requirements.txt -U

# 重启应用
sudo systemctl restart aqquant-web
```

### 2. 依赖更新

```bash
# 检查过期的依赖
pip list --outdated

# 更新所有依赖
pip install -U -r requirements.txt
```

### 3. 数据库迁移

```bash
# 备份现有数据
mysqldump -u root -p aqquant > backup_before_migration.sql

# 执行迁移脚本
python scripts/migrate.py

# 验证迁移结果
mysql -u root -p aqquant -e "SHOW TABLES;"
```

## 监控告警

### 1. 使用 Prometheus 监控

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'aqquant'
    static_configs:
      - targets: ['localhost:8000']
```

### 2. 使用 Grafana 可视化

- 导入 Prometheus 数据源
- 创建仪表板
- 设置告警规则

## 容量规划

### 推荐配置

| 并发用户 | CPU | 内存 | 存储 |
|---------|-----|------|------|
| 10-50 | 2核 | 2GB | 10GB |
| 50-200 | 4核 | 4GB | 20GB |
| 200-1000 | 8核 | 8GB | 50GB |
| 1000+ | 16核+ | 16GB+ | 100GB+ |

### 扩展建议

1. **水平扩展**：使用负载均衡器（如 HAProxy）
2. **垂直扩展**：增加服务器资源
3. **缓存层**：使用 Redis 缓存热数据
4. **数据库优化**：使用读写分离、分片等

---

**最后更新**：2024-01-15

