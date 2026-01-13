"""
完整技術分析模組（KD / RSI / MACD / VOL）
提供專業的技術指標計算、分析和綜合評分系統
"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from twse_api import TWSEAPI


class TechnicalAnalysis:
    """完整技術分析類別"""
    
    def __init__(self, stock_code: str):
        """
        初始化技術分析
        
        Args:
            stock_code: 股票代號
        """
        self.stock_code = stock_code
        self.raw_data = None
        self.dates = []
        self.opens = []
        self.highs = []
        self.lows = []
        self.closes = []
        self.volumes = []
        self.indicators = {}
        self.analysis_result = {}
    
    def fetch_data(self) -> bool:
        """
        取得股票資料
        
        Returns:
            是否成功取得資料
        """
        # 先嘗試取得多個月的資料
        stock_data = TWSEAPI.get_stock_info_multiple_months(self.stock_code, months=3)
        
        # 如果多個月資料不足，使用單月資料
        if not stock_data.get("success") or len(stock_data.get("data", [])) < 26:
            stock_data = TWSEAPI.get_stock_info(self.stock_code)
        
        if not stock_data.get("success") or not stock_data.get("data"):
            self.analysis_result = {
                "success": False,
                "error": stock_data.get("error", "無法取得資料")
            }
            return False
        
        self.raw_data = stock_data["data"]
        
        try:
            # 輔助函數：移除逗號並轉換為浮點數
            def safe_float(value):
                if isinstance(value, str):
                    return float(value.replace(',', ''))
                return float(value)
            
            # 解析資料 (欄位順序: 日期, 成交股數, 成交金額, 開盤價, 最高價, 最低價, 收盤價, 漲跌價差, 成交筆數)
            self.dates = [row[0] for row in self.raw_data]
            self.volumes = [safe_float(row[1]) for row in self.raw_data if len(row) > 1]
            self.opens = [safe_float(row[3]) for row in self.raw_data if len(row) > 3]
            self.highs = [safe_float(row[4]) for row in self.raw_data if len(row) > 4]
            self.lows = [safe_float(row[5]) for row in self.raw_data if len(row) > 5]
            self.closes = [safe_float(row[6]) for row in self.raw_data if len(row) > 6]
            
            if len(self.closes) < 26:
                self.analysis_result = {
                    "success": False,
                    "error": f"資料不足（目前有 {len(self.closes)} 筆，需要至少 26 筆資料）"
                }
                return False
            
            return True
        except (ValueError, IndexError) as e:
            self.analysis_result = {
                "success": False,
                "error": f"資料解析錯誤: {str(e)}"
            }
            return False
    
    def calculate_kd(self, period: int = 9) -> Tuple[List[float], List[float]]:
        """
        計算 KD 指標（隨機指標）
        
        Args:
            period: 計算週期，預設為 9
            
        Returns:
            (K值列表, D值列表)
        """
        if len(self.closes) < period:
            return [], []
        
        k_values = []
        d_values = []
        
        for i in range(period - 1, len(self.closes)):
            period_highs = self.highs[i - period + 1:i + 1]
            period_lows = self.lows[i - period + 1:i + 1]
            current_close = self.closes[i]
            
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
    
    def analyze_kd_signal(self, k: float, d: float) -> Dict:
        """
        分析 KD 訊號
        
        Args:
            k: K值
            d: D值
            
        Returns:
            KD 訊號分析結果
        """
        signal = "無"
        strength = "中性"
        recommendation = "觀望"
        
        # 超買超賣判斷
        if k < 20 and d < 20:
            signal = "超賣"
            strength = "強"
            recommendation = "買進"
        elif k > 80 and d > 80:
            signal = "超買"
            strength = "強"
            recommendation = "賣出"
        elif k < 30 and d < 30:
            signal = "接近超賣"
            strength = "中"
            recommendation = "考慮買進"
        elif k > 70 and d > 70:
            signal = "接近超買"
            strength = "中"
            recommendation = "考慮賣出"
        
        # 交叉判斷
        if k > d:
            if signal == "無":
                signal = "黃金交叉"
                strength = "中"
                recommendation = "偏多"
        elif k < d:
            if signal == "無":
                signal = "死亡交叉"
                strength = "中"
                recommendation = "偏空"
        
        return {
            "signal": signal,
            "strength": strength,
            "recommendation": recommendation,
            "k": k,
            "d": d,
            "position": "超買區" if k > 80 else "超賣區" if k < 20 else "正常區"
        }
    
    def calculate_rsi(self, period: int = 14) -> List[float]:
        """
        計算 RSI 指標（相對強弱指標）
        
        Args:
            period: 計算週期，預設為 14
            
        Returns:
            RSI 值列表
        """
        if len(self.closes) < period + 1:
            return []
        
        rsi_values = []
        gains = []
        losses = []
        
        # 計算價格變化
        for i in range(1, len(self.closes)):
            change = self.closes[i] - self.closes[i - 1]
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
    
    def analyze_rsi_signal(self, rsi: float) -> Dict:
        """
        分析 RSI 訊號
        
        Args:
            rsi: RSI值
            
        Returns:
            RSI 訊號分析結果
        """
        signal = "無"
        strength = "中性"
        recommendation = "觀望"
        
        if rsi < 30:
            signal = "超賣"
            strength = "強"
            recommendation = "買進"
        elif rsi > 70:
            signal = "超買"
            strength = "強"
            recommendation = "賣出"
        elif rsi < 40:
            signal = "接近超賣"
            strength = "中"
            recommendation = "考慮買進"
        elif rsi > 60:
            signal = "接近超買"
            strength = "中"
            recommendation = "考慮賣出"
        elif rsi > 50:
            signal = "強勢"
            strength = "弱"
            recommendation = "偏多"
        else:
            signal = "弱勢"
            strength = "弱"
            recommendation = "偏空"
        
        return {
            "signal": signal,
            "strength": strength,
            "recommendation": recommendation,
            "rsi": rsi,
            "position": "超買區" if rsi > 70 else "超賣區" if rsi < 30 else "正常區"
        }
    
    def calculate_macd(self, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[List[float], List[float], List[float]]:
        """
        計算 MACD 指標（指數平滑移動平均線）
        
        Args:
            fast: 快速 EMA 週期，預設為 12
            slow: 慢速 EMA 週期，預設為 26
            signal: 訊號線週期，預設為 9
            
        Returns:
            (MACD線列表, 訊號線列表, 柱狀圖列表)
        """
        if len(self.closes) < slow:
            return [], [], []
        
        # 計算 EMA
        def calculate_ema(prices, period):
            multiplier = 2 / (period + 1)
            ema = [sum(prices[:period]) / period]
            
            for price in prices[period:]:
                ema.append((price - ema[-1]) * multiplier + ema[-1])
            
            return ema
        
        ema_fast = calculate_ema(self.closes, fast)
        ema_slow = calculate_ema(self.closes, slow)
        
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
    
    def analyze_macd_signal(self, macd: float, signal: float, histogram: float, prev_histogram: Optional[float] = None) -> Dict:
        """
        分析 MACD 訊號
        
        Args:
            macd: MACD值
            signal: 訊號線值
            histogram: 柱狀圖值
            prev_histogram: 前一個柱狀圖值
            
        Returns:
            MACD 訊號分析結果
        """
        signal_name = "無"
        strength = "中性"
        recommendation = "觀望"
        
        # 交叉判斷
        if prev_histogram is not None:
            if histogram > 0 and prev_histogram <= 0:
                signal_name = "黃金交叉"
                strength = "強"
                recommendation = "買進"
            elif histogram < 0 and prev_histogram >= 0:
                signal_name = "死亡交叉"
                strength = "強"
                recommendation = "賣出"
        
        # 趨勢判斷
        if signal_name == "無":
            if macd > signal:
                signal_name = "多頭"
                strength = "中"
                recommendation = "偏多"
            else:
                signal_name = "空頭"
                strength = "中"
                recommendation = "偏空"
        
        return {
            "signal": signal_name,
            "strength": strength,
            "recommendation": recommendation,
            "macd": macd,
            "signal_line": signal,
            "histogram": histogram,
            "trend": "多頭" if macd > signal else "空頭"
        }
    
    def analyze_volume(self, period: int = 20) -> Dict:
        """
        分析成交量（VOL）
        
        Args:
            period: 計算週期，預設為 20
            
        Returns:
            成交量分析結果
        """
        if len(self.volumes) < period:
            return {
                "success": False,
                "error": "資料不足"
            }
        
        recent_volumes = self.volumes[-period:]
        avg_volume = sum(recent_volumes) / len(recent_volumes)
        current_volume = self.volumes[-1]
        
        volume_ratio = round(current_volume / avg_volume, 2) if avg_volume > 0 else 0
        
        # 判斷成交量趨勢
        if volume_ratio > 1.5:
            volume_trend = "大量"
            trend_strength = "強"
        elif volume_ratio > 1.2:
            volume_trend = "放量"
            trend_strength = "中"
        elif volume_ratio < 0.8:
            volume_trend = "縮量"
            trend_strength = "中"
        else:
            volume_trend = "正常"
            trend_strength = "弱"
        
        # 計算價格變化率
        price_change = 0
        price_change_pct = 0
        if len(self.closes) >= 2:
            price_change = self.closes[-1] - self.closes[-2]
            price_change_pct = round((price_change / self.closes[-2]) * 100, 2)
        
        # 價量關係分析
        price_volume_relation = "正常"
        if price_change > 0 and volume_ratio > 1.2:
            price_volume_relation = "價漲量增（健康）"
        elif price_change > 0 and volume_ratio < 0.8:
            price_volume_relation = "價漲量縮（謹慎）"
        elif price_change < 0 and volume_ratio > 1.2:
            price_volume_relation = "價跌量增（弱勢）"
        elif price_change < 0 and volume_ratio < 0.8:
            price_volume_relation = "價跌量縮（整理）"
        
        return {
            "success": True,
            "current_volume": current_volume,
            "avg_volume": round(avg_volume, 2),
            "volume_ratio": volume_ratio,
            "volume_trend": volume_trend,
            "trend_strength": trend_strength,
            "price_change": round(price_change, 2),
            "price_change_pct": price_change_pct,
            "price_volume_relation": price_volume_relation
        }
    
    def calculate_sma(self, periods: List[int] = [5, 10, 20]) -> Dict:
        """
        計算簡單移動平均線 (SMA)
        
        Args:
            periods: 計算週期列表
            
        Returns:
            SMA 字典
        """
        sma_dict = {}
        
        for period in periods:
            if len(self.closes) >= period:
                sma_value = sum(self.closes[-period:]) / period
                sma_dict[f"sma{period}"] = round(sma_value, 2)
            else:
                sma_dict[f"sma{period}"] = None
        
        return sma_dict
    
    def analyze_sma_trend(self, sma_dict: Dict) -> Dict:
        """
        分析移動平均線趨勢
        
        Args:
            sma_dict: SMA 字典
            
        Returns:
            SMA 趨勢分析
        """
        current_price = self.closes[-1]
        sma5 = sma_dict.get("sma5")
        sma10 = sma_dict.get("sma10")
        sma20 = sma_dict.get("sma20")
        
        trend = "無"
        strength = "中性"
        
        if sma5 and sma10 and sma20:
            # 多頭排列
            if current_price > sma5 > sma10 > sma20:
                trend = "強勢多頭"
                strength = "強"
            elif sma5 > sma10 > sma20:
                trend = "多頭排列"
                strength = "中"
            # 空頭排列
            elif current_price < sma5 < sma10 < sma20:
                trend = "強勢空頭"
                strength = "強"
            elif sma5 < sma10 < sma20:
                trend = "空頭排列"
                strength = "中"
            else:
                trend = "整理"
                strength = "弱"
        
        return {
            "trend": trend,
            "strength": strength,
            "current_price": current_price,
            "sma5": sma5,
            "sma10": sma10,
            "sma20": sma20
        }
    
    def calculate_comprehensive_score(self) -> Dict:
        """
        計算綜合評分
        
        Returns:
            綜合評分結果
        """
        scores = {
            "kd": 50,
            "rsi": 50,
            "macd": 50,
            "volume": 50,
            "sma": 50
        }
        
        # KD 評分
        kd_analysis = self.indicators.get("kd_analysis", {})
        kd_recommendation = kd_analysis.get("recommendation", "觀望")
        if kd_recommendation == "買進":
            scores["kd"] = 80
        elif kd_recommendation == "考慮買進":
            scores["kd"] = 65
        elif kd_recommendation == "偏多":
            scores["kd"] = 55
        elif kd_recommendation == "偏空":
            scores["kd"] = 45
        elif kd_recommendation == "考慮賣出":
            scores["kd"] = 35
        elif kd_recommendation == "賣出":
            scores["kd"] = 20
        
        # RSI 評分
        rsi_analysis = self.indicators.get("rsi_analysis", {})
        rsi_recommendation = rsi_analysis.get("recommendation", "觀望")
        if rsi_recommendation == "買進":
            scores["rsi"] = 80
        elif rsi_recommendation == "考慮買進":
            scores["rsi"] = 65
        elif rsi_recommendation == "偏多":
            scores["rsi"] = 55
        elif rsi_recommendation == "偏空":
            scores["rsi"] = 45
        elif rsi_recommendation == "考慮賣出":
            scores["rsi"] = 35
        elif rsi_recommendation == "賣出":
            scores["rsi"] = 20
        
        # MACD 評分
        macd_analysis = self.indicators.get("macd_analysis", {})
        macd_recommendation = macd_analysis.get("recommendation", "觀望")
        if macd_recommendation == "買進":
            scores["macd"] = 80
        elif macd_recommendation == "偏多":
            scores["macd"] = 55
        elif macd_recommendation == "偏空":
            scores["macd"] = 45
        elif macd_recommendation == "賣出":
            scores["macd"] = 20
        
        # 成交量評分
        volume_analysis = self.indicators.get("volume_analysis", {})
        price_volume_relation = volume_analysis.get("price_volume_relation", "正常")
        if "價漲量增" in price_volume_relation:
            scores["volume"] = 70
        elif "價跌量增" in price_volume_relation:
            scores["volume"] = 30
        elif "價漲量縮" in price_volume_relation:
            scores["volume"] = 45
        elif "價跌量縮" in price_volume_relation:
            scores["volume"] = 55
        
        # SMA 評分
        sma_trend = self.indicators.get("sma_trend", {})
        sma_trend_name = sma_trend.get("trend", "無")
        if "強勢多頭" in sma_trend_name:
            scores["sma"] = 85
        elif "多頭排列" in sma_trend_name:
            scores["sma"] = 65
        elif "強勢空頭" in sma_trend_name:
            scores["sma"] = 15
        elif "空頭排列" in sma_trend_name:
            scores["sma"] = 35
        
        # 計算總分（加權平均）
        total_score = (
            scores["kd"] * 0.2 +
            scores["rsi"] * 0.2 +
            scores["macd"] * 0.25 +
            scores["volume"] * 0.15 +
            scores["sma"] * 0.2
        )
        
        # 評級
        if total_score >= 70:
            rating = "強勢買進"
        elif total_score >= 60:
            rating = "買進"
        elif total_score >= 50:
            rating = "觀望"
        elif total_score >= 40:
            rating = "減碼"
        else:
            rating = "賣出"
        
        return {
            "total_score": round(total_score, 2),
            "rating": rating,
            "scores": scores,
            "analysis_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def analyze(self) -> Dict:
        """
        執行完整技術分析
        
        Returns:
            完整技術分析結果
        """
        # 取得資料
        if not self.fetch_data():
            return self.analysis_result
        
        try:
            # 計算所有技術指標
            k_values, d_values = self.calculate_kd()
            rsi_values = self.calculate_rsi()
            macd_line, signal_line, histogram = self.calculate_macd()
            volume_analysis = self.analyze_volume()
            sma_dict = self.calculate_sma()
            
            # 取得最新值
            latest_k = k_values[-1] if k_values else None
            latest_d = d_values[-1] if d_values else None
            latest_rsi = rsi_values[-1] if rsi_values else None
            latest_macd = macd_line[-1] if macd_line else None
            latest_signal = signal_line[-1] if signal_line else None
            latest_histogram = histogram[-1] if histogram else None
            prev_histogram = histogram[-2] if len(histogram) >= 2 else None
            
            # 分析訊號
            kd_analysis = self.analyze_kd_signal(latest_k, latest_d) if latest_k and latest_d else {}
            rsi_analysis = self.analyze_rsi_signal(latest_rsi) if latest_rsi else {}
            macd_analysis = self.analyze_macd_signal(latest_macd, latest_signal, latest_histogram, prev_histogram) if latest_macd and latest_signal else {}
            sma_trend = self.analyze_sma_trend(sma_dict)
            
            # 儲存指標
            self.indicators = {
                "kd": {"k": latest_k, "d": latest_d, "values": list(zip(k_values, d_values))[-10:]},
                "rsi": {"value": latest_rsi, "values": rsi_values[-10:]},
                "macd": {
                    "macd": latest_macd,
                    "signal": latest_signal,
                    "histogram": latest_histogram,
                    "values": list(zip(macd_line[-10:], signal_line[-10:], histogram[-10:]))
                },
                "volume_analysis": volume_analysis,
                "sma": sma_dict,
                "kd_analysis": kd_analysis,
                "rsi_analysis": rsi_analysis,
                "macd_analysis": macd_analysis,
                "sma_trend": sma_trend
            }
            
            # 計算綜合評分
            comprehensive_score = self.calculate_comprehensive_score()
            
            # 組合結果
            self.analysis_result = {
                "success": True,
                "stock_code": self.stock_code,
                "current_price": self.closes[-1],
                "analysis_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "indicators": self.indicators,
                "comprehensive_score": comprehensive_score,
                "summary": {
                    "kd_signal": kd_analysis.get("signal", "N/A"),
                    "rsi_signal": rsi_analysis.get("signal", "N/A"),
                    "macd_signal": macd_analysis.get("signal", "N/A"),
                    "volume_trend": volume_analysis.get("volume_trend", "N/A"),
                    "sma_trend": sma_trend.get("trend", "N/A"),
                    "overall_rating": comprehensive_score.get("rating", "N/A")
                }
            }
            
            return self.analysis_result
            
        except Exception as e:
            self.analysis_result = {
                "success": False,
                "stock_code": self.stock_code,
                "error": f"分析錯誤: {str(e)}"
            }
            return self.analysis_result
    
    def get_report(self) -> str:
        """
        產生技術分析報告
        
        Returns:
            技術分析報告文字
        """
        if not self.analysis_result.get("success"):
            return f"錯誤: {self.analysis_result.get('error', '未知錯誤')}"
        
        result = self.analysis_result
        indicators = result.get("indicators", {})
        score = result.get("comprehensive_score", {})
        summary = result.get("summary", {})
        
        report = f"""
{'='*70}
股票代號: {self.stock_code} | 目前價格: {result.get('current_price')} | 分析時間: {result.get('analysis_date')}
{'='*70}

【綜合評分】
總分: {score.get('total_score', 'N/A')} / 100
評級: {score.get('rating', 'N/A')}

各項評分:
  KD指標:   {score.get('scores', {}).get('kd', 'N/A')} / 100
  RSI指標:  {score.get('scores', {}).get('rsi', 'N/A')} / 100
  MACD指標: {score.get('scores', {}).get('macd', 'N/A')} / 100
  成交量:   {score.get('scores', {}).get('volume', 'N/A')} / 100
  移動平均: {score.get('scores', {}).get('sma', 'N/A')} / 100

{'='*70}
【KD 指標分析】
K值: {indicators.get('kd', {}).get('k', 'N/A')} | D值: {indicators.get('kd', {}).get('d', 'N/A')}
訊號: {summary.get('kd_signal', 'N/A')}
建議: {indicators.get('kd_analysis', {}).get('recommendation', 'N/A')}
強度: {indicators.get('kd_analysis', {}).get('strength', 'N/A')}
位置: {indicators.get('kd_analysis', {}).get('position', 'N/A')}

{'='*70}
【RSI 指標分析】
RSI值: {indicators.get('rsi', {}).get('value', 'N/A')}
訊號: {summary.get('rsi_signal', 'N/A')}
建議: {indicators.get('rsi_analysis', {}).get('recommendation', 'N/A')}
強度: {indicators.get('rsi_analysis', {}).get('strength', 'N/A')}
位置: {indicators.get('rsi_analysis', {}).get('position', 'N/A')}

{'='*70}
【MACD 指標分析】
MACD線: {indicators.get('macd', {}).get('macd', 'N/A')} | 訊號線: {indicators.get('macd', {}).get('signal', 'N/A')}
柱狀圖: {indicators.get('macd', {}).get('histogram', 'N/A')}
訊號: {summary.get('macd_signal', 'N/A')}
建議: {indicators.get('macd_analysis', {}).get('recommendation', 'N/A')}
強度: {indicators.get('macd_analysis', {}).get('strength', 'N/A')}
趨勢: {indicators.get('macd_analysis', {}).get('trend', 'N/A')}

{'='*70}
【成交量分析 (VOL)】
當前成交量: {indicators.get('volume_analysis', {}).get('current_volume', 'N/A')}
平均成交量: {indicators.get('volume_analysis', {}).get('avg_volume', 'N/A')}
成交量比率: {indicators.get('volume_analysis', {}).get('volume_ratio', 'N/A')}
成交量趨勢: {summary.get('volume_trend', 'N/A')}
價格變化: {indicators.get('volume_analysis', {}).get('price_change', 'N/A')} ({indicators.get('volume_analysis', {}).get('price_change_pct', 'N/A')}%)
價量關係: {indicators.get('volume_analysis', {}).get('price_volume_relation', 'N/A')}

{'='*70}
【移動平均線分析 (SMA)】
SMA5:  {indicators.get('sma', {}).get('sma5', 'N/A')}
SMA10: {indicators.get('sma', {}).get('sma10', 'N/A')}
SMA20: {indicators.get('sma', {}).get('sma20', 'N/A')}
趨勢: {summary.get('sma_trend', 'N/A')}
強度: {indicators.get('sma_trend', {}).get('strength', 'N/A')}

{'='*70}
【整體建議】
{score.get('rating', 'N/A')} - 綜合評分 {score.get('total_score', 'N/A')}/100

{'='*70}
"""
        return report


def analyze_stock(stock_code: str) -> Dict:
    """
    快速分析單一股票
    
    Args:
        stock_code: 股票代號
        
    Returns:
        技術分析結果
    """
    analyzer = TechnicalAnalysis(stock_code)
    return analyzer.analyze()


def analyze_multiple_stocks(stock_codes: List[str]) -> Dict:
    """
    批量分析多筆股票
    
    Args:
        stock_codes: 股票代號列表
        
    Returns:
        多筆股票技術分析結果
    """
    results = {}
    for stock_code in stock_codes:
        analyzer = TechnicalAnalysis(stock_code)
        results[stock_code] = analyzer.analyze()
    return results
