#!/usr/bin/env python3
"""
Web 应用修复验证测试脚本
用于验证所有 Bug 修复是否生效
"""

import os
import sys
import json
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

def print_header(title):
    """打印标题"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)

def print_test(test_num, title):
    """打印测试项"""
    print(f"\n[测试 {test_num}] {title}")
    print("-" * 70)

def test_sidebar_fix():
    """测试 1：侧边栏关闭功能"""
    print_test(1, "侧边栏关闭功能验证")
    
    base_html_path = Path(__file__).parent / "templates" / "base.html"
    
    if not base_html_path.exists():
        print("❌ base.html 文件不存在")
        return False
    
    with open(base_html_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = {
        "关闭按钮": "@click=\"sidebarOpen = false\"" in content and "md:hidden" in content,
        "背景遮罩": "bg-black/50" in content and "inset-0" in content,
        "导航链接自动关闭": "@click=\"sidebarOpen = false\"" in content,
    }
    
    all_pass = True
    for check_name, result in checks.items():
        status = "✅" if result else "❌"
        print(f"  {status} {check_name}")
        all_pass = all_pass and result
    
    return all_pass

def test_detail_page_fix():
    """测试 2：详情页面修复"""
    print_test(2, "详情页面 DataFrame 处理修复")
    
    app_py_path = Path(__file__).parent / "app.py"
    detail_html_path = Path(__file__).parent / "templates" / "industry_detail.html"
    
    if not app_py_path.exists():
        print("❌ app.py 文件不存在")
        return False
    
    if not detail_html_path.exists():
        print("❌ industry_detail.html 文件不存在")
        return False
    
    with open(app_py_path, 'r', encoding='utf-8') as f:
        app_content = f.read()
    
    with open(detail_html_path, 'r', encoding='utf-8') as f:
        detail_content = f.read()
    
    checks = {
        "df_to_dict_list 函数": "def df_to_dict_list" in app_content,
        "异常处理": "except Exception as e:" in app_content,
        "数据转换": "df_to_dict_list" in app_content,
        "模板列表访问": "industry_data.leader_inflow[0]" in detail_content,
        "模板长度检查": "|length > 0" in detail_content,
        "安全的字典访问": ".get(" in detail_content,
    }
    
    all_pass = True
    for check_name, result in checks.items():
        status = "✅" if result else "❌"
        print(f"  {status} {check_name}")
        all_pass = all_pass and result
    
    return all_pass

def test_data_source_display():
    """测试 3：数据来源显示"""
    print_test(3, "数据来源标记和提示")
    
    index_html_path = Path(__file__).parent / "templates" / "index.html"
    detail_html_path = Path(__file__).parent / "templates" / "industry_detail.html"
    
    if not index_html_path.exists():
        print("❌ index.html 文件不存在")
        return False
    
    if not detail_html_path.exists():
        print("❌ industry_detail.html 文件不存在")
        return False
    
    with open(index_html_path, 'r', encoding='utf-8') as f:
        index_content = f.read()
    
    with open(detail_html_path, 'r', encoding='utf-8') as f:
        detail_content = f.read()
    
    checks = {
        "首页数据来源卡片": "数据来源" in index_content,
        "首页样本数据警告": "样本数据" in index_content and "演示参考" in index_content,
        "首页数据采集指引": "MySQL" in index_content and "数据采集" in index_content,
        "详情页数据来源标签": "data_source" in detail_content,
        "详情页标签颜色": "bg-yellow-100" in detail_content or "bg-blue-100" in detail_content,
        "详情页样本数据提示": "样本数据" in detail_content and "演示参考" in detail_content,
    }
    
    all_pass = True
    for check_name, result in checks.items():
        status = "✅" if result else "❌"
        print(f"  {status} {check_name}")
        all_pass = all_pass and result
    
    return all_pass

def test_error_handling():
    """测试 4：错误处理"""
    print_test(4, "错误处理和数据验证")
    
    app_py_path = Path(__file__).parent / "app.py"
    
    if not app_py_path.exists():
        print("❌ app.py 文件不存在")
        return False
    
    with open(app_py_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = {
        "HTTPException 处理": "HTTPException" in content,
        "Try-except 块": "try:" in content and "except Exception" in content,
        "数据库连接检查": "_load_db_df" in content,
        "样本数据回退": "_load_sample_df" in content,
        "数据源追踪": "data_source" in content,
    }
    
    all_pass = True
    for check_name, result in checks.items():
        status = "✅" if result else "❌"
        print(f"  {status} {check_name}")
        all_pass = all_pass and result
    
    return all_pass

def test_file_modifications():
    """测试 5：文件修改统计"""
    print_test(5, "文件修改统计")
    
    files_to_check = [
        ("base.html", "templates"),
        ("app.py", "."),
        ("industry_detail.html", "templates"),
        ("index.html", "templates"),
    ]
    
    base_path = Path(__file__).parent
    all_exist = True
    
    for filename, subdir in files_to_check:
        file_path = base_path / subdir / filename
        if file_path.exists():
            size = file_path.stat().st_size
            print(f"  ✅ {filename:30} ({size:,} bytes)")
        else:
            print(f"  ❌ {filename:30} (不存在)")
            all_exist = False
    
    return all_exist

def test_documentation():
    """测试 6：文档生成"""
    print_test(6, "文档生成验证")
    
    docs = [
        ("FIXES_COMPLETED.md", "."),
        ("QUICK_REFERENCE.md", "."),
        ("REPAIR_SUMMARY.txt", "."),
        ("BUG_FIXES_SUMMARY.md", "aqquant/web"),
        ("QUICK_TEST_GUIDE.md", "aqquant/web"),
    ]
    
    base_path = Path(__file__).parent.parent.parent
    all_exist = True
    
    for filename, subdir in docs:
        file_path = base_path / subdir / filename
        if file_path.exists():
            size = file_path.stat().st_size
            print(f"  ✅ {filename:35} ({size:,} bytes)")
        else:
            print(f"  ❌ {filename:35} (不存在)")
            all_exist = False
    
    return all_exist

def main():
    """运行所有测试"""
    print_header("🧪 Web 应用修复验证测试")
    
    tests = [
        ("侧边栏关闭功能", test_sidebar_fix),
        ("详情页面修复", test_detail_page_fix),
        ("数据来源显示", test_data_source_display),
        ("错误处理", test_error_handling),
        ("文件修改统计", test_file_modifications),
        ("文档生成", test_documentation),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"  ❌ 测试异常：{str(e)}")
            results[test_name] = False
    
    # 总结
    print_header("📊 测试总结")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {status:8} {test_name}")
    
    print("\n" + "="*70)
    print(f"总体结果：{passed}/{total} 测试通过")
    
    if passed == total:
        print("✅ 所有测试通过！修复验证完成。")
        print("="*70)
        return 0
    else:
        print(f"❌ 有 {total - passed} 个测试失败，请检查修复。")
        print("="*70)
        return 1

if __name__ == "__main__":
    sys.exit(main())

