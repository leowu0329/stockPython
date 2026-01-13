"""
PyQt GUI 介面 - 工程師用介面
"""
import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QTextEdit, 
                             QLineEdit, QTableWidget, QTableWidgetItem, QFileDialog,
                             QMessageBox, QTabWidget, QGroupBox, QGridLayout,
                             QProgressBar, QComboBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont
from twse_api import TWSEAPI
from excel_export import ExcelExporter


class StockAnalysisThread(QThread):
    """股票分析執行緒"""
    finished = pyqtSignal(dict)
    progress = pyqtSignal(str)
    
    def __init__(self, stock_codes, analysis_type="technical"):
        super().__init__()
        self.stock_codes = stock_codes
        self.analysis_type = analysis_type
    
    def run(self):
        results = {}
        
        if self.analysis_type == "technical":
            for i, stock_code in enumerate(self.stock_codes):
                self.progress.emit(f"分析 {stock_code}... ({i+1}/{len(self.stock_codes)})")
                results[stock_code] = TWSEAPI.get_technical_indicators(stock_code)
        elif self.analysis_type == "info":
            for i, stock_code in enumerate(self.stock_codes):
                self.progress.emit(f"查詢 {stock_code}... ({i+1}/{len(self.stock_codes)})")
                results[stock_code] = TWSEAPI.get_stock_info(stock_code)
        
        self.finished.emit(results)


class StockAnalysisGUI(QMainWindow):
    """股票分析 GUI 主視窗"""
    
    def __init__(self):
        super().__init__()
        self.stock_list = []
        self.init_ui()
        self.load_stock_list()
    
    def init_ui(self):
        """初始化 UI"""
        self.setWindowTitle("台灣證券交易所 API - 技術分析系統")
        self.setGeometry(100, 100, 1200, 800)
        
        # 中央 widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主佈局
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # 標題
        title_label = QLabel("台灣證券交易所 API - 技術分析系統")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)
        
        # 標籤頁
        tabs = QTabWidget()
        main_layout.addWidget(tabs)
        
        # 標籤頁 1: 個股查詢
        tab1 = QWidget()
        tabs.addTab(tab1, "個股查詢")
        self.setup_stock_query_tab(tab1)
        
        # 標籤頁 2: 多股技術分析
        tab2 = QWidget()
        tabs.addTab(tab2, "多股技術分析")
        self.setup_technical_analysis_tab(tab2)
        
        # 標籤頁 3: 股號管理
        tab3 = QWidget()
        tabs.addTab(tab3, "股號管理")
        self.setup_stock_management_tab(tab3)
        
        # 狀態列
        self.statusBar().showMessage("就緒")
    
    def setup_stock_query_tab(self, tab):
        """設定個股查詢標籤頁"""
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        # 輸入區域
        input_group = QGroupBox("股票代號查詢")
        input_layout = QHBoxLayout()
        
        self.stock_code_input = QLineEdit()
        self.stock_code_input.setPlaceholderText("輸入股票代號 (例如: 2330)")
        input_layout.addWidget(QLabel("股票代號:"))
        input_layout.addWidget(self.stock_code_input)
        
        query_btn = QPushButton("查詢")
        query_btn.clicked.connect(self.query_single_stock)
        input_layout.addWidget(query_btn)
        
        input_group.setLayout(input_layout)
        layout.addWidget(input_group)
        
        # 結果顯示區域
        result_group = QGroupBox("查詢結果")
        result_layout = QVBoxLayout()
        
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        result_layout.addWidget(self.result_text)
        
        result_group.setLayout(result_layout)
        layout.addWidget(result_group)
    
    def setup_technical_analysis_tab(self, tab):
        """設定技術分析標籤頁"""
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        # 控制區域
        control_group = QGroupBox("分析控制")
        control_layout = QHBoxLayout()
        
        self.analysis_type_combo = QComboBox()
        self.analysis_type_combo.addItems(["技術指標分析", "基本資訊查詢"])
        control_layout.addWidget(QLabel("分析類型:"))
        control_layout.addWidget(self.analysis_type_combo)
        
        analyze_btn = QPushButton("開始分析")
        analyze_btn.clicked.connect(self.analyze_multiple_stocks)
        control_layout.addWidget(analyze_btn)
        
        export_btn = QPushButton("匯出 Excel")
        export_btn.clicked.connect(self.export_to_excel)
        control_layout.addWidget(export_btn)
        
        control_group.setLayout(control_layout)
        layout.addWidget(control_group)
        
        # 進度條
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # 結果表格
        result_group = QGroupBox("分析結果")
        result_layout = QVBoxLayout()
        
        self.result_table = QTableWidget()
        self.result_table.setColumnCount(10)
        self.result_table.setHorizontalHeaderLabels([
            "股票代號", "目前價格", "KD_K", "KD_D", "RSI", 
            "MACD", "成交量趨勢", "SMA5", "SMA10", "SMA20"
        ])
        result_layout.addWidget(self.result_table)
        
        result_group.setLayout(result_layout)
        layout.addWidget(result_group)
    
    def setup_stock_management_tab(self, tab):
        """設定股號管理標籤頁"""
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        # 股號列表顯示
        list_group = QGroupBox("股號列表")
        list_layout = QVBoxLayout()
        
        self.stock_list_text = QTextEdit()
        self.stock_list_text.setPlaceholderText("每行輸入一個股票代號")
        list_layout.addWidget(self.stock_list_text)
        
        list_group.setLayout(list_layout)
        layout.addWidget(list_group)
        
        # 按鈕區域
        button_layout = QHBoxLayout()
        
        load_btn = QPushButton("載入 stock_list.txt")
        load_btn.clicked.connect(self.load_stock_list)
        button_layout.addWidget(load_btn)
        
        save_btn = QPushButton("儲存到 stock_list.txt")
        save_btn.clicked.connect(self.save_stock_list)
        button_layout.addWidget(save_btn)
        
        clear_btn = QPushButton("清空")
        clear_btn.clicked.connect(self.clear_stock_list)
        button_layout.addWidget(clear_btn)
        
        layout.addLayout(button_layout)
    
    def load_stock_list(self):
        """載入股票列表"""
        filename = "stock_list.txt"
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    self.stock_list = [line.strip() for line in f if line.strip() and line.strip().isdigit()]
                    self.stock_list_text.setText("\n".join(self.stock_list))
                    self.statusBar().showMessage(f"已載入 {len(self.stock_list)} 筆股票代號")
            except Exception as e:
                QMessageBox.warning(self, "錯誤", f"載入檔案失敗: {str(e)}")
        else:
            self.stock_list = []
            self.stock_list_text.setText("")
    
    def save_stock_list(self):
        """儲存股票列表"""
        text = self.stock_list_text.toPlainText()
        self.stock_list = [line.strip() for line in text.split("\n") if line.strip() and line.strip().isdigit()]
        
        try:
            with open("stock_list.txt", "w", encoding="utf-8") as f:
                f.write("\n".join(self.stock_list))
            QMessageBox.information(self, "成功", f"已儲存 {len(self.stock_list)} 筆股票代號")
            self.statusBar().showMessage(f"已儲存 {len(self.stock_list)} 筆股票代號")
        except Exception as e:
            QMessageBox.warning(self, "錯誤", f"儲存檔案失敗: {str(e)}")
    
    def clear_stock_list(self):
        """清空股票列表"""
        self.stock_list_text.clear()
        self.stock_list = []
    
    def query_single_stock(self):
        """查詢單一股票"""
        stock_code = self.stock_code_input.text().strip()
        
        if not stock_code:
            QMessageBox.warning(self, "警告", "請輸入股票代號")
            return
        
        self.statusBar().showMessage(f"查詢 {stock_code}...")
        self.result_text.clear()
        self.result_text.append("查詢中...")
        
        indicators = TWSEAPI.get_technical_indicators(stock_code)
        
        if indicators.get("success"):
            result_text = f"""
股票代號: {stock_code}
目前價格: {indicators.get('current_price', 'N/A')}

=== 移動平均線 ===
SMA5: {indicators.get('sma', {}).get('sma5', 'N/A')}
SMA10: {indicators.get('sma', {}).get('sma10', 'N/A')}
SMA20: {indicators.get('sma', {}).get('sma20', 'N/A')}

=== KD 指標 ===
K值: {indicators.get('kd', {}).get('k', 'N/A')}
D值: {indicators.get('kd', {}).get('d', 'N/A')}
訊號: {indicators.get('kd', {}).get('signal', 'N/A')}

=== RSI 指標 ===
RSI值: {indicators.get('rsi', {}).get('value', 'N/A')}
訊號: {indicators.get('rsi', {}).get('signal', 'N/A')}

=== MACD 指標 ===
MACD: {indicators.get('macd', {}).get('macd', 'N/A')}
訊號線: {indicators.get('macd', {}).get('signal', 'N/A')}
柱狀圖: {indicators.get('macd', {}).get('histogram', 'N/A')}
訊號: {indicators.get('macd', {}).get('macd_signal', 'N/A')}

=== 成交量分析 ===
成交量: {indicators.get('volume', {}).get('current_volume', 'N/A')}
平均成交量: {indicators.get('volume', {}).get('avg_volume', 'N/A')}
成交量比率: {indicators.get('volume', {}).get('volume_ratio', 'N/A')}
成交量趨勢: {indicators.get('volume', {}).get('volume_trend', 'N/A')}
價格變化率: {indicators.get('volume', {}).get('price_change', 'N/A')}%
"""
            self.result_text.setText(result_text)
            self.statusBar().showMessage(f"查詢完成: {stock_code}")
        else:
            self.result_text.setText(f"錯誤: {indicators.get('error', '未知錯誤')}")
            self.statusBar().showMessage(f"查詢失敗: {stock_code}")
    
    def analyze_multiple_stocks(self):
        """分析多筆股票"""
        if not self.stock_list:
            QMessageBox.warning(self, "警告", "請先在「股號管理」標籤頁載入或輸入股票代號")
            return
        
        analysis_type = "technical" if self.analysis_type_combo.currentIndex() == 0 else "info"
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(self.stock_list))
        self.progress_bar.setValue(0)
        
        self.result_table.setRowCount(0)
        self.statusBar().showMessage("分析中...")
        
        # 建立執行緒
        self.analysis_thread = StockAnalysisThread(self.stock_list, analysis_type)
        self.analysis_thread.progress.connect(self.update_progress)
        self.analysis_thread.finished.connect(self.display_analysis_results)
        self.analysis_thread.start()
    
    def update_progress(self, message):
        """更新進度"""
        self.statusBar().showMessage(message)
        self.progress_bar.setValue(self.progress_bar.value() + 1)
    
    def display_analysis_results(self, results):
        """顯示分析結果"""
        self.progress_bar.setVisible(False)
        self.result_table.setRowCount(len(results))
        
        row = 0
        for stock_code, result in results.items():
            if result.get("success"):
                if "current_price" in result:  # 技術指標分析
                    self.result_table.setItem(row, 0, QTableWidgetItem(stock_code))
                    self.result_table.setItem(row, 1, QTableWidgetItem(str(result.get("current_price", ""))))
                    self.result_table.setItem(row, 2, QTableWidgetItem(str(result.get("kd", {}).get("k", ""))))
                    self.result_table.setItem(row, 3, QTableWidgetItem(str(result.get("kd", {}).get("d", ""))))
                    self.result_table.setItem(row, 4, QTableWidgetItem(str(result.get("rsi", {}).get("value", ""))))
                    self.result_table.setItem(row, 5, QTableWidgetItem(str(result.get("macd", {}).get("macd", ""))))
                    self.result_table.setItem(row, 6, QTableWidgetItem(str(result.get("volume", {}).get("volume_trend", ""))))
                    self.result_table.setItem(row, 7, QTableWidgetItem(str(result.get("sma", {}).get("sma5", ""))))
                    self.result_table.setItem(row, 8, QTableWidgetItem(str(result.get("sma", {}).get("sma10", ""))))
                    self.result_table.setItem(row, 9, QTableWidgetItem(str(result.get("sma", {}).get("sma20", ""))))
                else:  # 基本資訊查詢
                    self.result_table.setItem(row, 0, QTableWidgetItem(stock_code))
                    data = result.get("data", [])
                    if data:
                        latest = data[-1]
                        self.result_table.setItem(row, 1, QTableWidgetItem(str(latest[6]) if len(latest) > 6 else ""))
            else:
                self.result_table.setItem(row, 0, QTableWidgetItem(stock_code))
                self.result_table.setItem(row, 1, QTableWidgetItem(f"錯誤: {result.get('error', '')}"))
            
            row += 1
        
        self.statusBar().showMessage(f"分析完成: {len(results)} 筆")
        QMessageBox.information(self, "完成", f"已分析 {len(results)} 筆股票")
    
    def export_to_excel(self):
        """匯出到 Excel"""
        if not self.stock_list:
            QMessageBox.warning(self, "警告", "沒有股票資料可匯出")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "儲存 Excel 檔案", "", "Excel Files (*.xlsx)"
        )
        
        if filename:
            try:
                self.statusBar().showMessage("匯出中...")
                ExcelExporter.export_multiple_stocks(self.stock_list, filename)
                QMessageBox.information(self, "成功", f"已匯出到: {filename}")
                self.statusBar().showMessage(f"已匯出到: {filename}")
            except Exception as e:
                QMessageBox.warning(self, "錯誤", f"匯出失敗: {str(e)}")
                self.statusBar().showMessage("匯出失敗")


def main():
    """主程式"""
    app = QApplication(sys.argv)
    window = StockAnalysisGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
