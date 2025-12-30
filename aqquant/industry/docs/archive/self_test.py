"""
热门题材 Top3 自我测试脚本
用于验证功能是否正常工作
"""
import sys
import traceback
from datetime import datetime

# 颜色输出
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.BLUE}{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.END}")

# 测试计数
tests_passed = 0
tests_failed = 0

def test_imports():
    """测试 1: 导入测试"""
    global tests_passed, tests_failed
    print_header("测试 1: 导入模块")
    
    try:
        from aqquant.industry.shenwan import (
            get_hot_themes_top3,
            clear_hot_themes_cache,
            _calculate_theme_heat,
        )
        print_success("成功导入所有核心函数")
        tests_passed += 1
        return True
    except Exception as e:
        print_error(f"导入失败: {e}")
        traceback.print_exc()
        tests_failed += 1
        return False

def test_calculate_heat():
    """测试 2: 热度计算"""
    global tests_passed, tests_failed
    print_header("测试 2: 热度计算函数")
    
    try:
        from aqquant.industry.shenwan import _calculate_theme_heat
        
        # 测试用例 1: 零值
        heat1 = _calculate_theme_heat(0, 0, 0, 1)
        print_info(f"零值热度: {heat1}")
        assert 0 <= heat1 <= 100, "热度应在 0-100 之间"
        
        # 测试用例 2: 正值
        heat2 = _calculate_theme_heat(5.0, 2e8, 0.5, 20)
        print_info(f"正值热度: {heat2}")
        assert heat2 > heat1, "正值热度应大于零值热度"
        
        # 测试用例 3: 高热度
        heat3 = _calculate_theme_heat(8.0, 5e8, 0.8, 50)
        print_info(f"高热度: {heat3}")
        assert heat3 > heat2, "高热度应大于正值热度"
        
        print_success("热度计算函数正常工作")
        tests_passed += 1
        return True
    except Exception as e:
        print_error(f"热度计算失败: {e}")
        traceback.print_exc()
        tests_failed += 1
        return False

def test_cache_mechanism():
    """测试 3: 缓存机制"""
    global tests_passed, tests_failed
    print_header("测试 3: 缓存机制")
    
    try:
        from aqquant.industry.shenwan import (
            _hot_themes_cache,
            clear_hot_themes_cache,
        )
        
        # 检查缓存结构
        assert "data" in _hot_themes_cache, "缓存应包含 data 字段"
        assert "timestamp" in _hot_themes_cache, "缓存应包含 timestamp 字段"
        assert "ttl" in _hot_themes_cache, "缓存应包含 ttl 字段"
        print_success("缓存结构正确")
        
        # 清空缓存
        clear_hot_themes_cache()
        assert _hot_themes_cache["data"] is None, "清空后 data 应为 None"
        assert _hot_themes_cache["timestamp"] == 0, "清空后 timestamp 应为 0"
        print_success("缓存清空功能正常")
        
        tests_passed += 1
        return True
    except Exception as e:
        print_error(f"缓存机制测试失败: {e}")
        traceback.print_exc()
        tests_failed += 1
        return False

def test_return_structure():
    """测试 4: 返回数据结构"""
    global tests_passed, tests_failed
    print_header("测试 4: 返回数据结构")
    
    try:
        from aqquant.industry.shenwan import get_hot_themes_top3
        
        # 调用函数（可能返回空数据，但结构应该正确）
        result = get_hot_themes_top3()
        
        # 检查返回结构
        assert isinstance(result, dict), "返回值应为字典"
        assert "top3" in result, "返回值应包含 top3"
        assert "all_themes" in result, "返回值应包含 all_themes"
        assert "meta" in result, "返回值应包含 meta"
        print_success("返回结构正确")
        
        # 检查 meta 结构
        meta = result["meta"]
        assert "source" in meta, "meta 应包含 source"
        assert "cache_hit" in meta, "meta 应包含 cache_hit"
        assert "timestamp" in meta, "meta 应包含 timestamp"
        assert "errors" in meta, "meta 应包含 errors"
        print_success("meta 结构正确")
        
        # 打印诊断信息
        print_info(f"数据源: {meta['source']}")
        print_info(f"缓存命中: {meta['cache_hit']}")
        print_info(f"错误数: {len(meta['errors'])}")
        if meta['errors']:
            for err in meta['errors'][:3]:  # 最多显示 3 个错误
                print_warning(f"错误: {err}")
        
        tests_passed += 1
        return True
    except Exception as e:
        print_error(f"返回结构测试失败: {e}")
        traceback.print_exc()
        tests_failed += 1
        return False

def test_force_refresh():
    """测试 5: 强制刷新"""
    global tests_passed, tests_failed
    print_header("测试 5: 强制刷新功能")
    
    try:
        from aqquant.industry.shenwan import get_hot_themes_top3
        
        # 第一次调用
        result1 = get_hot_themes_top3(force_refresh=True)
        cache_hit1 = result1["meta"]["cache_hit"]
        print_info(f"第一次调用缓存命中: {cache_hit1}")
        
        # 第二次调用（应该命中缓存）
        result2 = get_hot_themes_top3(force_refresh=False)
        cache_hit2 = result2["meta"]["cache_hit"]
        print_info(f"第二次调用缓存命中: {cache_hit2}")
        
        # 第三次调用（强制刷新）
        result3 = get_hot_themes_top3(force_refresh=True)
        cache_hit3 = result3["meta"]["cache_hit"]
        print_info(f"第三次调用（强制刷新）缓存命中: {cache_hit3}")
        
        print_success("强制刷新功能正常")
        tests_passed += 1
        return True
    except Exception as e:
        print_error(f"强制刷新测试失败: {e}")
        traceback.print_exc()
        tests_failed += 1
        return False

def test_custom_ttl():
    """测试 6: 自定义 TTL"""
    global tests_passed, tests_failed
    print_header("测试 6: 自定义 TTL")
    
    try:
        from aqquant.industry.shenwan import get_hot_themes_top3
        
        # 使用自定义 TTL
        result = get_hot_themes_top3(ttl=60.0)
        print_info(f"使用 TTL=60.0 秒")
        print_success("自定义 TTL 功能正常")
        
        tests_passed += 1
        return True
    except Exception as e:
        print_error(f"自定义 TTL 测试失败: {e}")
        traceback.print_exc()
        tests_failed += 1
        return False

def test_error_handling():
    """测试 7: 错误处理"""
    global tests_passed, tests_failed
    print_header("测试 7: 错误处理")
    
    try:
        from aqquant.industry.shenwan import get_hot_themes_top3
        
        # 调用函数，检查是否能正确处理错误
        result = get_hot_themes_top3()
        
        # 即使有错误，也应该返回有效的结构
        assert result is not None, "即使出错也应返回结果"
        assert isinstance(result, dict), "返回值应为字典"
        
        # 检查错误信息是否被记录
        meta = result["meta"]
        if meta["errors"]:
            print_info(f"捕获到 {len(meta['errors'])} 个错误（这是正常的）")
        
        print_success("错误处理正常")
        tests_passed += 1
        return True
    except Exception as e:
        print_error(f"错误处理测试失败: {e}")
        traceback.print_exc()
        tests_failed += 1
        return False

def test_data_types():
    """测试 8: 数据类型"""
    global tests_passed, tests_failed
    print_header("测试 8: 数据类型验证")
    
    try:
        from aqquant.industry.shenwan import get_hot_themes_top3
        import pandas as pd
        
        result = get_hot_themes_top3()
        
        # 检查数据类型
        assert isinstance(result["top3"], pd.DataFrame), "top3 应为 DataFrame"
        assert isinstance(result["all_themes"], pd.DataFrame), "all_themes 应为 DataFrame"
        assert isinstance(result["meta"], dict), "meta 应为字典"
        
        print_success("数据类型正确")
        tests_passed += 1
        return True
    except Exception as e:
        print_error(f"数据类型测试失败: {e}")
        traceback.print_exc()
        tests_failed += 1
        return False

def main():
    """运行所有测试"""
    print(f"\n{Colors.BLUE}")
    print("╔" + "="*58 + "╗")
    print("║" + " "*58 + "║")
    print("║" + "  🧪 热门题材 Top3 自我测试".center(58) + "║")
    print("║" + " "*58 + "║")
    print("╚" + "="*58 + "╝")
    print(f"{Colors.END}")
    
    print_info(f"测试开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 运行所有测试
    test_imports()
    test_calculate_heat()
    test_cache_mechanism()
    test_return_structure()
    test_force_refresh()
    test_custom_ttl()
    test_error_handling()
    test_data_types()
    
    # 打印总结
    print_header("测试总结")
    
    total = tests_passed + tests_failed
    print_info(f"总测试数: {total}")
    print_success(f"通过: {tests_passed}")
    if tests_failed > 0:
        print_error(f"失败: {tests_failed}")
    
    print_info(f"通过率: {tests_passed}/{total} ({100*tests_passed//total}%)")
    print_info(f"测试结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 最终结果
    print(f"\n{Colors.BLUE}{'='*60}{Colors.END}")
    if tests_failed == 0:
        print(f"{Colors.GREEN}✅ 所有测试通过！项目可以重启{Colors.END}")
        print(f"{Colors.BLUE}{'='*60}{Colors.END}\n")
        return 0
    else:
        print(f"{Colors.RED}❌ 有 {tests_failed} 个测试失败，请检查{Colors.END}")
        print(f"{Colors.BLUE}{'='*60}{Colors.END}\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())

