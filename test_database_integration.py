#!/usr/bin/env python3
"""
数据库集成测试脚本
测试数据库 → API → Web 的完整数据流
"""

import sys
import time
import pandas as pd
from datetime import datetime


def print_section(title):
    """打印章节标题"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_step(step_num, title):
    """打印步骤"""
    print(f"\n[步骤 {step_num}] {title}")
    print("-" * 70)


def test_database_connection():
    """测试 1: 数据库连接"""
    print_step(1, "测试数据库连接")
    
    try:
        from aqquant.utils.db import get_store
        
        store = get_store()
        
        if not store.ok():
            print(f"❌ 连接失败: {store.last_error}")
            return False
        
        print("✅ 数据库连接成功")
        print(f"   主机: {store.cfg.get('host')}")
        print(f"   端口: {store.cfg.get('port')}")
        print(f"   用户: {store.cfg.get('user')}")
        print(f"   数据库: {store.cfg.get('database')}")
        
        return True
    
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_create_sample_data():
    """测试 2: 创建示例数据"""
    print_step(2, "创建示例数据并保存到数据库")
    
    try:
        from aqquant.utils.db import get_store
        
        store = get_store()
        if not store.ok():
            print("❌ 数据库未连接")
            return False
        
        # 创建示例数据
        data = {
            "行业": ["房地产", "银行", "电气设备", "电子", "计算机"],
            "平均涨跌幅": [2.5, 1.8, 3.2, 2.1, 1.5],
            "上涨家数": [45, 32, 28, 52, 38],
            "下跌家数": [5, 8, 6, 4, 7],
            "涨停家数": [3, 1, 2, 4, 2],
            "跌停家数": [0, 0, 1, 0, 1],
            "净流入": [1.5e8, 2.3e8, 1.8e8, 3.2e8, 1.2e8],
            "热度评分": [8.5, 7.2, 8.1, 8.9, 7.5],
        }
        df = pd.DataFrame(data)
        
        print(f"创建示例数据: {len(df)} 行")
        print(df)
        
        # 保存到数据库
        success = store.save_df("shenwan_top10", df, mode="replace")
        
        if not success:
            print(f"❌ 保存失败: {store.last_error}")
            return False
        
        print("✅ 数据已保存到 shenwan_top10 表")
        
        return True
    
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_read_from_database():
    """测试 3: 从数据库读取数据"""
    print_step(3, "从数据库读取数据")
    
    try:
        from aqquant.utils.db import get_store
        
        store = get_store()
        if not store.ok():
            print("❌ 数据库未连接")
            return False
        
        # 检查表是否存在
        if not store.has_table("shenwan_top10"):
            print("❌ 表 shenwan_top10 不存在")
            return False
        
        print("✅ 表 shenwan_top10 存在")
        
        # 读取数据
        df = store.load_df("shenwan_top10")
        
        if df.empty:
            print("❌ 表为空")
            return False
        
        print(f"✅ 读取成功: {len(df)} 行")
        print(df)
        
        return True
    
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_api_layer():
    """测试 4: API 层数据转换"""
    print_step(4, "测试 API 层数据转换")
    
    try:
        from aqquant.utils.db import get_store
        import json
        
        store = get_store()
        if not store.ok():
            print("❌ 数据库未连接")
            return False
        
        # 读取数据
        df = store.load_df("shenwan_top10")
        
        if df.empty:
            print("❌ 表为空")
            return False
        
        # 转换为 JSON 格式
        data = df.to_dict(orient="records")
        
        print(f"✅ 转换成功: {len(data)} 条记录")
        print("JSON 格式:")
        print(json.dumps(data, indent=2, ensure_ascii=False))
        
        return True
    
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_web_layer():
    """测试 5: Web 层数据格式化"""
    print_step(5, "测试 Web 层数据格式化")
    
    try:
        from aqquant.utils.db import get_store
        from aqquant.web.app import df_to_dict_list
        
        store = get_store()
        if not store.ok():
            print("❌ 数据库未连接")
            return False
        
        # 读取数据
        df = store.load_df("shenwan_top10")
        
        if df.empty:
            print("❌ 表为空")
            return False
        
        # 使用 Web 层的格式化函数
        result = df_to_dict_list(df)
        
        print(f"✅ 格式化成功: {len(result)} 条记录")
        for i, item in enumerate(result[:2]):
            print(f"\n记录 {i+1}:")
            for key, value in item.items():
                print(f"  {key}: {value}")
        
        return True
    
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_html_rendering():
    """测试 6: HTML 页面渲染"""
    print_step(6, "测试 HTML 页面渲染")
    
    try:
        from aqquant.utils.db import get_store
        from aqquant.web.app import df_to_dict_list
        from jinja2 import Environment, FileSystemLoader
        import os
        
        store = get_store()
        if not store.ok():
            print("❌ 数据库未连接")
            return False
        
        # 读取数据
        df = store.load_df("shenwan_top10")
        
        if df.empty:
            print("❌ 表为空")
            return False
        
        # 格式化数据
        industries = df_to_dict_list(df)
        
        # 创建简单的 HTML
        html = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>申万行业分析</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        table { border-collapse: collapse; width: 100%; }
        th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
        th { background-color: #4CAF50; color: white; }
    </style>
</head>
<body>
    <h1>申万行业 Top10</h1>
    <table>
        <thead>
            <tr>
                <th>行业</th>
                <th>平均涨跌幅</th>
                <th>净流入</th>
                <th>热度评分</th>
            </tr>
        </thead>
        <tbody>
"""
        
        for industry in industries:
            html += f"""
            <tr>
                <td>{industry.get('行业', '-')}</td>
                <td>{industry.get('平均涨跌幅', '-')}</td>
                <td>{industry.get('净流入', '-')}</td>
                <td>{industry.get('热度评分', '-')}</td>
            </tr>
"""
        
        html += """
        </tbody>
    </table>
</body>
</html>
"""
        
        # 保存 HTML
        output_file = "test_output.html"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html)
        
        print(f"✅ HTML 页面已生成")
        print(f"   文件: {output_file}")
        print(f"   大小: {len(html)} 字节")
        
        return True
    
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_complete_flow():
    """测试 7: 完整数据流"""
    print_step(7, "测试完整数据流")
    
    try:
        from aqquant.utils.db import get_store
        from aqquant.web.app import df_to_dict_list
        
        store = get_store()
        if not store.ok():
            print("❌ 数据库未连接")
            return False
        
        # 流程 1: 从数据库读取
        print("\n流程 1: 从数据库读取数据")
        df = store.load_df("shenwan_top10")
        print(f"  ✅ 读取 {len(df)} 行")
        
        # 流程 2: 格式化数据
        print("\n流程 2: 格式化数据")
        industries = df_to_dict_list(df)
        print(f"  ✅ 格式化 {len(industries)} 条记录")
        
        # 流程 3: 转换为 JSON
        print("\n流程 3: 转换为 JSON")
        import json
        json_data = json.dumps(industries, ensure_ascii=False, indent=2)
        print(f"  ✅ JSON 大小: {len(json_data)} 字节")
        
        # 流程 4: 渲染 HTML
        print("\n流程 4: 渲染 HTML")
        html = f"""
<html>
<body>
<h1>数据流测试</h1>
<p>总共 {len(industries)} 条记录</p>
<pre>{json_data}</pre>
</body>
</html>
"""
        print(f"  ✅ HTML 大小: {len(html)} 字节")
        
        print("\n✅ 完整数据流测试成功")
        return True
    
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print_section("数据库集成完整测试")
    
    tests = [
        ("数据库连接", test_database_connection),
        ("创建示例数据", test_create_sample_data),
        ("从数据库读取", test_read_from_database),
        ("API 层转换", test_api_layer),
        ("Web 层格式化", test_web_layer),
        ("HTML 渲染", test_html_rendering),
        ("完整数据流", test_complete_flow),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ 测试异常: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
        
        time.sleep(1)
    
    # 总结
    print_section("测试总结")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\n总计: {passed}/{total} 测试通过\n")
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status} - {test_name}")
    
    print("\n" + "=" * 70)
    
    if passed == total:
        print("✅ 所有测试通过！数据库集成正常")
        return 0
    else:
        print(f"❌ {total - passed} 个测试失败，请检查错误信息")
        return 1


if __name__ == "__main__":
    sys.exit(main())


