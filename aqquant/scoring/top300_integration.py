"""
Top300 评分系统 - 数据集成工具
================================================================
将持仓数据、市场数据、行业数据、题材数据整合到评分系统中
"""

from __future__ import annotations
import pandas as pd
from typing import Dict, List, Tuple, Any, Optional
from aqquant.scoring.top300_scoring_system import Top300ScoringSystem
from aqquant.industry.shenwan import analyze_shenwan_top10


class Top300DataIntegrator:
    """Top300 数据集成器"""
    
    def __init__(self):
        self.system = Top300ScoringSystem()
    
    def integrate(
        self,
        holdings: pd.DataFrame,  # 持仓数据
        market_data: pd.DataFrame,  # 市场快照
        themes_map: Optional[Dict[str, List[str]]] = None,  # 题材映射
        use_shenwan: bool = True,  # 是否使用申万行业数据
    ) -> Dict[str, Any]:
        """
        集成所有数据并生成评分
        
        Args:
            holdings: 持仓数据
                必需列: code, name, holding_pct, holding_days
                可选列: industry
            market_data: 市场快照
                必需列: 代码, 名称, 涨跌幅, 主力净流入, 换手率, 成交额
            themes_map: 题材映射 {code: [theme1, theme2, ...]}
            use_shenwan: 是否使用申万行业数据
        
        Returns:
            {
                "stock_scores": [StockScore, ...],
                "industry_opps": [IndustryOpportunity, ...],
                "theme_opps": [ThemeOpportunity, ...],
                "dataframes": {
                    "stock_scores": DataFrame,
                    "industry_opps": DataFrame,
                    "theme_opps": DataFrame,
                },
                "summary": {...},
                "meta": {...}
            }
        """
        
        # 1. 获取行业数据
        industry_data = self._get_industry_data(use_shenwan)
        
        # 2. 补充持仓的行业信息
        holdings = self._enrich_holdings_with_industry(holdings, market_data, industry_data)
        
        # 3. 补充市场数据的行业信息
        market_data = self._enrich_market_with_industry(market_data, holdings)
        
        # 4. 初始化题材映射
        if themes_map is None:
            themes_map = {}
        
        # 5. 运行评分系统
        result = self.system.score_holdings(
            holdings=holdings,
            market_data=market_data,
            industry_data=industry_data,
            themes_map=themes_map,
        )
        
        # 6. 转换为 DataFrame
        dataframes = self.system.to_dataframes()
        
        # 7. 获取摘要
        summary = self.system.get_summary()
        
        return {
            "stock_scores": result["stock_scores"],
            "industry_opps": result["industry_opps"],
            "theme_opps": result["theme_opps"],
            "dataframes": dataframes,
            "summary": summary,
            "meta": result["meta"],
        }
    
    def _get_industry_data(self, use_shenwan: bool = True) -> pd.DataFrame:
        """获取行业数据"""
        if use_shenwan:
            try:
                result = analyze_shenwan_top10(method="heat")
                industry_data = result.get("industries", pd.DataFrame())
                if not industry_data.empty:
                    return industry_data
            except Exception as e:
                print(f"Warning: Failed to get shenwan data: {e}")
        
        # 如果申万数据获取失败，返回空 DataFrame
        return pd.DataFrame()
    
    def _enrich_holdings_with_industry(
        self,
        holdings: pd.DataFrame,
        market_data: pd.DataFrame,
        industry_data: pd.DataFrame,
    ) -> pd.DataFrame:
        """为持仓数据补充行业信息"""
        holdings = holdings.copy()
        
        # 如果已有 industry 列，直接返回
        if "industry" in holdings.columns:
            return holdings
        
        # 从市场数据中查找行业信息
        if "industry" in market_data.columns:
            market_dict = {}
            for _, row in market_data.iterrows():
                code = str(row.get("代码", "")).strip()
                industry = str(row.get("industry", "")).strip()
                if code and industry:
                    market_dict[code] = industry
            
            holdings["industry"] = holdings["code"].map(
                lambda x: market_dict.get(str(x).strip(), "未分类")
            )
        else:
            holdings["industry"] = "未分类"
        
        return holdings
    
    def _enrich_market_with_industry(
        self,
        market_data: pd.DataFrame,
        holdings: pd.DataFrame,
    ) -> pd.DataFrame:
        """为市场数据补充行业信息"""
        market_data = market_data.copy()
        
        # 如果已有 industry 列，直接返回
        if "industry" in market_data.columns:
            return market_data
        
        # 从持仓数据中查找行业信息
        if "industry" in holdings.columns:
            holdings_dict = {}
            for _, row in holdings.iterrows():
                code = str(row.get("code", "")).strip()
                industry = str(row.get("industry", "")).strip()
                if code and industry:
                    holdings_dict[code] = industry
            
            market_data["industry"] = market_data["代码"].map(
                lambda x: holdings_dict.get(str(x).strip(), "未分类")
            )
        else:
            market_data["industry"] = "未分类"
        
        return market_data


class Top300ReportGenerator:
    """Top300 报告生成器"""
    
    @staticmethod
    def generate_html_report(
        result: Dict[str, Any],
        output_path: str = "top300_report.html",
    ) -> str:
        """生成 HTML 报告"""
        
        summary = result.get("summary", {})
        stock_scores_df = result.get("dataframes", {}).get("stock_scores", pd.DataFrame())
        industry_opps_df = result.get("dataframes", {}).get("industry_opps", pd.DataFrame())
        theme_opps_df = result.get("dataframes", {}).get("theme_opps", pd.DataFrame())
        
        html = """
        <html>
        <head>
            <meta charset="utf-8">
            <title>Top300 评分系统报告</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                h1 { color: #333; border-bottom: 2px solid #0066cc; padding-bottom: 10px; }
                h2 { color: #0066cc; margin-top: 30px; }
                table { border-collapse: collapse; width: 100%; margin: 20px 0; }
                th { background-color: #0066cc; color: white; padding: 10px; text-align: left; }
                td { border: 1px solid #ddd; padding: 8px; }
                tr:nth-child(even) { background-color: #f9f9f9; }
                .summary-box { background-color: #f0f8ff; padding: 15px; border-radius: 5px; margin: 20px 0; }
                .strong { color: #00aa00; font-weight: bold; }
                .warning { color: #ff6600; font-weight: bold; }
                .danger { color: #cc0000; font-weight: bold; }
            </style>
        </head>
        <body>
            <h1>Top300 评分系统报告</h1>
        """
        
        # 摘要
        html += f"""
        <div class="summary-box">
            <h2>评分摘要</h2>
            <p>总持仓数: <strong>{summary.get('total_holdings', 0)}</strong></p>
            <p>平均综合评分: <strong>{summary.get('avg_composite_score', 0):.1f}</strong></p>
            <p>
                强势: <span class="strong">{summary.get('strong_count', 0)}</span> |
                转强/观察: <span class="warning">{summary.get('watch_count', 0)}</span> |
                回避: <span class="danger">{summary.get('avoid_count', 0)}</span>
            </p>
        </div>
        """
        
        # 持仓评分表
        if not stock_scores_df.empty:
            html += "<h2>持仓评分排行</h2>"
            html += stock_scores_df.head(20).to_html(index=False)
        
        # 行业机会表
        if not industry_opps_df.empty:
            html += "<h2>行业机会分析</h2>"
            html += industry_opps_df.to_html(index=False)
        
        # 题材机会表
        if not theme_opps_df.empty:
            html += "<h2>题材热点分析</h2>"
            html += theme_opps_df.to_html(index=False)
        
        html += """
        </body>
        </html>
        """
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        
        return output_path
    
    @staticmethod
    def generate_text_report(result: Dict[str, Any]) -> str:
        """生成文本报告"""
        
        summary = result.get("summary", {})
        stock_scores_df = result.get("dataframes", {}).get("stock_scores", pd.DataFrame())
        industry_opps_df = result.get("dataframes", {}).get("industry_opps", pd.DataFrame())
        theme_opps_df = result.get("dataframes", {}).get("theme_opps", pd.DataFrame())
        
        report = """
╔════════════════════════════════════════════════════════════════════════════╗
║                    Top300 评分系统报告                                      ║
╚════════════════════════════════════════════════════════════════════════════╝

【评分摘要】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
        
        report += f"""
总持仓数:        {summary.get('total_holdings', 0)}
平均综合评分:    {summary.get('avg_composite_score', 0):.1f}
强势持仓:        {summary.get('strong_count', 0)} 只
转强/观察:       {summary.get('watch_count', 0)} 只
回避:            {summary.get('avoid_count', 0)} 只
"""
        
        # 持仓评分 Top 10
        if not stock_scores_df.empty:
            report += """
【持仓评分 Top 10】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
            for i, row in stock_scores_df.head(10).iterrows():
                report += f"""
{i+1}. {row['name']}({row['code']})
   综合评分: {row['composite_score']:.1f} | 信号: {row['signal']}
   行业: {row['industry']} | 持仓占比: {row['holding_pct']:.2%}
   涨跌幅: {row['price_change']:.2f}% | 净流入: {row['inflow']:.2e}
   原因: {row['reason']}
"""
        
        # 行业机会 Top 5
        if not industry_opps_df.empty:
            report += """
【行业机会 Top 5】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
            for i, row in industry_opps_df.head(5).iterrows():
                report += f"""
{i+1}. {row['industry']}
   机会度: {row['opportunity_score']:.1f} | 行业强度: {row['industry_strength']:.1f}
   持仓数: {row['holding_count']} | 持仓权重: {row['holding_weight']:.2%}
   建议: {row['recommendation']}
"""
        
        # 题材热点 Top 5
        if not theme_opps_df.empty:
            report += """
【题材热点 Top 5】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
            for i, row in theme_opps_df.head(5).iterrows():
                report += f"""
{i+1}. {row['theme']}
   机会度: {row['opportunity_score']:.1f} | 题材热度: {row['theme_heat']:.1f}
   持仓数: {row['holding_count']}/{row['related_stocks']} | 持仓权重: {row['holding_weight']:.2%}
   建议: {row['recommendation']}
"""
        
        return report


def example_usage():
    """使用示例"""
    
    # 1. 准备持仓数据
    holdings = pd.DataFrame({
        "code": ["000001", "000002", "000858", "600000"],
        "name": ["平安银行", "万科A", "五粮液", "浦发银行"],
        "holding_pct": [0.05, 0.08, 0.06, 0.04],
        "holding_days": [30, 45, 60, 15],
    })
    
    # 2. 准备市场数据（从 get_spot_cached 获取）
    market_data = pd.DataFrame({
        "代码": ["000001", "000002", "000858", "600000"],
        "名称": ["平安银行", "万科A", "五粮液", "浦发银行"],
        "涨跌幅": [2.5, -1.2, 3.8, 1.5],
        "主力净流入": [1e8, -5e7, 2e8, 5e7],
        "换手率": [0.02, 0.015, 0.025, 0.01],
        "成交额": [5e8, 3e8, 8e8, 2e8],
    })
    
    # 3. 准备题材映射
    themes_map = {
        "000001": ["金融", "大金融"],
        "000002": ["房地产", "大消费"],
        "000858": ["白酒", "消费"],
        "600000": ["金融", "银行"],
    }
    
    # 4. 集成数据并生成评分
    integrator = Top300DataIntegrator()
    result = integrator.integrate(
        holdings=holdings,
        market_data=market_data,
        themes_map=themes_map,
        use_shenwan=True,
    )
    
    # 5. 生成报告
    report = Top300ReportGenerator.generate_text_report(result)
    print(report)
    
    # 6. 导出 Excel
    with pd.ExcelWriter("top300_report.xlsx") as writer:
        result["dataframes"]["stock_scores"].to_excel(writer, sheet_name="持仓评分", index=False)
        result["dataframes"]["industry_opps"].to_excel(writer, sheet_name="行业机会", index=False)
        result["dataframes"]["theme_opps"].to_excel(writer, sheet_name="题材热点", index=False)


if __name__ == "__main__":
    example_usage()

