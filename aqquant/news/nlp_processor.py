"""
NLP处理模块
功能：分词、关键词提取、实体识别、情感分析
"""
from __future__ import annotations
from typing import List, Dict, Any, Tuple, Set
import re
import logging
from collections import Counter
from datetime import datetime

# 尝试导入NLP库
try:
    import jieba
    import jieba.analyse
    JIEBA_AVAILABLE = True
except ImportError:
    JIEBA_AVAILABLE = False

try:
    from snownlp import SnowNLP
    SNOWNLP_AVAILABLE = True
except ImportError:
    SNOWNLP_AVAILABLE = False

logger = logging.getLogger(__name__)


class StockCodeExtractor:
    """股票代码提取器"""

    # 常见股票名称映射
    STOCK_NAME_MAP = {
        '平安': '000001',
        '招商银行': '600036',
        '中国石油': '601857',
        '中国石化': '600028',
        '工商银行': '601398',
        '建设银行': '601939',
        '农业银行': '601288',
        '中国银行': '601988',
        '贵州茅台': '600519',
        '五粮液': '000858',
        '格力电器': '000651',
        '美的集团': '000333',
        '海康威视': '002415',
        '阿里巴巴': '09988',
        '腾讯': '00700',
        '比亚迪': '002594',
        '宁德时代': '300750',
        '恒瑞医药': '600276',
        '伊利股份': '600887',
        '蒙牛': '02003',
        '中芯国际': '688981',
        '华为': '未上市',
        '小米': '01810',
    }

    # 股票代码正则模式
    STOCK_CODE_PATTERNS = [
        r'(?:SH|SZ)?(\d{6})',  # 6位数字代码
        r'([0-9]{6})',  # 纯6位数字
        r'(?:0|6|3|8)(\d{5})',  # 以0/6/3/8开头的5位数字
    ]

    @classmethod
    def extract_stock_codes(cls, text: str) -> List[str]:
        """
        从文本中提取股票代码
        """
        codes = set()

        # 方法1：正则匹配
        for pattern in cls.STOCK_CODE_PATTERNS:
            matches = re.findall(pattern, text)
            for match in matches:
                code = match if isinstance(match, str) else match[0]
                if code and len(code) == 6 and code.isdigit():
                    codes.add(code)

        # 方法2：股票名称映射
        for name, code in cls.STOCK_NAME_MAP.items():
            if name in text and code != '未上市':
                codes.add(code)

        return sorted(list(codes))

    @classmethod
    def extract_stock_names(cls, text: str) -> List[str]:
        """从文本中提取股票名称"""
        names = []
        for name in cls.STOCK_NAME_MAP.keys():
            if name in text:
                names.append(name)
        return names


class ThemeKeywordExtractor:
    """题材关键词提取器"""

    # 题材关键词库
    THEME_KEYWORDS = {
        'chip': {
            'keywords': ['芯片', '半导体', '集成电路', 'IC', '国产芯片', '自主芯片', '芯片设计', '芯片制造'],
            'related_terms': ['EDA', '光刻机', '晶圆', '制程', '7nm', '5nm', '3nm'],
        },
        'new_energy': {
            'keywords': ['新能源', '电动车', 'EV', '新能源汽车', '锂电池', '电池', '充电桩', '光伏', '风电'],
            'related_terms': ['BYD', '宁德时代', '特斯拉', '蔚来', '理想', '小鹏', '光伏', '风能'],
        },
        'biotech': {
            'keywords': ['生物医药', '医药', '生物技术', '疫苗', '创新药', '中医药', '医疗器械'],
            'related_terms': ['FDA', '临床试验', '新药上市', '医保', '带量采购'],
        },
        'ai': {
            'keywords': ['人工智能', 'AI', '大模型', '深度学习', '机器学习', '算力', 'GPU', 'ChatGPT'],
            'related_terms': ['算法', '数据', '云计算', '边缘计算', '神经网络'],
        },
        'cloud': {
            'keywords': ['云计算', '云服务', 'SaaS', 'PaaS', 'IaaS', '云存储', '云数据库'],
            'related_terms': ['阿里云', '腾讯云', '华为云', '百度云', '服务器'],
        },
        'security': {
            'keywords': ['网络安全', '信息安全', '数据安全', '密码学', '防火墙', '加密'],
            'related_terms': ['黑客', '病毒', '漏洞', '攻击', '防护'],
        },
        'finance': {
            'keywords': ['金融科技', '区块链', '数字货币', '虚拟货币', '比特币', '以太坊'],
            'related_terms': ['智能合约', '去中心化', 'DeFi', 'NFT'],
        },
        'industrial': {
            'keywords': ['工业互联网', '工业4.0', '智能制造', '机器人', '自动化'],
            'related_terms': ['物联网', 'IoT', '边缘计算', '5G'],
        },
        'metaverse': {
            'keywords': ['元宇宙', '虚拟现实', 'VR', 'AR', '增强现实', '虚拟世界'],
            'related_terms': ['Meta', '游戏', '社交', '虚拟资产'],
        },
        'green': {
            'keywords': ['绿色能源', '碳中和', '碳达峰', '环保', '节能减排', '清洁能源'],
            'related_terms': ['ESG', '可持续发展', '环境保护'],
        },
    }

    @classmethod
    def extract_themes(cls, text: str) -> List[Tuple[str, float]]:
        """
        从文本中提取题材
        
        Returns:
            [(theme_id, confidence), ...]
        """
        themes = []
        text_lower = text.lower()

        for theme_id, theme_data in cls.THEME_KEYWORDS.items():
            keywords = theme_data['keywords']
            related_terms = theme_data.get('related_terms', [])

            # 计算匹配度
            keyword_matches = sum(1 for kw in keywords if kw in text)
            related_matches = sum(1 for rt in related_terms if rt in text)

            if keyword_matches > 0 or related_matches > 0:
                # 置信度计算：主关键词权重更高
                confidence = (keyword_matches * 0.7 + related_matches * 0.3) / max(
                    len(keywords), 1
                )
                confidence = min(1.0, confidence)
                themes.append((theme_id, confidence))

        # 按置信度排序
        themes.sort(key=lambda x: x[1], reverse=True)
        return themes

    @classmethod
    def get_theme_name(cls, theme_id: str) -> str:
        """获取题材名称"""
        theme_names = {
            'chip': '芯片',
            'new_energy': '新能源',
            'biotech': '生物医药',
            'ai': '人工智能',
            'cloud': '云计算',
            'security': '网络安全',
            'finance': '金融科技',
            'industrial': '工业互联网',
            'metaverse': '元宇宙',
            'green': '绿色能源',
        }
        return theme_names.get(theme_id, theme_id)


class KeywordExtractor:
    """关键词提取器"""

    @classmethod
    def extract_keywords(cls, text: str, top_k: int = 10) -> List[str]:
        """
        提取文本关键词
        
        Args:
            text: 输入文本
            top_k: 返回前K个关键词
        
        Returns:
            关键词列表
        """
        if not text:
            return []

        # 方法1：使用jieba TF-IDF
        if JIEBA_AVAILABLE:
            try:
                keywords = jieba.analyse.extract_tags(text, topK=top_k, withWeight=False)
                return list(keywords)
            except Exception as e:
                logger.debug(f"jieba关键词提取失败: {e}")

        # 方法2：简单的词频统计
        words = cls._simple_tokenize(text)
        word_freq = Counter(words)
        keywords = [word for word, _ in word_freq.most_common(top_k)]
        return keywords

    @classmethod
    def _simple_tokenize(cls, text: str) -> List[str]:
        """简单分词（当jieba不可用时）"""
        # 移除标点符号
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text)
        # 分词
        words = text.split()
        # 过滤短词
        words = [w for w in words if len(w) > 1]
        return words


class SentimentAnalyzer:
    """情感分析器"""

    # 正面词汇
    POSITIVE_WORDS = {
        '上升', '增长', '上涨', '利好', '利益', '优势', '强势', '突破', '创新',
        '成功', '领先', '优秀', '看好', '买入', '推荐', '增持', '评级上调',
        '业绩', '盈利', '增加', '扩大', '改善', '好转', '向好', '积极',
    }

    # 负面词汇
    NEGATIVE_WORDS = {
        '下降', '下跌', '利空', '风险', '困难', '挑战', '下滑', '衰退', '失败',
        '弱势', '卖出', '减持', '评级下调', '亏损', '减少', '缩小', '恶化',
        '消极', '警告', '暂停', '停止', '违规', '处罚', '风险提示',
    }

    @classmethod
    def analyze_sentiment(cls, text: str) -> float:
        """
        分析文本情感
        
        Returns:
            情感分数：-1（负面）到 +1（正面）
        """
        if not text:
            return 0.0

        # 方法1：使用SnowNLP
        if SNOWNLP_AVAILABLE:
            try:
                sentiment = SnowNLP(text).sentiments
                # 转换为 -1 到 +1 范围
                return (sentiment - 0.5) * 2
            except Exception as e:
                logger.debug(f"SnowNLP情感分析失败: {e}")

        # 方法2：词汇匹配
        text_lower = text.lower()
        positive_count = sum(1 for word in cls.POSITIVE_WORDS if word in text_lower)
        negative_count = sum(1 for word in cls.NEGATIVE_WORDS if word in text_lower)

        total = positive_count + negative_count
        if total == 0:
            return 0.0

        sentiment = (positive_count - negative_count) / total
        return max(-1.0, min(1.0, sentiment))

    @classmethod
    def get_sentiment_label(cls, sentiment: float) -> str:
        """获取情感标签"""
        if sentiment > 0.3:
            return '正面'
        elif sentiment < -0.3:
            return '负面'
        else:
            return '中性'


class NewsProcessor:
    """新闻处理器（综合）"""

    def __init__(self):
        self.stock_extractor = StockCodeExtractor()
        self.theme_extractor = ThemeKeywordExtractor()
        self.keyword_extractor = KeywordExtractor()
        self.sentiment_analyzer = SentimentAnalyzer()

    def process_news(self, news_item) -> None:
        """
        处理新闻项目，提取各种信息
        
        Args:
            news_item: NewsItem对象，会被原地修改
        """
        text = news_item.title + ' ' + news_item.content

        # 1. 提取股票代码
        news_item.related_stocks = self.stock_extractor.extract_stock_codes(text)

        # 2. 提取关键词
        news_item.keywords = self.keyword_extractor.extract_keywords(text, top_k=10)

        # 3. 提取题材
        themes = self.theme_extractor.extract_themes(text)
        news_item.related_themes = [theme_id for theme_id, _ in themes if _ > 0.3]

        # 4. 情感分析
        news_item.sentiment = self.sentiment_analyzer.analyze_sentiment(text)

        # 5. 热度评分（基于关键词数量和情感）
        heat_score = (
            len(news_item.keywords) * 5 +  # 关键词数量
            len(news_item.related_stocks) * 10 +  # 相关股票数
            len(news_item.related_themes) * 8 +  # 相关题材数
            abs(news_item.sentiment) * 10  # 情感强度
        )
        news_item.heat_score = min(100.0, heat_score)

        news_item.updated_at = datetime.now()

    def batch_process_news(self, news_items: List) -> List:
        """批量处理新闻"""
        for news_item in news_items:
            try:
                self.process_news(news_item)
            except Exception as e:
                logger.error(f"处理新闻失败: {e}")
        return news_items


# 全局处理器实例
_processor = None


def get_news_processor() -> NewsProcessor:
    """获取全局新闻处理器"""
    global _processor
    if _processor is None:
        _processor = NewsProcessor()
    return _processor


