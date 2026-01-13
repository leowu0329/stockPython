"""
台灣證券交易所 API 模組
"""
import requests
import json
import urllib3
from datetime import datetime
from typing import List, Dict, Optional

# 禁用 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class TWSEAPI:
    """台灣證券交易所 API 類別"""
    
    BASE_URL = "https://www.twse.com.tw"
    
    @staticmethod
    def get_stock_info(stock_code: str, date: Optional[str] = None) -> Dict:
        """
        取得個股資訊
        
        Args:
            stock_code: 股票代號 (例如: 2330)
            date: 日期 (格式: YYYYMMDD)，如果為 None 則使用今天
            
        Returns:
            股票資訊字典
        """
        if date is None:
            date = datetime.now().strftime("%Y%m%d")
        
        url = f"{TWSEAPI.BASE_URL}/exchangeReport/STOCK_DAY"
        params = {
            "response": "json",
            "date": date,
            "stockNo": stock_code
        }
        
        try:
            response = requests.get(url, params=params, timeout=10, verify=False)
            response.raise_for_status()
            data = response.json()
            
            if data.get("stat") == "OK":
                return {
                    "success": True,
                    "stock_code": stock_code,
                    "date": date,
                    "data": data.get("data", []),
                    "fields": data.get("fields", [])
                }
            else:
                return {
                    "success": False,
                    "stock_code": stock_code,
                    "error": data.get("message", "未知錯誤")
                }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "stock_code": stock_code,
                "error": f"請求錯誤: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "stock_code": stock_code,
                "error": f"處理錯誤: {str(e)}"
            }
    
    @staticmethod
    def get_multiple_stocks_info(stock_codes: List[str], date: Optional[str] = None) -> Dict:
        """
        取得多筆股票資訊
        
        Args:
            stock_codes: 股票代號列表
            date: 日期 (格式: YYYYMMDD)，如果為 None 則使用今天
            
        Returns:
            多筆股票資訊字典
        """
        results = {}
        for stock_code in stock_codes:
            results[stock_code] = TWSEAPI.get_stock_info(stock_code, date)
        return results
    
    @staticmethod
    def get_stock_price(stock_code: str) -> Dict:
        """
        取得股票即時價格資訊
        
        Args:
            stock_code: 股票代號
            
        Returns:
            股票價格資訊
        """
        url = f"{TWSEAPI.BASE_URL}/exchangeReport/STOCK_DAY_AVG"
        params = {
            "response": "json",
            "stockNo": stock_code
        }
        
        try:
            response = requests.get(url, params=params, timeout=10, verify=False)
            response.raise_for_status()
            data = response.json()
            
            if data.get("stat") == "OK":
                return {
                    "success": True,
                    "stock_code": stock_code,
                    "data": data.get("data", []),
                    "fields": data.get("fields", [])
                }
            else:
                return {
                    "success": False,
                    "stock_code": stock_code,
                    "error": data.get("message", "未知錯誤")
                }
        except Exception as e:
            return {
                "success": False,
                "stock_code": stock_code,
                "error": f"錯誤: {str(e)}"
            }
    
    @staticmethod
    def calculate_kd(highs: List[float], lows: List[float], closes: List[float], period: int = 9) -> tuple:
        """
        計算 KD 指標
        
        Args:
            highs: 最高價列表
            lows: 最低價列表
            closes: 收盤價列表
            period: 計算週期，預設為 9
            
        Returns:
            (K值列表, D值列表)
        """
        if len(closes) < period:
            return [], []
        
        k_values = []
        d_values = []
        
        for i in range(period - 1, len(closes)):
            period_highs = highs[i - period + 1:i + 1]
            period_lows = lows[i - period + 1:i + 1]
            current_close = closes[i]
            
            highest = max(period_highs)
            lowest = min(period_lows)
            
            if highest == lowest:
                rsv = 50  # 避免除以零
            else:
                rsv = ((current_close - lowest) / (highest - lowest)) * 100
            
            # 計算 K 值 (平滑 RSV)
            if len(k_values) == 0:
                k = (2/3) * 50 + (1/3) * rsv  # 初始值假設為 50
            else:
                k = (2/3) * k_values[-1] + (1/3) * rsv
            
            # 計算 D 值 (平滑 K 值)
            if len(d_values) == 0:
                d = (2/3) * 50 + (1/3) * k
            else:
                d = (2/3) * d_values[-1] + (1/3) * k
            
            k_values.append(round(k, 2))
            d_values.append(round(d, 2))
        
        return k_values, d_values
    
    @staticmethod
    def calculate_rsi(closes: List[float], period: int = 14) -> List[float]:
        """
        計算 RSI 指標
        
        Args:
            closes: 收盤價列表
            period: 計算週期，預設為 14
            
        Returns:
            RSI 值列表
        """
        if len(closes) < period + 1:
            return []
        
        rsi_values = []
        gains = []
        losses = []
        
        # 計算價格變化
        for i in range(1, len(closes)):
            change = closes[i] - closes[i - 1]
            gains.append(max(change, 0))
            losses.append(max(-change, 0))
        
        # 計算初始平均漲幅和跌幅
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period
        
        if avg_loss == 0:
            rsi = 100
        else:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
        
        rsi_values.append(round(rsi, 2))
        
        # 計算後續 RSI 值（使用平滑移動平均）
        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
            
            if avg_loss == 0:
                rsi = 100
            else:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
            
            rsi_values.append(round(rsi, 2))
        
        return rsi_values
    
    @staticmethod
    def calculate_macd(closes: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> tuple:
        """
        計算 MACD 指標
        
        Args:
            closes: 收盤價列表
            fast: 快速 EMA 週期，預設為 12
            slow: 慢速 EMA 週期，預設為 26
            signal: 訊號線週期，預設為 9
            
        Returns:
            (MACD線列表, 訊號線列表, 柱狀圖列表)
        """
        if len(closes) < slow:
            return [], [], []
        
        # 計算 EMA
        def calculate_ema(prices, period):
            multiplier = 2 / (period + 1)
            ema = [sum(prices[:period]) / period]
            
            for price in prices[period:]:
                ema.append((price - ema[-1]) * multiplier + ema[-1])
            
            return ema
        
        ema_fast = calculate_ema(closes, fast)
        ema_slow = calculate_ema(closes, slow)
        
        # 計算 MACD 線 (DIF)
        macd_line = []
        for i in range(len(ema_slow)):
            macd_line.append(round(ema_fast[i + fast - slow] - ema_slow[i], 2))
        
        # 計算訊號線 (DEA)
        if len(macd_line) < signal:
            return macd_line, [], []
        
        signal_line = calculate_ema(macd_line, signal)
        
        # 計算柱狀圖 (Histogram)
        histogram = []
        for i in range(len(signal_line)):
            histogram.append(round(macd_line[i + len(macd_line) - len(signal_line)] - signal_line[i], 2))
        
        return macd_line, signal_line, histogram
    
    @staticmethod
    def analyze_volume(volumes: List[float], prices: List[float], period: int = 20) -> Dict:
        """
        成交量分析
        
        Args:
            volumes: 成交量列表
            prices: 價格列表（用於計算價格變化）
            period: 計算週期，預設為 20
            
        Returns:
            成交量分析結果
        """
        if len(volumes) < period:
            return {
                "success": False,
                "error": "資料不足"
            }
        
        recent_volumes = volumes[-period:]
        avg_volume = sum(recent_volumes) / len(recent_volumes)
        current_volume = volumes[-1]
        
        volume_ratio = round(current_volume / avg_volume, 2) if avg_volume > 0 else 0
        
        # 判斷成交量趨勢
        if volume_ratio > 1.5:
            volume_trend = "大量"
        elif volume_ratio > 1.2:
            volume_trend = "放量"
        elif volume_ratio < 0.8:
            volume_trend = "縮量"
        else:
            volume_trend = "正常"
        
        # 計算價格變化率
        price_change = 0
        if len(prices) >= 2:
            price_change = round(((prices[-1] - prices[-2]) / prices[-2]) * 100, 2)
        
        return {
            "success": True,
            "current_volume": current_volume,
            "avg_volume": round(avg_volume, 2),
            "volume_ratio": volume_ratio,
            "volume_trend": volume_trend,
            "price_change": price_change
        }
    
    @staticmethod
    def get_stock_info_multiple_months(stock_code: str, months: int = 3) -> Dict:
        """
        取得多個月的股票資料
        
        Args:
            stock_code: 股票代號
            months: 要取得的月數，預設為 3 個月
            
        Returns:
            合併後的股票資料
        """
        all_data = []
        all_fields = None
        seen_dates = set()  # 用於追蹤已處理的日期，避免重複
        
        # 從當前月份往前取得資料
        from datetime import timedelta
        
        # 取得當前日期
        current_date = datetime.now()
        
        for i in range(months):
            # 計算目標日期（每個月的第一天）
            if i == 0:
                # 第一個使用當前日期
                target_date = current_date
            else:
                # 往前推一個月
                if current_date.month == 1:
                    current_date = current_date.replace(year=current_date.year - 1, month=12, day=1)
                else:
                    current_date = current_date.replace(month=current_date.month - 1, day=1)
                target_date = current_date
            
            date_str = target_date.strftime("%Y%m%d")
            
            month_data = TWSEAPI.get_stock_info(stock_code, date_str)
            
            if month_data.get("success") and month_data.get("data"):
                if all_fields is None:
                    all_fields = month_data.get("fields", [])
                
                # 合併資料（避免重複）
                for row in month_data.get("data", []):
                    if len(row) > 0:
                        date_key = str(row[0])  # 使用日期作為唯一鍵
                        if date_key not in seen_dates:
                            seen_dates.add(date_key)
                            all_data.append(row)
        
        # 按日期排序（最早的在前）
        all_data.sort(key=lambda x: x[0] if len(x) > 0 else "")
        
        return {
            "success": len(all_data) > 0,
            "stock_code": stock_code,
            "data": all_data,
            "fields": all_fields or []
        }
    
    @staticmethod
    def get_technical_indicators(stock_code: str) -> Dict:
        """
        取得完整技術指標（KD、RSI、MACD、成交量分析）
        
        Args:
            stock_code: 股票代號
            
        Returns:
            完整技術指標字典
        """
        # 先嘗試取得多個月的資料
        stock_data = TWSEAPI.get_stock_info_multiple_months(stock_code, months=3)
        
        # 如果多個月資料不足，使用單月資料
        if not stock_data.get("success") or len(stock_data.get("data", [])) < 26:
            stock_data = TWSEAPI.get_stock_info(stock_code)
        
        if not stock_data.get("success") or not stock_data.get("data"):
            return {
                "success": False,
                "stock_code": stock_code,
                "error": stock_data.get("error", "無法取得資料")
            }
        
        data = stock_data["data"]
        
        try:
            # 解析資料 (欄位順序: 日期, 成交股數, 成交金額, 開盤價, 最高價, 最低價, 收盤價, 漲跌價差, 成交筆數)
            # 輔助函數：移除逗號並轉換為浮點數
            def safe_float(value):
                if isinstance(value, str):
                    return float(value.replace(',', ''))
                return float(value)
            
            dates = [row[0] for row in data]
            volumes = [safe_float(row[1]) for row in data if len(row) > 1]
            opens = [safe_float(row[3]) for row in data if len(row) > 3]
            highs = [safe_float(row[4]) for row in data if len(row) > 4]
            lows = [safe_float(row[5]) for row in data if len(row) > 5]
            closes = [safe_float(row[6]) for row in data if len(row) > 6]
            
            if len(closes) < 26:  # MACD 需要至少 26 筆資料
                return {
                    "success": False,
                    "stock_code": stock_code,
                    "error": "資料不足（需要至少 26 筆資料）"
                }
            
            # 計算技術指標
            k_values, d_values = TWSEAPI.calculate_kd(highs, lows, closes)
            rsi_values = TWSEAPI.calculate_rsi(closes)
            macd_line, signal_line, histogram = TWSEAPI.calculate_macd(closes)
            volume_analysis = TWSEAPI.analyze_volume(volumes, closes)
            
            # 取得最新值
            latest_k = k_values[-1] if k_values else None
            latest_d = d_values[-1] if d_values else None
            latest_rsi = rsi_values[-1] if rsi_values else None
            latest_macd = macd_line[-1] if macd_line else None
            latest_signal = signal_line[-1] if signal_line else None
            latest_histogram = histogram[-1] if histogram else None
            
            # KD 訊號判斷
            kd_signal = "無"
            if latest_k and latest_d:
                if latest_k < 20 and latest_d < 20:
                    kd_signal = "超賣"
                elif latest_k > 80 and latest_d > 80:
                    kd_signal = "超買"
                elif latest_k > latest_d:
                    kd_signal = "黃金交叉"
                elif latest_k < latest_d:
                    kd_signal = "死亡交叉"
            
            # RSI 訊號判斷
            rsi_signal = "無"
            if latest_rsi:
                if latest_rsi < 30:
                    rsi_signal = "超賣"
                elif latest_rsi > 70:
                    rsi_signal = "超買"
                elif latest_rsi > 50:
                    rsi_signal = "強勢"
                else:
                    rsi_signal = "弱勢"
            
            # MACD 訊號判斷
            macd_signal = "無"
            if latest_macd and latest_signal:
                if latest_histogram and len(histogram) >= 2:
                    if histogram[-1] > 0 and histogram[-2] <= 0:
                        macd_signal = "黃金交叉"
                    elif histogram[-1] < 0 and histogram[-2] >= 0:
                        macd_signal = "死亡交叉"
                    elif latest_macd > latest_signal:
                        macd_signal = "多頭"
                    else:
                        macd_signal = "空頭"
            
            return {
                "success": True,
                "stock_code": stock_code,
                "current_price": closes[-1],
                "kd": {
                    "k": latest_k,
                    "d": latest_d,
                    "signal": kd_signal,
                    "values": list(zip(k_values, d_values))[-10:] if k_values else []  # 最近10筆
                },
                "rsi": {
                    "value": latest_rsi,
                    "signal": rsi_signal,
                    "values": rsi_values[-10:] if rsi_values else []  # 最近10筆
                },
                "macd": {
                    "macd": latest_macd,
                    "signal": latest_signal,
                    "histogram": latest_histogram,
                    "macd_signal": macd_signal,
                    "values": list(zip(macd_line[-10:], signal_line[-10:], histogram[-10:])) if macd_line else []
                },
                "volume": volume_analysis,
                "sma": {
                    "sma5": round(sum(closes[-5:]) / 5, 2) if len(closes) >= 5 else None,
                    "sma10": round(sum(closes[-10:]) / 10, 2) if len(closes) >= 10 else None,
                    "sma20": round(sum(closes[-20:]) / 20, 2) if len(closes) >= 20 else None
                }
            }
            
        except (ValueError, IndexError) as e:
            return {
                "success": False,
                "stock_code": stock_code,
                "error": f"資料解析錯誤: {str(e)}"
            }
    
    @staticmethod
    def technical_analysis(stock_codes: List[str]) -> Dict:
        """
        技術分析 - 計算多筆股票的技術指標（包含 KD、RSI、MACD、成交量分析）
        
        Args:
            stock_codes: 股票代號列表
            
        Returns:
            技術分析結果
        """
        results = {}
        
        for stock_code in stock_codes:
            results[stock_code] = TWSEAPI.get_technical_indicators(stock_code)
        
        return results
