"""
热门题材 Top3 单元测试
"""
import unittest
import pandas as pd
from unittest.mock import patch, MagicMock
from aqquant.industry.shenwan import (
    get_hot_themes_top3,
    clear_hot_themes_cache,
    _calculate_theme_heat,
    _get_hot_themes_raw,
)


class TestCalculateThemeHeat(unittest.TestCase):
    """测试热度计算函数"""
    
    def test_zero_values(self):
        """测试零值情况"""
        heat = _calculate_theme_heat(
            avg_pct=0,
            inflow_sum=0,
            limit_up_rate=0,
            cons_count=1,
        )
        self.assertGreaterEqual(heat, 0)
        self.assertLessEqual(heat, 100)
    
    def test_positive_values(self):
        """测试正值情况"""
        heat = _calculate_theme_heat(
            avg_pct=5.0,  # 5% 涨幅
            inflow_sum=2e8,  # 2亿净流入
            limit_up_rate=0.5,  # 50% 涨停率
            cons_count=20,  # 20个成分
        )
        self.assertGreater(heat, 0)
        self.assertLessEqual(heat, 100)
    
    def test_negative_values(self):
        """测试负值情况"""
        heat = _calculate_theme_heat(
            avg_pct=-5.0,  # -5% 跌幅
            inflow_sum=-1e8,  # -1亿净流出
            limit_up_rate=0,  # 0% 涨停率
            cons_count=1,
        )
        self.assertGreaterEqual(heat, 0)
        self.assertLessEqual(heat, 100)
    
    def test_high_heat(self):
        """测试高热度情况"""
        heat = _calculate_theme_heat(
            avg_pct=8.0,  # 高涨幅
            inflow_sum=5e8,  # 大额净流入
            limit_up_rate=0.8,  # 高涨停率
            cons_count=50,  # 多个成分
        )
        self.assertGreater(heat, 50)  # 应该是高热度
    
    def test_cons_count_weight(self):
        """测试成分数加权"""
        heat1 = _calculate_theme_heat(
            avg_pct=5.0,
            inflow_sum=2e8,
            limit_up_rate=0.5,
            cons_count=5,  # 少成分
        )
        heat2 = _calculate_theme_heat(
            avg_pct=5.0,
            inflow_sum=2e8,
            limit_up_rate=0.5,
            cons_count=50,  # 多成分
        )
        self.assertLess(heat1, heat2)  # 成分多的热度应该更高


class TestGetHotThemesRaw(unittest.TestCase):
    """测试原始数据获取函数"""
    
    def setUp(self):
        """测试前清空缓存"""
        clear_hot_themes_cache()
    
    @patch('aqquant.industry.shenwan.get_spot_cached')
    def test_empty_spot(self, mock_get_spot):
        """测试空快照情况"""
        mock_get_spot.return_value = pd.DataFrame()
        
        themes_df, meta = _get_hot_themes_raw(force_refresh=True)
        
        self.assertTrue(themes_df.empty)
        self.assertIn("全市场快照为空", meta["errors"])
    
    @patch('aqquant.industry.shenwan.get_spot_cached')
    @patch('aqquant.industry.shenwan._get_shenwan_spot')
    def test_cache_hit(self, mock_sw_spot, mock_get_spot):
        """测试缓存命中"""
        # 创建模拟数据
        mock_spot = pd.DataFrame({
            "代码": ["000001", "000002"],
            "名称": ["平安银行", "万科A"],
            "涨跌幅": [1.5, 2.0],
            "主力净流入": [1e7, 2e7],
            "换手率": [1.0, 1.5],
            "成交额": [1e8, 2e8],
        })
        mock_get_spot.return_value = mock_spot
        mock_sw_spot.return_value = (None, "sw_spot error")
        
        # 第一次调用
        themes_df1, meta1 = _get_hot_themes_raw(force_refresh=True)
        
        # 第二次调用（应该命中缓存）
        themes_df2, meta2 = _get_hot_themes_raw(force_refresh=False)
        
        self.assertTrue(meta2["cache_hit"])
    
    @patch('aqquant.industry.shenwan.get_spot_cached')
    @patch('aqquant.industry.shenwan._get_shenwan_spot')
    def test_force_refresh(self, mock_sw_spot, mock_get_spot):
        """测试强制刷新"""
        mock_spot = pd.DataFrame({
            "代码": ["000001"],
            "名称": ["平安银行"],
            "涨跌幅": [1.5],
            "主力净流入": [1e7],
            "换手率": [1.0],
            "成交额": [1e8],
        })
        mock_get_spot.return_value = mock_spot
        mock_sw_spot.return_value = (None, "sw_spot error")
        
        # 第一次调用
        themes_df1, meta1 = _get_hot_themes_raw(force_refresh=True)
        
        # 第二次调用强制刷新
        themes_df2, meta2 = _get_hot_themes_raw(force_refresh=True)
        
        self.assertFalse(meta2["cache_hit"])


class TestGetHotThemesTop3(unittest.TestCase):
    """测试 Top3 获取函数"""
    
    def setUp(self):
        """测试前清空缓存"""
        clear_hot_themes_cache()
    
    @patch('aqquant.industry.shenwan.get_spot_cached')
    @patch('aqquant.industry.shenwan._get_shenwan_spot')
    def test_top3_structure(self, mock_sw_spot, mock_get_spot):
        """测试返回结构"""
        mock_spot = pd.DataFrame({
            "代码": ["000001", "000002", "000003"],
            "名称": ["平安银行", "万科A", "招商银行"],
            "涨跌幅": [1.5, 2.0, 1.8],
            "主力净流入": [1e7, 2e7, 1.5e7],
            "换手率": [1.0, 1.5, 1.2],
            "成交额": [1e8, 2e8, 1.5e8],
        })
        mock_get_spot.return_value = mock_spot
        mock_sw_spot.return_value = (None, "sw_spot error")
        
        result = get_hot_themes_top3(force_refresh=True)
        
        # 检查返回结构
        self.assertIn("top3", result)
        self.assertIn("all_themes", result)
        self.assertIn("meta", result)
        
        # 检查 meta 结构
        meta = result["meta"]
        self.assertIn("source", meta)
        self.assertIn("cache_hit", meta)
        self.assertIn("timestamp", meta)
        self.assertIn("errors", meta)
    
    @patch('aqquant.industry.shenwan.get_spot_cached')
    @patch('aqquant.industry.shenwan._get_shenwan_spot')
    def test_top3_columns(self, mock_sw_spot, mock_get_spot):
        """测试返回列"""
        mock_spot = pd.DataFrame({
            "代码": ["000001", "000002", "000003"],
            "名称": ["平安银行", "万科A", "招商银行"],
            "涨跌幅": [1.5, 2.0, 1.8],
            "主力净流入": [1e7, 2e7, 1.5e7],
            "换手率": [1.0, 1.5, 1.2],
            "成交额": [1e8, 2e8, 1.5e8],
        })
        mock_get_spot.return_value = mock_spot
        mock_sw_spot.return_value = (None, "sw_spot error")
        
        result = get_hot_themes_top3(force_refresh=True)
        top3 = result["top3"]
        
        # 检查列
        expected_columns = ["题材", "热度", "涨幅", "净流入", "涨停率", "成分数"]
        for col in expected_columns:
            self.assertIn(col, top3.columns)
    
    @patch('aqquant.industry.shenwan.get_spot_cached')
    @patch('aqquant.industry.shenwan._get_shenwan_spot')
    def test_top3_count(self, mock_sw_spot, mock_get_spot):
        """测试 Top3 数量"""
        # 创建 5 个行业的模拟数据
        codes = [f"{i:06d}" for i in range(1, 6)]
        names = [f"行业{i}" for i in range(1, 6)]
        
        mock_spot = pd.DataFrame({
            "代码": codes,
            "名称": names,
            "涨跌幅": [1.5 + i*0.5 for i in range(5)],
            "主力净流入": [1e7 * (i+1) for i in range(5)],
            "换手率": [1.0 + i*0.1 for i in range(5)],
            "成交额": [1e8 * (i+1) for i in range(5)],
        })
        mock_get_spot.return_value = mock_spot
        mock_sw_spot.return_value = (None, "sw_spot error")
        
        result = get_hot_themes_top3(force_refresh=True)
        top3 = result["top3"]
        
        # Top3 应该最多 3 行
        self.assertLessEqual(len(top3), 3)
    
    @patch('aqquant.industry.shenwan.get_spot_cached')
    @patch('aqquant.industry.shenwan._get_shenwan_spot')
    def test_top3_sorted_by_heat(self, mock_sw_spot, mock_get_spot):
        """测试按热度排序"""
        mock_spot = pd.DataFrame({
            "代码": ["000001", "000002", "000003"],
            "名称": ["行业1", "行业2", "行业3"],
            "涨跌幅": [1.0, 3.0, 2.0],  # 行业2 涨幅最高
            "主力净流入": [1e7, 5e7, 3e7],  # 行业2 净流入最多
            "换手率": [1.0, 2.0, 1.5],
            "成交额": [1e8, 5e8, 3e8],
        })
        mock_get_spot.return_value = mock_spot
        mock_sw_spot.return_value = (None, "sw_spot error")
        
        result = get_hot_themes_top3(force_refresh=True)
        top3 = result["top3"]
        
        if len(top3) > 0:
            # 第一名应该是热度最高的
            self.assertEqual(top3.iloc[0]["题材"], "行业2")


class TestClearCache(unittest.TestCase):
    """测试缓存清空"""
    
    @patch('aqquant.industry.shenwan.get_spot_cached')
    @patch('aqquant.industry.shenwan._get_shenwan_spot')
    def test_clear_cache(self, mock_sw_spot, mock_get_spot):
        """测试清空缓存"""
        mock_spot = pd.DataFrame({
            "代码": ["000001"],
            "名称": ["平安银行"],
            "涨跌幅": [1.5],
            "主力净流入": [1e7],
            "换手率": [1.0],
            "成交额": [1e8],
        })
        mock_get_spot.return_value = mock_spot
        mock_sw_spot.return_value = (None, "sw_spot error")
        
        # 第一次调用
        result1 = get_hot_themes_top3(force_refresh=True)
        self.assertFalse(result1["meta"]["cache_hit"])
        
        # 第二次调用（缓存命中）
        result2 = get_hot_themes_top3(force_refresh=False)
        self.assertTrue(result2["meta"]["cache_hit"])
        
        # 清空缓存
        clear_hot_themes_cache()
        
        # 第三次调用（缓存应该被清空）
        result3 = get_hot_themes_top3(force_refresh=False)
        self.assertFalse(result3["meta"]["cache_hit"])


if __name__ == "__main__":
    unittest.main()

