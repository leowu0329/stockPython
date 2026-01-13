"""
Excel 匯出模組 - 多股同時輸出 Excel
"""
import pandas as pd
from datetime import datetime
from typing import List, Dict
from twse_api import TWSEAPI


class ExcelExporter:
    """Excel 匯出類別"""
    
    @staticmethod
    def export_multiple_stocks(stock_codes: List[str], filename: str = None) -> str:
        """
        匯出多筆股票的技術分析資料到 Excel
        
        Args:
            stock_codes: 股票代號列表
            filename: 輸出檔案名稱，如果為 None 則自動產生
            
        Returns:
            輸出檔案路徑
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"stock_analysis_{timestamp}.xlsx"
        
        # 準備資料
        all_data = []
        
        for stock_code in stock_codes:
            indicators = TWSEAPI.get_technical_indicators(stock_code)
            
            if indicators.get("success"):
                row = {
                    "股票代號": stock_code,
                    "目前價格": indicators.get("current_price", ""),
                    "SMA5": indicators.get("sma", {}).get("sma5", ""),
                    "SMA10": indicators.get("sma", {}).get("sma10", ""),
                    "SMA20": indicators.get("sma", {}).get("sma20", ""),
                    "KD_K": indicators.get("kd", {}).get("k", ""),
                    "KD_D": indicators.get("kd", {}).get("d", ""),
                    "KD訊號": indicators.get("kd", {}).get("signal", ""),
                    "RSI": indicators.get("rsi", {}).get("value", ""),
                    "RSI訊號": indicators.get("rsi", {}).get("signal", ""),
                    "MACD": indicators.get("macd", {}).get("macd", ""),
                    "MACD訊號線": indicators.get("macd", {}).get("signal", ""),
                    "MACD柱狀圖": indicators.get("macd", {}).get("histogram", ""),
                    "MACD訊號": indicators.get("macd", {}).get("macd_signal", ""),
                    "成交量": indicators.get("volume", {}).get("current_volume", ""),
                    "平均成交量": indicators.get("volume", {}).get("avg_volume", ""),
                    "成交量比率": indicators.get("volume", {}).get("volume_ratio", ""),
                    "成交量趨勢": indicators.get("volume", {}).get("volume_trend", ""),
                    "價格變化率(%)": indicators.get("volume", {}).get("price_change", "")
                }
            else:
                row = {
                    "股票代號": stock_code,
                    "錯誤": indicators.get("error", "未知錯誤")
                }
            
            all_data.append(row)
        
        # 建立 DataFrame
        df = pd.DataFrame(all_data)
        
        # 寫入 Excel
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='技術分析總覽', index=False)
            
            # 調整欄位寬度
            from openpyxl.utils import get_column_letter
            worksheet = writer.sheets['技術分析總覽']
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).map(len).max(),
                    len(str(col))
                ) + 2
                col_letter = get_column_letter(idx + 1)
                worksheet.column_dimensions[col_letter].width = min(max_length, 30)
            
            # 為每個股票建立詳細資料工作表
            for stock_code in stock_codes:
                stock_data = TWSEAPI.get_stock_info(stock_code)
                
                if stock_data.get("success") and stock_data.get("data"):
                    data = stock_data["data"]
                    fields = stock_data.get("fields", [])
                    
                    # 建立詳細資料 DataFrame
                    detail_df = pd.DataFrame(data, columns=fields)
                    sheet_name = f"{stock_code}_詳細"
                    
                    # Excel 工作表名稱限制為 31 字元
                    if len(sheet_name) > 31:
                        sheet_name = sheet_name[:31]
                    
                    detail_df.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # 調整欄位寬度
                    from openpyxl.utils import get_column_letter
                    detail_worksheet = writer.sheets[sheet_name]
                    for idx, col in enumerate(detail_df.columns):
                        max_length = max(
                            detail_df[col].astype(str).map(len).max(),
                            len(str(col))
                        ) + 2
                        col_letter = get_column_letter(idx + 1)
                        detail_worksheet.column_dimensions[col_letter].width = min(max_length, 30)
        
        return filename
    
    @staticmethod
    def export_technical_indicators(stock_codes: List[str], filename: str = None) -> str:
        """
        匯出技術指標詳細資料到 Excel
        
        Args:
            stock_codes: 股票代號列表
            filename: 輸出檔案名稱
            
        Returns:
            輸出檔案路徑
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"technical_indicators_{timestamp}.xlsx"
        
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            for stock_code in stock_codes:
                indicators = TWSEAPI.get_technical_indicators(stock_code)
                
                if not indicators.get("success"):
                    continue
                
                # KD 資料
                kd_data = []
                kd_values = indicators.get("kd", {}).get("values", [])
                for k, d in kd_values:
                    kd_data.append({"K值": k, "D值": d})
                
                if kd_data:
                    kd_df = pd.DataFrame(kd_data)
                    kd_df.to_excel(writer, sheet_name=f"{stock_code}_KD", index=False)
                
                # RSI 資料
                rsi_data = []
                rsi_values = indicators.get("rsi", {}).get("values", [])
                for rsi in rsi_values:
                    rsi_data.append({"RSI": rsi})
                
                if rsi_data:
                    rsi_df = pd.DataFrame(rsi_data)
                    rsi_df.to_excel(writer, sheet_name=f"{stock_code}_RSI", index=False)
                
                # MACD 資料
                macd_data = []
                macd_values = indicators.get("macd", {}).get("values", [])
                for macd, signal, histogram in macd_values:
                    macd_data.append({
                        "MACD": macd,
                        "訊號線": signal,
                        "柱狀圖": histogram
                    })
                
                if macd_data:
                    macd_df = pd.DataFrame(macd_data)
                    macd_df.to_excel(writer, sheet_name=f"{stock_code}_MACD", index=False)
