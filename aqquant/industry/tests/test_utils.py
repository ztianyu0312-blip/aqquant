"""
工具库测试
测试 DataFetcher、Indicators、ScoringSystem、SignalGenerator
"""

import unittest
import pandas as pd
from aqquant.industry.utils import (
    DataFetcher,
    Indicators,
    ScoringSystem,
    SignalGenerator,
    CacheManager
)


class TestCacheManager(unittest.TestCase):
    """缓存管理器测试"""
    
    def setUp(self):
        self.cache = CacheManager(cache_dir=".test_cache")
    
    def tearDown(self):
        self.cache.clear()
    
    def test_set_and_get(self):
        """测试缓存设置和获取"""
        key = "test_key"
        data = {"value": 123}
        
        self.cache.set(key, data)
        result = self.cache.get(key)
        
        self.assertEqual(result, data)
    
    def test_cache_expiration(self):
        """测试缓存过期"""
        import time
        
        cache = CacheManager(cache_dir=".test_cache", ttl_memory=0.1)
        key = "test_key"
        data = {"value": 123}
        
        cache.set(key, data)
        self.assertIsNotNone(cache.get(key))
        
        time.sleep(0.2)
        self.assertIsNone(cache.get(key))
    
    def test_cache_stats(self):
        """测试缓存统计"""
        self.cache.set("key1", {"data": 1})
        self.cache.set("key2", {"data": 2})
        
        stats = self.cache.get_stats()
        self.assertEqual(stats['memory_items'], 2)


class TestIndicators(unittest.TestCase):
    """指标计算测试"""
    
    def test_calculate_leader_strength(self):
        """测试龙头强度计算"""
        strength = Indicators.calculate_leader_strength(
            board_height=3,
            return_3d=0.255,
            inflow=1.2e8
        )
        
        self.assertGreater(strength, 0)
        self.assertLessEqual(strength, 10)
    
    def test_calculate_theme_strength(self):
        """测试板块强势度计算"""
        strength = Indicators.calculate_theme_strength(
            return_3d=0.153,
            inflow=5.2e8,
            limit_up_rate=0.08,
            heat_score=8.5
        )
        
        self.assertGreater(strength, 0)
        self.assertLessEqual(strength, 10)
    
    def test_calculate_heat_score(self):
        """测试热度评分计算"""
        heat = Indicators.calculate_heat_score(
            turnover_rate=0.032,
            volume=8.5e8,
            volatility=0.15,
            inflow=1.2e8
        )
        
        self.assertGreater(heat, 0)
        self.assertLessEqual(heat, 10)
    
    def test_calculate_blast_rate(self):
        """测试炸板率计算"""
        rate = Indicators.calculate_blast_rate(
            blast_count=3,
            limit_up_count=10
        )
        
        self.assertEqual(rate, 0.3)
    
    def test_calculate_volume_multiple(self):
        """测试成交额倍数计算"""
        multiple = Indicators.calculate_volume_multiple(
            today_volume=8.5e8,
            avg_5d_volume=5.2e8
        )
        
        self.assertAlmostEqual(multiple, 1.63, places=1)
    
    def test_detect_divergence(self):
        """测试顶背离检测"""
        divergence = Indicators.detect_divergence(
            volume_today=8.5e8,
            volume_prev=8.0e8,
            return_today=0.05,
            return_prev=0.10,
            inflow_today=1e7,
            inflow_prev=5e7
        )
        
        self.assertTrue(divergence)
    
    def test_calculate_industry_strength_score(self):
        """测试行业强势评分"""
        score = Indicators.calculate_industry_strength_score(
            return_5d=0.153,
            volume_change=0.452,
            north_inflow=12.5e8,
            leader_volume=True,
            news_heat=12
        )
        
        self.assertGreater(score, 0)
        self.assertLessEqual(score, 15)


class TestScoringSystem(unittest.TestCase):
    """评分系统测试"""
    
    def test_score_leader(self):
        """测试龙头评分"""
        result = ScoringSystem.score_leader(
            board_height=3,
            first_limit_time=10.25,
            seal_rate=0.95,
            volume_multiple=1.63,
            inflow=1.2e8
        )
        
        self.assertIn('strength', result)
        self.assertIn('total_score', result)
        self.assertGreater(result['total_score'], 0)
    
    def test_score_theme(self):
        """测试板块评分"""
        result = ScoringSystem.score_theme(
            return_3d=0.153,
            inflow=5.2e8,
            limit_up_rate=0.08,
            heat_score=8.5,
            constituents_count=50
        )
        
        self.assertIn('strength', result)
        self.assertIn('stage', result)
        self.assertIn(result['stage'], ["起势", "主升", "高位", "退潮"])
    
    def test_score_industry_rotation(self):
        """测试行业轮动评分"""
        result = ScoringSystem.score_industry_rotation(
            return_5d=0.153,
            volume_change=0.452,
            north_inflow=12.5e8,
            leader_volume=True,
            news_heat=12
        )
        
        self.assertIn('strength_score', result)
        self.assertIn('rating', result)
    
    def test_score_holding_risk(self):
        """测试持仓风险评分"""
        result = ScoringSystem.score_holding_risk(
            code="600536",
            name="中国软件",
            theme="计算机",
            outflow_days=2,
            blast_rate_up=True,
            etf_weak=False,
            leader_blast=False
        )
        
        self.assertIn('risk_level', result)
        self.assertIn('suggestion', result)
        self.assertIn(result['risk_level'], ["极高", "高", "中等", "低", "极低"])


class TestSignalGenerator(unittest.TestCase):
    """信号生成器测试"""
    
    def test_generate_leader_signal(self):
        """测试龙头信号生成"""
        result = SignalGenerator.generate_leader_signal(
            strength=9.0,
            time_score=3,
            seal_rate=0.95,
            volume_multiple=1.63
        )
        
        self.assertIn('signal', result)
        self.assertIn(result['signal'], ["强烈推荐", "推荐", "观察", "回避"])
    
    def test_generate_reduce_signal(self):
        """测试减仓信号生成"""
        result = SignalGenerator.generate_reduce_signal(
            signal_count=3,
            stage="高位"
        )
        
        self.assertIn('signal', result)
        self.assertIn('probability', result)
    
    def test_generate_rebalance_signal(self):
        """测试调仓信号生成"""
        result = SignalGenerator.generate_rebalance_signal(
            risk_level="中等",
            signal_count=2,
            outflow_days=2
        )
        
        self.assertIn('trigger', result)
        self.assertIn('action', result)
    
    def test_generate_theme_signal(self):
        """测试主线信号生成"""
        result = SignalGenerator.generate_theme_signal(
            strength=9.0,
            stage="主升",
            signal_count=1
        )
        
        self.assertIn('signal', result)
        self.assertIn('action', result)
    
    def test_generate_etf_signal(self):
        """测试ETF信号生成"""
        result = SignalGenerator.generate_etf_signal(
            strength_score=12.5,
            rating="强势"
        )
        
        self.assertIn('signal', result)
        self.assertIn('action', result)


class TestDataFetcher(unittest.TestCase):
    """数据获取器测试"""
    
    def setUp(self):
        self.fetcher = DataFetcher(cache_ttl=300)
    
    def test_cache_stats(self):
        """测试缓存统计"""
        stats = self.fetcher.get_cache_stats()
        
        self.assertIn('memory_items', stats)
        self.assertIn('disk_items', stats)
        self.assertIn('total_items', stats)
    
    def test_clear_cache(self):
        """测试清空缓存"""
        self.fetcher.clear_cache()
        stats = self.fetcher.get_cache_stats()
        
        self.assertEqual(stats['total_items'], 0)


if __name__ == '__main__':
    unittest.main()

