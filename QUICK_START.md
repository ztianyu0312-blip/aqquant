# 标签检索修复 - 快速启动指南

## 🚀 立即开始

### 1. 重启服务
```bash
# 如果使用 systemd
sudo systemctl restart aqquant-web

# 或者直接运行
cd /Users/zhangtianyu/lianghua
python -m aqquant.web.app
```

### 2. 验证功能
```bash
# 测试热门标签
curl http://localhost:8000/tags

# 测试搜索
curl "http://localhost:8000/tags?q=海峡"
```

---

## 📋 初始化数据（推荐）

首次使用或每日更新时运行：

```python
from aqquant.tags.indexer import build_tag_index, save_today_snapshots

# 构建并保存标签索引
print("正在构建标签索引...")
res = build_tag_index(force_refresh=True)
print(f"✓ 构建完成：{res['meta']}")

# 保存到数据库
print("正在保存到数据库...")
result = save_today_snapshots(res)
print(f"✓ 保存完成：{result}")
```

或使用命令行：
```bash
python -c "
from aqquant.tags.indexer import build_tag_index, save_today_snapshots
res = build_tag_index(force_refresh=True)
save_today_snapshots(res)
print('✓ 标签索引初始化完成')
"
```

---

## ⏰ 设置定时任务（推荐）

创建文件 `scripts/update_tags.py`：

```python
#!/usr/bin/env python
"""每日更新标签索引"""
import sys
from datetime import datetime
from aqquant.tags.indexer import build_tag_index, save_today_snapshots

def main():
    try:
        print(f"[{datetime.now()}] 开始更新标签索引...")
        
        # 构建索引
        res = build_tag_index(force_refresh=True)
        meta = res.get('meta', {})
        print(f"✓ 构建完成：{meta.get('tags', 0)} 个标签，{meta.get('relations', 0)} 条关系")
        
        # 保存到数据库
        result = save_today_snapshots(res)
        if result.get('ok_stock_tags') and result.get('ok_tag_summary'):
            print("✓ 保存到数据库成功")
            return 0
        else:
            print(f"⚠ 保存失败：{result.get('last_error')}")
            return 1
    
    except Exception as e:
        print(f"✗ 错误：{e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
```

添加到 crontab（每天 9:35 执行）：
```bash
# 编辑 crontab
crontab -e

# 添加以下行
35 9 * * 1-5 cd /Users/zhangtianyu/lianghua && /usr/bin/python scripts/update_tags.py >> /tmp/update_tags.log 2>&1
```

---

## 🔍 使用示例

### 1. 搜索单个标签
```bash
curl "http://localhost:8000/tags?q=海峡"
```

### 2. 搜索多个标签（AND - 同时拥有）
```bash
curl "http://localhost:8000/tags?q=海峡+航天&op=AND"
```

### 3. 搜索多个标签（OR - 任意一个）
```bash
curl "http://localhost:8000/tags?q=海峡+航天&op=OR"
```

### 4. 限制返回数量
```bash
curl "http://localhost:8000/tags?q=海峡&limit=50"
```

---

## 📊 性能监控

### 检查数据来源
访问页面后，查看返回的 `meta` 信息：
- `source: "db"` - 来自数据库（快）
- `source: "fallback"` - 来自临时索引（稍慢）

### 监控 Fallback 频率
如果频繁使用 fallback，说明：
1. 数据库未初始化 → 运行初始化脚本
2. 数据库连接失败 → 检查 MySQL 状态
3. 表为空 → 运行定时任务

---

## 🛠️ 故障排查

### 问题1：热门标签为空
**原因**：数据库未初始化

**解决**：
```python
from aqquant.tags.indexer import build_tag_index, save_today_snapshots
res = build_tag_index(force_refresh=True)
save_today_snapshots(res)
```

### 问题2：搜索很慢
**原因**：使用临时索引（首次构建需要时间）

**解决**：
1. 等待首次构建完成（5-30秒）
2. 运行初始化脚本保存到数据库
3. 之后会从数据库读取（快）

### 问题3：搜索无结果
**原因**：
1. 标签名称不匹配
2. AND 逻辑太严格

**解决**：
1. 检查标签名称是否正确
2. 尝试使用 OR 逻辑
3. 查看热门标签列表，确认可用标签

### 问题4：数据库连接失败
**检查**：
```bash
# 检查 MySQL 状态
sudo systemctl status mysql

# 检查连接配置
python -c "from aqquant.utils.db import get_store; print(get_store().ok())"
```

---

## 📈 数据库优化（可选）

### 添加索引
```sql
-- 连接到 MySQL
mysql -u your_user -p your_database

-- 添加索引
CREATE INDEX idx_tag ON stock_tags_today(标签);
CREATE INDEX idx_code_tag ON stock_tags_today(代码, 标签);
CREATE INDEX idx_tag_score ON tag_summary_today(热度评分 DESC, 主力净流入 DESC);
```

### 查看表状态
```sql
-- 查看记录数
SELECT COUNT(*) FROM stock_tags_today;
SELECT COUNT(*) FROM tag_summary_today;

-- 查看最新更新时间
SELECT MAX(更新时间) FROM stock_tags_today;
```

---

## ✅ 验证清单

- [ ] 服务已重启
- [ ] 访问 `/tags` 可以看到热门标签
- [ ] 搜索 "海峡" 返回结果
- [ ] 搜索速度 < 100ms（数据库模式）
- [ ] 停止 MySQL 后仍能搜索（fallback 模式）
- [ ] AND/OR 逻辑正确
- [ ] 已设置定时任务（可选）
- [ ] 已添加数据库索引（可选）

---

## 📞 需要帮助？

如有问题，请检查：
1. 错误日志：`/tmp/update_tags.log`
2. 服务日志：`journalctl -u aqquant-web -f`
3. 数据库状态：`systemctl status mysql`

或查看详细文档：
- `SUMMARY.md` - 完整总结
- `TAG_SEARCH_FIXES.md` - 详细分析
- `CODE_CHANGES_DETAIL.md` - 代码对比

---

**修复完成！祝使用愉快！** 🎉



