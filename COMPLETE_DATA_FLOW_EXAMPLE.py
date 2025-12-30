#!/usr/bin/env python3
"""
完整示例：数据库 → API → Web 页面的数据流

这个示例展示了如何：
1. 从网络采集数据
2. 保存到 MySQL 数据库
3. 通过 API 提供数据
4. 在 Web 页面上显示数据
"""

import pandas as pd
from datetime import datetime
from typing import Dict, List, Any
import json


# ============================================================================
# 第一步：数据采集层 - 从网络获取数据并保存到数据库
# ============================================================================

class DataCollector:
    """数据采集器 - 从网络获取数据"""
    
    def __init__(self):
        from aqquant.utils.db import get_store
        self.store = get_store()
    
    def fetch_industries_from_network(self) -> pd.DataFrame:
        """
        从网络获取申万行业数据
        实际项目中这里会调用真实的数据源 API
        """
        # 示例数据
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
        return pd.DataFrame(data)
    
    def fetch_leaders_from_network(self) -> pd.DataFrame:
        """获取行业龙头股"""
        data = {
            "行业": ["房地产", "房地产", "银行", "银行", "电气设备"],
            "代码": ["000002", "000858", "601988", "601398", "300124"],
            "名称": ["万科A", "五粮液", "银行A", "工商银行", "迪威迅"],
            "涨跌幅": [2.8, 3.2, 1.5, 1.2, 3.5],
            "主力净流入": [5.2e7, 6.8e7, 3.2e7, 2.1e7, 4.5e7],
        }
        return pd.DataFrame(data)
    
    def save_to_database(self, table_name: str, df: pd.DataFrame) -> bool:
        """保存数据到数据库"""
        if not self.store.ok():
            print(f"❌ 数据库连接失败: {self.store.last_error}")
            return False
        
        success = self.store.save_df(table_name, df, mode="replace")
        if success:
            print(f"✅ 已保存 {len(df)} 条数据到表 {table_name}")
        else:
            print(f"❌ 保存失败: {self.store.last_error}")
        
        return success
    
    def collect_all(self) -> Dict[str, pd.DataFrame]:
        """采集所有数据"""
        print("\n[采集层] 开始采集数据...")
        
        # 采集行业数据
        industries_df = self.fetch_industries_from_network()
        self.save_to_database("shenwan_top10", industries_df)
        
        # 采集龙头股数据
        leaders_df = self.fetch_leaders_from_network()
        self.save_to_database("shenwan_leaders", leaders_df)
        
        print("[采集层] 数据采集完成\n")
        
        return {
            "industries": industries_df,
            "leaders": leaders_df,
        }


# ============================================================================
# 第二步：数据库层 - 从数据库读取数据
# ============================================================================

class DatabaseLayer:
    """数据库层 - 提供数据查询接口"""
    
    def __init__(self):
        from aqquant.utils.db import get_store
        self.store = get_store()
    
    def get_industries(self, limit: int = None) -> pd.DataFrame:
        """获取行业数据"""
        if not self.store.ok():
            print(f"❌ 数据库连接失败: {self.store.last_error}")
            return pd.DataFrame()
        
        df = self.store.load_df("shenwan_top10", limit=limit)
        print(f"[数据库] 从 shenwan_top10 读取 {len(df)} 条数据")
        return df
    
    def get_leaders(self, limit: int = None) -> pd.DataFrame:
        """获取龙头股数据"""
        if not self.store.ok():
            return pd.DataFrame()
        
        df = self.store.load_df("shenwan_leaders", limit=limit)
        print(f"[数据库] 从 shenwan_leaders 读取 {len(df)} 条数据")
        return df
    
    def get_industry_details(self, industry_name: str) -> pd.DataFrame:
        """获取特定行业的详情"""
        df = self.get_leaders()
        if df.empty:
            return pd.DataFrame()
        
        return df[df["行业"] == industry_name]


# ============================================================================
# 第三步：API 层 - 提供 HTTP 接口
# ============================================================================

class APILayer:
    """API 层 - 提供 RESTful 接口"""
    
    def __init__(self):
        self.db = DatabaseLayer()
    
    def df_to_json(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """将 DataFrame 转换为 JSON 格式"""
        if df.empty:
            return []
        
        result = []
        for _, row in df.iterrows():
            row_dict = {}
            for col, val in row.items():
                # 处理 NaN 值
                if pd.isna(val):
                    row_dict[col] = None
                # 处理数值格式化
                elif isinstance(val, float):
                    row_dict[col] = round(val, 2)
                else:
                    row_dict[col] = str(val)
            result.append(row_dict)
        
        return result
    
    def get_industries_api(self) -> Dict[str, Any]:
        """API: GET /api/industries"""
        print("\n[API] 处理请求: GET /api/industries")
        
        df = self.db.get_industries()
        
        response = {
            "code": 0,
            "message": "success",
            "data": self.df_to_json(df),
            "timestamp": datetime.now().isoformat(),
            "count": len(df),
        }
        
        print(f"[API] 返回 {len(df)} 条数据\n")
        return response
    
    def get_leaders_api(self) -> Dict[str, Any]:
        """API: GET /api/leaders"""
        print("\n[API] 处理请求: GET /api/leaders")
        
        df = self.db.get_leaders()
        
        response = {
            "code": 0,
            "message": "success",
            "data": self.df_to_json(df),
            "timestamp": datetime.now().isoformat(),
            "count": len(df),
        }
        
        print(f"[API] 返回 {len(df)} 条数据\n")
        return response
    
    def get_industry_detail_api(self, industry_name: str) -> Dict[str, Any]:
        """API: GET /api/industry/{industry_name}"""
        print(f"\n[API] 处理请求: GET /api/industry/{industry_name}")
        
        df = self.db.get_industry_details(industry_name)
        
        response = {
            "code": 0,
            "message": "success",
            "data": self.df_to_json(df),
            "timestamp": datetime.now().isoformat(),
            "count": len(df),
        }
        
        print(f"[API] 返回 {len(df)} 条数据\n")
        return response


# ============================================================================
# 第四步：Web 应用层 - 渲染 HTML 页面
# ============================================================================

class WebLayer:
    """Web 应用层 - 渲染 HTML 页面"""
    
    def __init__(self):
        self.api = APILayer()
    
    def render_industries_page(self) -> str:
        """渲染行业列表页面"""
        print("\n[Web] 渲染页面: 行业列表")
        
        # 从 API 获取数据
        api_response = self.api.get_industries_api()
        industries = api_response["data"]
        
        # 生成 HTML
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
        tr:nth-child(even) { background-color: #f2f2f2; }
        .positive { color: green; }
        .negative { color: red; }
    </style>
</head>
<body>
    <h1>申万行业 Top10 分析</h1>
    <p>更新时间: """ + api_response["timestamp"] + """</p>
    
    <table>
        <thead>
            <tr>
                <th>行业</th>
                <th>平均涨跌幅</th>
                <th>上涨家数</th>
                <th>下跌家数</th>
                <th>涨停家数</th>
                <th>净流入</th>
                <th>热度评分</th>
            </tr>
        </thead>
        <tbody>
"""
        
        # 添加数据行
        for industry in industries:
            html += f"""
            <tr>
                <td>{industry.get('行业', '-')}</td>
                <td class="{'positive' if industry.get('平均涨跌幅', 0) > 0 else 'negative'}">
                    {industry.get('平均涨跌幅', '-')}%
                </td>
                <td>{industry.get('上涨家数', '-')}</td>
                <td>{industry.get('下跌家数', '-')}</td>
                <td>{industry.get('涨停家数', '-')}</td>
                <td>{industry.get('净流入', '-')}</td>
                <td>{industry.get('热度评分', '-')}</td>
            </tr>
"""
        
        html += """
        </tbody>
    </table>
    
    <h2>龙头股</h2>
    <div id="leaders"></div>
    
    <script>
        // 动态加载龙头股数据
        fetch('/api/leaders')
            .then(res => res.json())
            .then(data => {
                const leaders = data.data;
                let html = '<table><thead><tr><th>行业</th><th>代码</th><th>名称</th><th>涨跌幅</th><th>主力净流入</th></tr></thead><tbody>';
                leaders.forEach(leader => {
                    html += `<tr>
                        <td>${leader.行业}</td>
                        <td>${leader.代码}</td>
                        <td>${leader.名称}</td>
                        <td>${leader.涨跌幅}%</td>
                        <td>${leader.主力净流入}</td>
                    </tr>`;
                });
                html += '</tbody></table>';
                document.getElementById('leaders').innerHTML = html;
            });
    </script>
</body>
</html>
"""
        
        print("[Web] 页面渲染完成\n")
        return html


# ============================================================================
# 第五步：完整演示
# ============================================================================

def main():
    """完整数据流演示"""
    
    print("=" * 70)
    print("  数据库 → API → Web 页面 完整数据流演示")
    print("=" * 70)
    
    # 步骤 1: 采集数据并保存到数据库
    print("\n【步骤 1】数据采集层")
    print("-" * 70)
    collector = DataCollector()
    data = collector.collect_all()
    
    # 步骤 2: 从数据库读取数据
    print("\n【步骤 2】数据库层")
    print("-" * 70)
    db = DatabaseLayer()
    industries_df = db.get_industries()
    leaders_df = db.get_leaders()
    
    # 步骤 3: API 层处理请求
    print("\n【步骤 3】API 层")
    print("-" * 70)
    api = APILayer()
    
    # API 请求 1: 获取行业数据
    industries_response = api.get_industries_api()
    print("API 响应:")
    print(json.dumps(industries_response, indent=2, ensure_ascii=False))
    
    # API 请求 2: 获取龙头股数据
    leaders_response = api.get_leaders_api()
    print("API 响应:")
    print(json.dumps(leaders_response, indent=2, ensure_ascii=False))
    
    # API 请求 3: 获取特定行业详情
    detail_response = api.get_industry_detail_api("房地产")
    print("API 响应:")
    print(json.dumps(detail_response, indent=2, ensure_ascii=False))
    
    # 步骤 4: Web 应用渲染页面
    print("\n【步骤 4】Web 应用层")
    print("-" * 70)
    web = WebLayer()
    html = web.render_industries_page()
    
    # 保存 HTML 到文件
    with open("output.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("✅ HTML 页面已保存到 output.html")
    
    # 步骤 5: 总结
    print("\n【步骤 5】完整数据流总结")
    print("-" * 70)
    print("""
    数据流：
    1. 数据采集层 → 从网络获取数据，保存到 MySQL 数据库
    2. 数据库层   → 从 MySQL 读取数据
    3. API 层     → 接收 HTTP 请求，返回 JSON 数据
    4. Web 层     → 调用 API 获取数据，渲染 HTML 页面
    5. 浏览器     → 显示 HTML 页面，用户看到最终结果
    
    关键点：
    ✅ 数据采集后保存到数据库
    ✅ API 从数据库读取数据
    ✅ Web 应用调用 API 或直接从数据库读取
    ✅ 前端通过 HTML/JavaScript 显示数据
    """)
    
    print("=" * 70)
    print("  演示完成！")
    print("=" * 70)


if __name__ == "__main__":
    main()


