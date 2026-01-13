"""
技術分析模組使用範例
"""
from technical_analysis import TechnicalAnalysis, analyze_stock, analyze_multiple_stocks


def example_single_stock():
    """單一股票分析範例"""
    print("=" * 70)
    print("範例 1: 單一股票完整技術分析")
    print("=" * 70)
    
    # 建立分析物件
    analyzer = TechnicalAnalysis("2330")
    
    # 執行分析
    result = analyzer.analyze()
    
    if result.get("success"):
        # 顯示完整報告
        print(analyzer.get_report())
        
        # 或取得特定指標
        indicators = result.get("indicators", {})
        print(f"\nKD K值: {indicators.get('kd', {}).get('k')}")
        print(f"RSI值: {indicators.get('rsi', {}).get('value')}")
        print(f"MACD: {indicators.get('macd', {}).get('macd')}")
        
        # 綜合評分
        score = result.get("comprehensive_score", {})
        print(f"\n綜合評分: {score.get('total_score')}/100")
        print(f"評級: {score.get('rating')}")
    else:
        print(f"錯誤: {result.get('error')}")


def example_quick_analysis():
    """快速分析範例"""
    print("\n" + "=" * 70)
    print("範例 2: 快速分析")
    print("=" * 70)
    
    result = analyze_stock("2317")
    
    if result.get("success"):
        summary = result.get("summary", {})
        print(f"KD訊號: {summary.get('kd_signal')}")
        print(f"RSI訊號: {summary.get('rsi_signal')}")
        print(f"MACD訊號: {summary.get('macd_signal')}")
        print(f"整體評級: {result.get('comprehensive_score', {}).get('rating')}")


def example_multiple_stocks():
    """多筆股票分析範例"""
    print("\n" + "=" * 70)
    print("範例 3: 多筆股票批量分析")
    print("=" * 70)
    
    stock_codes = ["2330", "2317", "2454"]
    results = analyze_multiple_stocks(stock_codes)
    
    for stock_code, result in results.items():
        if result.get("success"):
            score = result.get("comprehensive_score", {})
            print(f"\n{stock_code}: 評分 {score.get('total_score')}/100 - {score.get('rating')}")
        else:
            print(f"\n{stock_code}: 錯誤 - {result.get('error')}")


def example_custom_analysis():
    """自訂分析範例"""
    print("\n" + "=" * 70)
    print("範例 4: 自訂分析參數")
    print("=" * 70)
    
    analyzer = TechnicalAnalysis("2330")
    
    if analyzer.fetch_data():
        # 自訂參數計算指標
        k_values, d_values = analyzer.calculate_kd(period=14)  # 使用14日週期
        rsi_values = analyzer.calculate_rsi(period=21)  # 使用21日週期
        macd_line, signal_line, histogram = analyzer.calculate_macd(fast=12, slow=26, signal=9)
        
        print(f"KD (14日) - K: {k_values[-1] if k_values else 'N/A'}, D: {d_values[-1] if d_values else 'N/A'}")
        print(f"RSI (21日): {rsi_values[-1] if rsi_values else 'N/A'}")
        print(f"MACD: {macd_line[-1] if macd_line else 'N/A'}")


if __name__ == "__main__":
    # 執行範例
    example_single_stock()
    example_quick_analysis()
    example_multiple_stocks()
    example_custom_analysis()
