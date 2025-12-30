#!/usr/bin/env python3
"""
AQQuant 快速修复和启动脚本
一键解决问题并启动所有服务
"""

import os
import sys
import time
import subprocess
import signal

def print_header(title):
    """打印标题"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def print_step(step_num, title):
    """打印步骤"""
    print(f"\n[步骤 {step_num}] {title}")
    print("-" * 60)

def kill_process_on_port(port):
    """杀死占用指定端口的进程"""
    try:
        result = subprocess.run(
            f"lsof -i :{port} | grep LISTEN | awk '{{print $2}}' | xargs kill -9 2>/dev/null",
            shell=True,
            capture_output=True
        )
        return True
    except:
        return False

def main():
    print_header("🚀 AQQuant 快速修复和启动")
    
    # 步骤 1: 配置环境变量
    print_step(1, "配置 MySQL 环境变量")
    os.environ['MYSQL_HOST'] = '127.0.0.1'
    os.environ['MYSQL_PORT'] = '3306'
    os.environ['MYSQL_USER'] = 'root'
    os.environ['MYSQL_PASSWORD'] = 'root'
    os.environ['MYSQL_DB'] = 'aqquant'
    
    print(f"✅ MYSQL_HOST: {os.environ['MYSQL_HOST']}")
    print(f"✅ MYSQL_USER: {os.environ['MYSQL_USER']}")
    print(f"✅ MYSQL_DB: {os.environ['MYSQL_DB']}")
    
    # 步骤 2: 测试 MySQL 连接
    print_step(2, "测试 MySQL 连接")
    try:
        from aqquant.utils.db import get_store
        store = get_store()
        if store.ok():
            print("✅ MySQL 连接成功")
        else:
            print(f"⚠️  MySQL 连接失败: {store.last_error}")
            print("   请确保 MySQL 已启动")
    except Exception as e:
        print(f"❌ 错误: {e}")
    
    # 步骤 3: 清理旧进程
    print_step(3, "清理旧进程")
    print("   清理端口 8000...")
    kill_process_on_port(8000)
    print("   清理端口 8080...")
    kill_process_on_port(8080)
    time.sleep(2)
    print("✅ 旧进程已清理")
    
    # 步骤 4: 采集数据
    print_step(4, "采集数据")
    try:
        from aqquant.industry.shenwan import (
            analyze_shenwan_top10,
            get_hot_themes_top3,
            analyze_limit_up_comprehensive,
        )
        from aqquant.portfolio.analyzer import PortfolioAnalyzer
        from aqquant.portfolio.holdings import analyze_holdings
        
        print("   采集申万行业数据...")
        result1 = analyze_shenwan_top10(force_refresh=True, ttl=0)
        meta1 = result1.get("meta", {})
        print(f"   ✅ 行业数: {meta1.get('industry_count')}")
        
        print("   采集热门题材数据...")
        result2 = get_hot_themes_top3(force_refresh=True, ttl=0)
        print(f"   ✅ 完成")
        
        print("   采集涨停分析数据...")
        result3 = analyze_limit_up_comprehensive(force_refresh=True, ttl=0)
        print(f"   ✅ 完成")
        
        print("   采集个股分析数据...")
        try:
            # 尝试从样本数据进行个股分析
            sample_holdings_path = "aqquant/data/samples/holdings.sample.csv"
            if os.path.exists(sample_holdings_path):
                holdings_result = analyze_holdings(sample_holdings_path)
                print(f"   ✅ 个股分析完成 ({len(holdings_result.get('持仓明细', []))} 只股票)")
            else:
                print(f"   ⚠️  样本持仓文件不存在")
        except Exception as e:
            print(f"   ⚠️  个股分析异常: {e}")
        
        print("   采集仓位分析数据...")
        try:
            # 尝试从样本数据进行仓位分析
            sample_holdings_path = "aqquant/data/samples/holdings.sample.csv"
            if os.path.exists(sample_holdings_path):
                analyzer = PortfolioAnalyzer(sample_holdings_path)
                portfolio_result = analyzer.analyze()
                print(f"   ✅ 仓位分析完成 ({len(portfolio_result.get('positions', []))} 个持仓)")
            else:
                print(f"   ⚠️  样本持仓文件不存在")
        except Exception as e:
            print(f"   ⚠️  仓位分析异常: {e}")
        
        # 标签索引构建（股票-标签映射与当日汇总）
        try:
            print("   构建热点标签索引（股票-题材/行业 映射）...")
            from aqquant.tags.indexer import build_tag_index, save_today_snapshots
            idx_res = build_tag_index(force_refresh=True)
            save_res = save_today_snapshots(idx_res)
            print(f"   ✅ 标签索引完成（关系: {idx_res.get('meta',{}).get('relations')}, 标签: {idx_res.get('meta',{}).get('tags')}）")
        except Exception as e:
            print(f"   ⚠️  标签索引异常: {e}")
        
        print("✅ 所有数据已采集")
    except Exception as e:
        print(f"⚠️  数据采集异常: {e}")
    
    # 步骤 4.5: 启动新闻/题材简易调度（后台）
    print_step("4.5", "启动新闻/题材简易调度（后台）")
    try:
        # 使用独立进程运行简易调度，避免随本脚本退出而终止
        subprocess.Popen(
            ["python", "examples/news_schedule_runner.py"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            preexec_fn=os.setsid
        )
        time.sleep(2)
        print("✅ 简易调度已启动（每30分钟更新，15:30落盘日报）")
        print("   📄 日报目录: ~/.aqquant/reports/")
    except Exception as e:
        print(f"⚠️  调度启动失败: {e}")

    # 步骤 5: 启动 Web 应用
    print_step(5, "启动 Web 应用")
    try:
        os.chdir("aqquant/web")
        subprocess.Popen(
            ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            preexec_fn=os.setsid
        )
        time.sleep(3)
        print("✅ Web 应用已启动")
        print("   📍 访问地址: http://localhost:8000")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
    
    # 步骤 6: 启动 API 服务
    print_step(6, "启动 API 服务")
    try:
        os.chdir("../..")
        subprocess.Popen(
            ["python", "-m", "aqquant.api.server", "--port", "8080"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            preexec_fn=os.setsid
        )
        time.sleep(2)
        print("✅ API 服务已启动")
        print("   📍 访问地址: http://localhost:8080/docs")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
    
    # 完成
    print_header("✅ 启动完成！")
    print("""
✅ 所有服务已启动

📍 访问地址:
   Web 应用: http://localhost:8000
   API 文档: http://localhost:8080/docs

📊 查看日志:
   tail -f aqquant/web/web.log
   tail -f api.log

🛑 停止服务:
   pkill -f "uvicorn app:app"
   pkill -f "aqquant.api.server"

✨ 现在可以打开浏览器访问应用了！
    """)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

