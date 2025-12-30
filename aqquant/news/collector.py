"""
新闻采集模块
支持：巨潮公告、财联社、东方财富、新浪财经
"""
from __future__ import annotations
import requests
import pandas as pd
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, timedelta
import time
import re
from urllib.parse import urlencode
import logging

try:
    import akshare as ak
except Exception:
    ak = None

from aqquant.news.models import NewsItem

logger = logging.getLogger(__name__)


class NewsCollector:
    """新闻采集器基类"""

    def __init__(self, source: str):
        self.source = source
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def fetch_news(self, keywords: List[str] = None, days: int = 7) -> List[NewsItem]:
        """获取新闻"""
        raise NotImplementedError

    def _clean_text(self, text: str) -> str:
        """清理文本"""
        if not text:
            return ""
        # 移除HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        # 移除多余空白
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _extract_stock_codes(self, text: str) -> List[str]:
        """从文本中提取股票代码"""
        # 匹配 6 位数字代码或 SH/SZ 开头的代码
        pattern = r'(?:SH|SZ)?(\d{6})|([0-9]{6})'
        matches = re.findall(pattern, text)
        codes = []
        for match in matches:
            code = match[0] or match[1]
            if code and code not in codes:
                codes.append(code)
        return codes


class CninfoCollector(NewsCollector):
    """巨潮公告采集器"""

    def __init__(self):
        super().__init__("cninfo")
        self.base_url = "http://www.cninfo.com.cn/new/hisAnnouncement"

    def fetch_news(self, keywords: List[str] = None, days: int = 7) -> List[NewsItem]:
        """
        从巨潮获取公告
        
        Args:
            keywords: 关键词列表（用于过滤）
            days: 获取最近N天的公告
        
        Returns:
            新闻列表
        """
        news_items = []
        
        try:
            # 构建查询参数
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            end_date = datetime.now().strftime("%Y-%m-%d")
            
            # 巨潮API参数
            params = {
                'pageNum': 1,
                'pageSize': 100,
                'tabName': 'fulltext',
                'sortName': 'announcementTime',
                'sortType': 0,
                'colNames': 'SECURITY_CODE,SECURITY_ABBR,ANNOUNCE_TIME,ANNOUNCEMENT_TITLE,ANNOUNCEMENT_TYPE_NAME',
                'pageNumber': 1,
                'pageSize': 100,
                'beginDate': start_date,
                'endDate': end_date,
            }
            
            # 获取数据
            response = self.session.get(self.base_url, params=params, timeout=10)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                logger.warning(f"巨潮API返回状态码: {response.status_code}")
                return news_items
            
            # 解析JSON
            try:
                data = response.json()
                announcements = data.get('announcements', [])
                
                for ann in announcements[:50]:  # 限制前50条
                    try:
                        news_item = NewsItem(
                            id=f"cninfo_{ann.get('announcementId', '')}",
                            source="cninfo",
                            title=ann.get('announcementTitle', ''),
                            content=ann.get('announcementTitle', ''),  # 巨潮通常需要单独爬取内容
                            publish_time=self._parse_time(ann.get('announcementTime', '')),
                            url=f"http://www.cninfo.com.cn/new/announcement/{ann.get('announcementId', '')}",
                            related_stocks=[ann.get('securityCode', '')],
                        )
                        
                        # 过滤关键词
                        if keywords:
                            if any(kw in news_item.title for kw in keywords):
                                news_items.append(news_item)
                        else:
                            news_items.append(news_item)
                    except Exception as e:
                        logger.debug(f"解析巨潮公告失败: {e}")
                        continue
            except Exception as e:
                logger.warning(f"解析巨潮JSON失败: {e}")
                return news_items
        
        except Exception as e:
            logger.error(f"巨潮采集失败: {e}")
        
        return news_items

    def _parse_time(self, time_str: str) -> datetime:
        """解析时间字符串"""
        if not time_str:
            return datetime.now()
        try:
            return datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
        except:
            try:
                return datetime.strptime(time_str, "%Y-%m-%d")
            except:
                return datetime.now()


class CailianpressCollector(NewsCollector):
    """财联社采集器"""

    def __init__(self):
        super().__init__("cailianpress")
        self.base_url = "https://www.cailianpress.com"

    def fetch_news(self, keywords: List[str] = None, days: int = 7) -> List[NewsItem]:
        """
        从财联社获取新闻
        
        注：财联社有反爬虫机制，建议使用付费API或RSS源
        这里提供基础实现，实际使用需要配置API密钥
        """
        news_items = []
        
        try:
            # 财联社RSS源（免费）
            rss_url = "https://www.cailianpress.com/rss"
            response = self.session.get(rss_url, timeout=10)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                logger.warning(f"财联社RSS返回状态码: {response.status_code}")
                return news_items
            
            # 简单的RSS解析
            import xml.etree.ElementTree as ET
            try:
                root = ET.fromstring(response.content)
                items = root.findall('.//item')
                
                for item in items[:50]:
                    try:
                        title = item.findtext('title', '')
                        description = item.findtext('description', '')
                        pub_date = item.findtext('pubDate', '')
                        link = item.findtext('link', '')
                        
                        news_item = NewsItem(
                            id=f"cailianpress_{hash(title)}",
                            source="cailianpress",
                            title=title,
                            content=self._clean_text(description),
                            publish_time=self._parse_rss_time(pub_date),
                            url=link,
                            related_stocks=self._extract_stock_codes(title + description),
                        )
                        
                        # 过滤关键词
                        if keywords:
                            if any(kw in news_item.title for kw in keywords):
                                news_items.append(news_item)
                        else:
                            news_items.append(news_item)
                    except Exception as e:
                        logger.debug(f"解析财联社新闻失败: {e}")
                        continue
            except Exception as e:
                logger.warning(f"解析财联社RSS失败: {e}")
        
        except Exception as e:
            logger.error(f"财联社采集失败: {e}")
        
        return news_items

    def _parse_rss_time(self, time_str: str) -> datetime:
        """解析RSS时间格式"""
        if not time_str:
            return datetime.now()
        try:
            # RSS通常使用RFC 2822格式
            from email.utils import parsedate_to_datetime
            return parsedate_to_datetime(time_str)
        except:
            return datetime.now()


class EastmoneyCollector(NewsCollector):
    """东方财富采集器"""

    def __init__(self):
        super().__init__("eastmoney")

    def fetch_news(self, keywords: List[str] = None, days: int = 7) -> List[NewsItem]:
        """
        从东方财富获取新闻
        利用akshare接口
        """
        news_items = []
        
        if ak is None or not hasattr(ak, 'stock_news_em'):
            logger.warning("akshare不可用或不支持stock_news_em")
            return news_items
        
        try:
            # 获取东方财富新闻
            df = ak.stock_news_em()
            
            if df is None or df.empty:
                logger.warning("东方财富新闻为空")
                return news_items
            
            # 过滤时间范围
            cutoff_date = datetime.now() - timedelta(days=days)
            
            for _, row in df.iterrows():
                try:
                    pub_time = pd.to_datetime(row.get('时间', datetime.now()))
                    
                    if pub_time < cutoff_date:
                        continue
                    
                    title = str(row.get('标题', ''))
                    content = str(row.get('摘要', ''))
                    
                    # 过滤关键词
                    if keywords and not any(kw in title for kw in keywords):
                        continue
                    
                    news_item = NewsItem(
                        id=f"eastmoney_{hash(title)}",
                        source="eastmoney",
                        title=title,
                        content=self._clean_text(content),
                        publish_time=pub_time,
                        url=str(row.get('链接', '')),
                        related_stocks=self._extract_stock_codes(title + content),
                    )
                    news_items.append(news_item)
                except Exception as e:
                    logger.debug(f"解析东方财富新闻失败: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"东方财富采集失败: {e}")
        
        return news_items


class SinaCollector(NewsCollector):
    """新浪财经采集器"""

    def __init__(self):
        super().__init__("sina")
        self.base_url = "https://finance.sina.com.cn"

    def fetch_news(self, keywords: List[str] = None, days: int = 7) -> List[NewsItem]:
        """
        从新浪财经获取新闻
        """
        news_items = []
        
        try:
            # 新浪财经新闻列表URL
            url = "https://vip.stock.finance.sina.com.cn/q/go.php/SInvestConsole_NewsSearch/index.phtml"
            
            params = {
                'symbol': '',
                'bdate': (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d"),
                'edate': datetime.now().strftime("%Y-%m-%d"),
                'type': 0,
                'page': 1,
                'num': 100,
            }
            
            response = self.session.get(url, params=params, timeout=10)
            response.encoding = 'gbk'
            
            if response.status_code != 200:
                logger.warning(f"新浪财经返回状态码: {response.status_code}")
                return news_items
            
            # 使用正则表达式提取新闻
            # 这是一个简化的实现，实际可能需要更复杂的解析
            pattern = r'<a\s+href=["\']([^"\']+)["\']>([^<]+)</a>'
            matches = re.findall(pattern, response.text)
            
            for url, title in matches[:50]:
                try:
                    # 过滤关键词
                    if keywords and not any(kw in title for kw in keywords):
                        continue
                    
                    news_item = NewsItem(
                        id=f"sina_{hash(title)}",
                        source="sina",
                        title=self._clean_text(title),
                        content=self._clean_text(title),
                        publish_time=datetime.now(),
                        url=url if url.startswith('http') else self.base_url + url,
                        related_stocks=self._extract_stock_codes(title),
                    )
                    news_items.append(news_item)
                except Exception as e:
                    logger.debug(f"解析新浪新闻失败: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"新浪采集失败: {e}")
        
        return news_items


class NewsCollectorManager:
    """新闻采集管理器"""

    def __init__(self):
        self.collectors = {
            'cninfo': CninfoCollector(),
            'cailianpress': CailianpressCollector(),
            'eastmoney': EastmoneyCollector(),
            'sina': SinaCollector(),
        }

    def fetch_all_news(
        self,
        keywords: List[str] = None,
        days: int = 7,
        sources: List[str] = None,
    ) -> List[NewsItem]:
        """
        从所有数据源获取新闻
        
        Args:
            keywords: 关键词列表
            days: 获取最近N天的新闻
            sources: 指定数据源列表，默认为全部
        
        Returns:
            新闻列表
        """
        all_news = []
        
        if sources is None:
            sources = list(self.collectors.keys())
        
        for source in sources:
            if source not in self.collectors:
                logger.warning(f"未知的数据源: {source}")
                continue
            
            try:
                logger.info(f"从 {source} 采集新闻...")
                news = self.collectors[source].fetch_news(keywords=keywords, days=days)
                all_news.extend(news)
                time.sleep(1)  # 避免请求过快
            except Exception as e:
                logger.error(f"从 {source} 采集失败: {e}")
                continue
        
        # 去重
        seen = set()
        unique_news = []
        for news in all_news:
            if news.id not in seen:
                seen.add(news.id)
                unique_news.append(news)
        
        return unique_news

    def fetch_news_by_source(
        self,
        source: str,
        keywords: List[str] = None,
        days: int = 7,
    ) -> List[NewsItem]:
        """从指定数据源获取新闻"""
        if source not in self.collectors:
            logger.error(f"未知的数据源: {source}")
            return []
        
        try:
            return self.collectors[source].fetch_news(keywords=keywords, days=days)
        except Exception as e:
            logger.error(f"从 {source} 采集失败: {e}")
            return []


# 全局采集器实例
_collector_manager = None


def get_collector_manager() -> NewsCollectorManager:
    """获取全局采集器管理器"""
    global _collector_manager
    if _collector_manager is None:
        _collector_manager = NewsCollectorManager()
    return _collector_manager


