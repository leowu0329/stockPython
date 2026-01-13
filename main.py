"""
台灣證券交易所 API 主程式
"""
import os
import platform
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from twse_api import TWSEAPI
from technical_analysis import TechnicalAnalysis, analyze_stock

console = Console()


def clear_screen():
    """清除畫面"""
    if platform.system() == "Windows":
        os.system('cls')
    else:
        os.system('clear')


def format_number(value, default="N/A"):
    """
    格式化數值為小數點後兩位
    
    Args:
        value: 要格式化的值
        default: 如果無法格式化時返回的預設值
        
    Returns:
        格式化後的字符串
    """
    if value is None or value == "N/A" or value == "":
        return default
    try:
        num = float(value)
        return f"{num:.2f}"
    except (ValueError, TypeError):
        return str(value) if value != "" else default


def format_percentage(value, default="N/A"):
    """
    格式化百分比為小數點後兩位
    
    Args:
        value: 要格式化的值
        default: 如果無法格式化時返回的預設值
        
    Returns:
        格式化後的百分比字符串（例如：13.91%）
    """
    if value is None or value == "N/A" or value == "":
        return default
    try:
        # 如果已經是百分比字符串，先移除%
        if isinstance(value, str) and "%" in value:
            num = float(value.replace("%", ""))
        else:
            num = float(value)
        return f"{num:.2f}%"
    except (ValueError, TypeError):
        return str(value) if value != "" else default


def load_stock_list(filename: str = "stock_list.txt") -> list:
    """
    從檔案讀取股票代號列表
    
    Args:
        filename: 檔案名稱
        
    Returns:
        股票代號列表
    """
    stock_list = []
    
    if not os.path.exists(filename):
        print(f"警告: 找不到檔案 {filename}")
        return stock_list
    
    try:
        with open(filename, "r", encoding="utf-8") as f:
            for line in f:
                stock_code = line.strip()
                if stock_code and stock_code.isdigit():
                    stock_list.append(stock_code)
        return stock_list
    except Exception as e:
        print(f"讀取檔案錯誤: {str(e)}")
        return stock_list


def display_stock_info(stock_code: str):
    """
    顯示個股資訊（當日詳細資訊）- 使用 Rich 優化
    
    Args:
        stock_code: 股票代號
    """
    console.print(Panel(f"個股資訊查詢: {stock_code}", style="bold blue", title="查詢結果"))
    
    result = TWSEAPI.get_stock_info(stock_code)
    
    if result.get("success"):
        data = result.get("data", [])
        fields = result.get("fields", [])
        
        if data and fields:
            latest_data = data[-1] if data else None
            
            if latest_data:
                # 建立欄位對應字典
                field_map = {}
                for i, field in enumerate(fields):
                    if i < len(latest_data):
                        field_map[field] = latest_data[i]
                
                # 價格資訊表格
                price_table = Table(title="當日價格資訊", box=box.ROUNDED, show_header=True, header_style="bold magenta")
                price_table.add_column("項目", style="cyan", no_wrap=True)
                price_table.add_column("數值", style="green")
                
                date = field_map.get("日期", latest_data[0] if len(latest_data) > 0 else "N/A")
                opening_price = field_map.get("開盤價", latest_data[3] if len(latest_data) > 3 else "N/A")
                highest_price = field_map.get("最高價", latest_data[4] if len(latest_data) > 4 else "N/A")
                lowest_price = field_map.get("最低價", latest_data[5] if len(latest_data) > 5 else "N/A")
                closing_price = field_map.get("收盤價", latest_data[6] if len(latest_data) > 6 else "N/A")
                price_change = field_map.get("漲跌價差", latest_data[7] if len(latest_data) > 7 else "N/A")
                
                price_table.add_row("日期", str(date))
                price_table.add_row("開盤價", format_number(opening_price))
                price_table.add_row("最高價", format_number(highest_price))
                price_table.add_row("最低價", format_number(lowest_price))
                price_table.add_row("收盤價", format_number(closing_price))
                price_table.add_row("漲跌價差", format_number(price_change))
                
                # 計算漲跌幅
                try:
                    if isinstance(closing_price, (int, float)) and isinstance(opening_price, (int, float)):
                        if opening_price > 0:
                            change_pct = ((closing_price - opening_price) / opening_price) * 100
                            change_style = "green" if change_pct >= 0 else "red"
                            price_table.add_row("漲跌幅", f"[{change_style}]{format_percentage(change_pct)}[/]")
                except:
                    pass
                
                console.print(price_table)
                
                # 成交量資訊表格
                volume_table = Table(title="成交量資訊", box=box.ROUNDED, show_header=True, header_style="bold yellow")
                volume_table.add_column("項目", style="cyan", no_wrap=True)
                volume_table.add_column("數值", style="green")
                
                volume = field_map.get("成交股數", latest_data[1] if len(latest_data) > 1 else "N/A")
                amount = field_map.get("成交金額", latest_data[2] if len(latest_data) > 2 else "N/A")
                transactions = field_map.get("成交筆數", latest_data[8] if len(latest_data) > 8 else "N/A")
                
                volume_table.add_row("成交股數", format_number(volume))
                volume_table.add_row("成交金額", format_number(amount))
                volume_table.add_row("成交筆數", format_number(transactions))
                
                console.print(volume_table)
                
                # 最近5筆歷史資料表格
                if len(data) > 1:
                    history_table = Table(title="最近5筆歷史資料", box=box.ROUNDED, show_header=True, header_style="bold blue")
                    history_table.add_column("日期", style="cyan")
                    history_table.add_column("開盤", justify="right", style="green")
                    history_table.add_column("最高", justify="right", style="green")
                    history_table.add_column("最低", justify="right", style="green")
                    history_table.add_column("收盤", justify="right", style="green")
                    history_table.add_column("漲跌", justify="right", style="yellow")
                    history_table.add_column("成交量", justify="right", style="magenta")
                    
                    for row in data[-5:]:
                        if len(row) >= 8:
                            date_str = str(row[0])[:12] if len(str(row[0])) > 12 else str(row[0])
                            history_table.add_row(
                                date_str,
                                format_number(row[3]),
                                format_number(row[4]),
                                format_number(row[5]),
                                format_number(row[6]),
                                format_number(row[7]),
                                format_number(row[1])
                            )
                    
                    console.print(history_table)
        else:
            console.print("[red]無資料[/red]")
    else:
        console.print(Panel(f"[red]錯誤: {result.get('error', '未知錯誤')}[/red]\n[yellow]提示: 可能是非交易日或股票代號錯誤[/yellow]", 
                           title="錯誤", border_style="red"))
    
    console.print()


def display_multiple_stocks_info(stock_codes: list):
    """
    顯示多筆股票資訊（使用 Rich 優化表格）
    
    Args:
        stock_codes: 股票代號列表
    """
    console.print(Panel(f"多筆股票資訊查詢結果 (共 {len(stock_codes)} 筆)", 
                       style="bold blue", title="查詢結果"))
    
    results = TWSEAPI.get_multiple_stocks_info(stock_codes)
    
    # 準備表格資料
    table_data = []
    
    for stock_code in stock_codes:
        result = results.get(stock_code, {})
        
        if result.get("success"):
            data = result.get("data", [])
            if data:
                latest = data[-1]
                table_data.append({
                    "股票代號": stock_code,
                    "日期": latest[0] if len(latest) > 0 else "N/A",
                    "開盤價": format_number(latest[3] if len(latest) > 3 else "N/A"),
                    "最高價": format_number(latest[4] if len(latest) > 4 else "N/A"),
                    "最低價": format_number(latest[5] if len(latest) > 5 else "N/A"),
                    "收盤價": format_number(latest[6] if len(latest) > 6 else "N/A"),
                    "漲跌價差": format_number(latest[7] if len(latest) > 7 else "N/A"),
                    "成交量": format_number(latest[1] if len(latest) > 1 else "N/A"),
                    "成交金額": format_number(latest[2] if len(latest) > 2 else "N/A"),
                    "成交筆數": format_number(latest[8] if len(latest) > 8 else "N/A")
                })
            else:
                table_data.append({
                    "股票代號": stock_code,
                    "日期": "N/A", "開盤價": "N/A", "最高價": "N/A", "最低價": "N/A",
                    "收盤價": "N/A", "漲跌價差": "[yellow]無資料[/yellow]",
                    "成交量": "N/A", "成交金額": "N/A", "成交筆數": "N/A"
                })
        else:
            error_msg = result.get('error', '未知錯誤')
            if len(error_msg) > 20:
                error_msg = error_msg[:17] + "..."
            table_data.append({
                "股票代號": stock_code,
                "日期": "N/A", "開盤價": "N/A", "最高價": "N/A", "最低價": "N/A",
                "收盤價": "N/A", "漲跌價差": f"[red]錯誤: {error_msg}[/red]",
                "成交量": "N/A", "成交金額": "N/A", "成交筆數": "N/A"
            })
    
    # 顯示主要資訊表格
    if table_data:
        main_table = Table(title="主要資訊", box=box.ROUNDED, show_header=True, header_style="bold magenta")
        main_table.add_column("股票代號", style="cyan", no_wrap=True)
        main_table.add_column("日期", style="blue")
        main_table.add_column("開盤", justify="right", style="green")
        main_table.add_column("最高", justify="right", style="green")
        main_table.add_column("最低", justify="right", style="green")
        main_table.add_column("收盤", justify="right", style="green")
        main_table.add_column("漲跌", justify="right", style="yellow")
        main_table.add_column("成交量", justify="right", style="magenta")
        
        for row in table_data:
            change_str = str(row.get("漲跌價差", ""))
            main_table.add_row(
                str(row.get("股票代號", "")),
                str(row.get("日期", ""))[:12],
                str(row.get("開盤價", "")),
                str(row.get("最高價", "")),
                str(row.get("最低價", "")),
                str(row.get("收盤價", "")),
                change_str,
                str(row.get("成交量", ""))
            )
        
        console.print(main_table)
        
        # 成交金額資訊表格
        amount_table = Table(title="成交金額資訊", box=box.ROUNDED, show_header=True, header_style="bold yellow")
        amount_table.add_column("股票代號", style="cyan", no_wrap=True)
        amount_table.add_column("成交金額", justify="right", style="green")
        amount_table.add_column("成交筆數", justify="right", style="blue")
        
        for row in table_data:
            amount_table.add_row(
                str(row.get("股票代號", "")),
                str(row.get("成交金額", "")),
                str(row.get("成交筆數", ""))
            )
        
        console.print(amount_table)
        
        # 統計資訊
        success_count = sum(1 for stock_code in stock_codes 
                          if results.get(stock_code, {}).get("success") and 
                          results.get(stock_code, {}).get("data"))
        error_count = len(stock_codes) - success_count
        
        console.print(Panel(f"[green]成功: {success_count} 筆[/green] | [red]失敗: {error_count} 筆[/red]", 
                           title="統計", border_style="blue"))
    else:
        console.print("[red]無資料可顯示[/red]")
    
    console.print()


def display_technical_analysis(stock_codes: list):
    """
    顯示技術分析結果（使用 Rich 優化表格）
    
    Args:
        stock_codes: 股票代號列表
    """
    console.print(Panel(f"技術分析結果 (共 {len(stock_codes)} 筆股票)", 
                       style="bold blue", title="技術分析"))
    
    results = TWSEAPI.technical_analysis(stock_codes)
    
    # 準備表格資料
    table_data = []
    
    for stock_code in stock_codes:
        result = results.get(stock_code, {})
        
        if result.get("success"):
            sma = result.get('sma', {})
            kd = result.get('kd', {})
            rsi = result.get('rsi', {})
            macd = result.get('macd', {})
            volume = result.get('volume', {})
            
            table_data.append({
                "股票代號": stock_code,
                "目前價格": format_number(result.get('current_price', 'N/A')),
                "SMA5": format_number(sma.get('sma5', 'N/A')),
                "SMA10": format_number(sma.get('sma10', 'N/A')),
                "SMA20": format_number(sma.get('sma20', 'N/A')),
                "KD_K": format_number(kd.get('k', 'N/A')),
                "KD_D": format_number(kd.get('d', 'N/A')),
                "KD訊號": kd.get('signal', 'N/A'),
                "RSI": format_number(rsi.get('value', 'N/A')),
                "RSI訊號": rsi.get('signal', 'N/A'),
                "MACD": format_number(macd.get('macd', 'N/A')),
                "MACD訊號": macd.get('macd_signal', 'N/A'),
                "成交量趨勢": volume.get('volume_trend', 'N/A'),
                "成交量比率": format_number(volume.get('volume_ratio', 'N/A')),
                "價格變化率": format_percentage(volume.get('price_change', 'N/A'))
            })
        else:
            error_msg = result.get('error', '未知錯誤')
            if len(error_msg) > 25:
                error_msg = error_msg[:22] + "..."
            table_data.append({
                "股票代號": stock_code,
                "目前價格": "N/A", "SMA5": "N/A", "SMA10": "N/A", "SMA20": "N/A",
                "KD_K": "N/A", "KD_D": "N/A", "KD訊號": f"[red]錯誤: {error_msg}[/red]",
                "RSI": "N/A", "RSI訊號": "N/A", "MACD": "N/A", "MACD訊號": "N/A",
                "成交量趨勢": "N/A", "成交量比率": "N/A", "價格變化率": "N/A"
            })
    
    # 顯示主要技術指標表格
    if table_data:
        main_table = Table(title="主要技術指標", box=box.ROUNDED, show_header=True, header_style="bold magenta")
        main_table.add_column("股票代號", style="cyan", no_wrap=True)
        main_table.add_column("目前價格", justify="right", style="green")
        main_table.add_column("SMA5", justify="right", style="blue")
        main_table.add_column("SMA10", justify="right", style="blue")
        main_table.add_column("SMA20", justify="right", style="blue")
        main_table.add_column("KD_K", justify="right", style="yellow")
        main_table.add_column("KD_D", justify="right", style="yellow")
        main_table.add_column("KD訊號", style="magenta")
        main_table.add_column("RSI", justify="right", style="green")
        main_table.add_column("RSI訊號", style="cyan")
        
        for row in table_data:
            main_table.add_row(
                str(row.get("股票代號", "")),
                str(row.get("目前價格", "")),
                str(row.get("SMA5", "")),
                str(row.get("SMA10", "")),
                str(row.get("SMA20", "")),
                str(row.get("KD_K", "")),
                str(row.get("KD_D", "")),
                str(row.get("KD訊號", "")),
                str(row.get("RSI", "")),
                str(row.get("RSI訊號", ""))
            )
        
        console.print(main_table)
        
        # MACD 和成交量分析表格
        macd_table = Table(title="MACD 指標與成交量分析", box=box.ROUNDED, show_header=True, header_style="bold yellow")
        macd_table.add_column("股票代號", style="cyan", no_wrap=True)
        macd_table.add_column("MACD", justify="right", style="green")
        macd_table.add_column("MACD訊號", style="magenta")
        macd_table.add_column("成交量趨勢", style="blue")
        macd_table.add_column("成交量比率", justify="right", style="yellow")
        macd_table.add_column("價格變化率", justify="right", style="cyan")
        
        for row in table_data:
            price_change = str(row.get("價格變化率", ""))
            # 根據正負值設定顏色
            if "%" in price_change and price_change != "N/A" and price_change != "N/A%":
                try:
                    pct = float(price_change.replace("%", ""))
                    price_change_style = "[green]" if pct >= 0 else "[red]"
                    price_change = f"{price_change_style}{price_change}[/]"
                except:
                    pass
            
            macd_table.add_row(
                str(row.get("股票代號", "")),
                str(row.get("MACD", "")),
                str(row.get("MACD訊號", "")),
                str(row.get("成交量趨勢", "")),
                str(row.get("成交量比率", "")),
                price_change
            )
        
        console.print(macd_table)
        
        # 統計資訊
        success_count = sum(1 for stock_code in stock_codes 
                          if results.get(stock_code, {}).get("success"))
        error_count = len(stock_codes) - success_count
        
        console.print(Panel(f"[green]成功: {success_count} 筆[/green] | [red]失敗: {error_count} 筆[/red]", 
                           title="統計", border_style="blue"))
    else:
        console.print("[red]無資料可顯示[/red]")
    
    console.print()


def display_comprehensive_analysis(stock_codes: list):
    """
    顯示完整技術分析結果（含綜合評分）- 使用 Rich 列表表格顯示
    
    Args:
        stock_codes: 股票代號列表
    """
    console.print(Panel(f"完整技術分析 (含綜合評分) - 共 {len(stock_codes)} 筆股票", 
                       style="bold blue", title="完整技術分析"))
    
    # 準備表格資料
    table_data = []
    
    for stock_code in stock_codes:
        analyzer = TechnicalAnalysis(stock_code)
        result = analyzer.analyze()
        
        if result.get("success"):
            indicators = result.get("indicators", {})
            score = result.get("comprehensive_score", {})
            summary = result.get("summary", {})
            
            scores = score.get("scores", {})
            
            table_data.append({
                "股票代號": stock_code,
                "目前價格": format_number(result.get('current_price', 'N/A')),
                "綜合評分": format_number(score.get('total_score', 'N/A')),
                "評級": score.get('rating', 'N/A'),
                "KD評分": format_number(scores.get('kd', 'N/A')),
                "RSI評分": format_number(scores.get('rsi', 'N/A')),
                "MACD評分": format_number(scores.get('macd', 'N/A')),
                "成交量評分": format_number(scores.get('volume', 'N/A')),
                "SMA評分": format_number(scores.get('sma', 'N/A')),
                "KD訊號": summary.get('kd_signal', 'N/A'),
                "RSI訊號": summary.get('rsi_signal', 'N/A'),
                "MACD訊號": summary.get('macd_signal', 'N/A'),
                "成交量趨勢": summary.get('volume_trend', 'N/A'),
                "SMA趨勢": summary.get('sma_trend', 'N/A')
            })
        else:
            error_msg = result.get('error', '未知錯誤')
            if len(error_msg) > 25:
                error_msg = error_msg[:22] + "..."
            table_data.append({
                "股票代號": stock_code,
                "目前價格": "N/A",
                "綜合評分": "N/A",
                "評級": f"[red]錯誤[/red]",
                "KD評分": "N/A",
                "RSI評分": "N/A",
                "MACD評分": "N/A",
                "成交量評分": "N/A",
                "SMA評分": "N/A",
                "KD訊號": f"[red]{error_msg}[/red]",
                "RSI訊號": "N/A",
                "MACD訊號": "N/A",
                "成交量趨勢": "N/A",
                "SMA趨勢": "N/A"
            })
    
    # 顯示綜合評分表格
    if table_data:
        score_table = Table(title="綜合評分與各項指標評分", box=box.ROUNDED, show_header=True, header_style="bold magenta")
        score_table.add_column("股票代號", style="cyan", no_wrap=True)
        score_table.add_column("目前價格", justify="right", style="green")
        score_table.add_column("綜合評分", justify="right", style="bold yellow")
        score_table.add_column("評級", style="bold cyan")
        score_table.add_column("KD", justify="right", style="blue")
        score_table.add_column("RSI", justify="right", style="blue")
        score_table.add_column("MACD", justify="right", style="blue")
        score_table.add_column("成交量", justify="right", style="blue")
        score_table.add_column("SMA", justify="right", style="blue")
        
        for row in table_data:
            total_score = row.get("綜合評分", "N/A")
            # 根據評分設定顏色
            if total_score != "N/A":
                try:
                    score_value = float(total_score)
                    if score_value >= 70:
                        total_score_str = f"[green]{format_number(score_value)}[/green]"
                    elif score_value >= 60:
                        total_score_str = f"[yellow]{format_number(score_value)}[/yellow]"
                    elif score_value >= 50:
                        total_score_str = f"[white]{format_number(score_value)}[/white]"
                    else:
                        total_score_str = f"[red]{format_number(score_value)}[/red]"
                except (ValueError, TypeError):
                    total_score_str = str(total_score)
            else:
                total_score_str = str(total_score)
            
            score_table.add_row(
                str(row.get("股票代號", "")),
                str(row.get("目前價格", "")),
                total_score_str,
                str(row.get("評級", "")),
                str(row.get("KD評分", "")),
                str(row.get("RSI評分", "")),
                str(row.get("MACD評分", "")),
                str(row.get("成交量評分", "")),
                str(row.get("SMA評分", ""))
            )
        
        console.print(score_table)
        
        # 顯示訊號分析表格
        signal_table = Table(title="技術指標訊號分析", box=box.ROUNDED, show_header=True, header_style="bold yellow")
        signal_table.add_column("股票代號", style="cyan", no_wrap=True)
        signal_table.add_column("KD訊號", style="magenta")
        signal_table.add_column("RSI訊號", style="magenta")
        signal_table.add_column("MACD訊號", style="magenta")
        signal_table.add_column("成交量趨勢", style="blue")
        signal_table.add_column("SMA趨勢", style="green")
        
        for row in table_data:
            signal_table.add_row(
                str(row.get("股票代號", "")),
                str(row.get("KD訊號", "")),
                str(row.get("RSI訊號", "")),
                str(row.get("MACD訊號", "")),
                str(row.get("成交量趨勢", "")),
                str(row.get("SMA趨勢", ""))
            )
        
        console.print(signal_table)
        
        # 統計資訊
        success_count = sum(1 for row in table_data if row.get("評級", "") != "N/A" and "錯誤" not in str(row.get("評級", "")))
        error_count = len(table_data) - success_count
        
        console.print(Panel(f"[green]成功: {success_count} 筆[/green] | [red]失敗: {error_count} 筆[/red]", 
                           title="統計", border_style="blue"))
    else:
        console.print("[red]無資料可顯示[/red]")
    
    console.print()


def main():
    """主程式"""
    stock_list = load_stock_list()
    
    # 初始清除畫面
    clear_screen()
    
    while True:
        # 顯示主選單
        menu_text = """
[bold cyan]1.[/bold cyan] 個股資訊
[bold cyan]2.[/bold cyan] 多筆股票資訊
[bold cyan]3.[/bold cyan] 技術分析 (KD/RSI/MACD/成交量分析)
[bold cyan]4.[/bold cyan] 匯出 Excel
[bold red]0.[/bold red] 離開
"""
        console.print(Panel(menu_text, title="[bold blue]台灣證券交易所 API 主選單[/bold blue]", 
                           border_style="blue", title_align="center"))
        
        choice = input("\n請選擇功能 (0-4): ").strip()
        
        # 選擇功能後清除畫面
        clear_screen()
        
        if choice == "0":
            console.print(Panel("[bold green]感謝使用，再見！[/bold green]", 
                               title="再見", border_style="green"))
            break
        elif choice == "1":
            stock_code = input("請輸入股票代號: ").strip()
            if stock_code:
                clear_screen()
                display_stock_info(stock_code)
            else:
                console.print("[red]股票代號不能為空！[/red]")
        elif choice == "2":
            if stock_list:
                clear_screen()
                console.print(f"[cyan]從 stock_list.txt 讀取的股票代號: {', '.join(stock_list)}[/cyan]\n")
                display_multiple_stocks_info(stock_list)
            else:
                console.print("[yellow]stock_list.txt 檔案中沒有股票代號！[/yellow]")
        elif choice == "3":
            if stock_list:
                # 先顯示模式選擇
                console.print(f"[cyan]從 stock_list.txt 讀取的股票代號: {', '.join(stock_list)}[/cyan]")
                mode_text = """
[bold cyan]1.[/bold cyan] 快速分析（基本指標）
[bold cyan]2.[/bold cyan] 完整分析（含綜合評分）
"""
                console.print(Panel(mode_text, title="選擇分析模式", border_style="yellow"))
                mode = input("請選擇 (1-2，預設1): ").strip() or "1"
                
                # 選擇模式後清除畫面
                clear_screen()
                
                if mode == "2":
                    display_comprehensive_analysis(stock_list)
                else:
                    display_technical_analysis(stock_list)
            else:
                console.print("[yellow]stock_list.txt 檔案中沒有股票代號！[/yellow]")
        elif choice == "4":
            if stock_list:
                clear_screen()
                from excel_export import ExcelExporter
                console.print("[yellow]正在匯出 Excel...[/yellow]")
                filename = ExcelExporter.export_multiple_stocks(stock_list)
                console.print(Panel(f"[green]已匯出到: {filename}[/green]", 
                                   title="匯出成功", border_style="green"))
            else:
                console.print("[yellow]stock_list.txt 檔案中沒有股票代號！[/yellow]")
        else:
            console.print("[red]無效的選擇，請重新輸入！[/red]")
        
        # 按下 Enter 後清除畫面
        input("\n按 Enter 鍵返回主選單...")
        clear_screen()


if __name__ == "__main__":
    main()
