from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from typing import List, Dict
import re
import time
import random
import os
import warnings
from app.domain.interfaces.food_crawler import IFoodCrawler
from app.infrastructure.crawler.excel_parser import FDAExcelParser
from app.shared.dtos.raw_food_dto import RawFoodDTO

# FDA 網站爬蟲：自動化從台灣 FDA 消費者資訊網抓取食品資料
# 使用技術：Playwright（無頭瀏覽器）+ BeautifulSoup（HTML 解析）
#
# 爬蟲流程：
#   1. crawl_food_list()：瀏覽 FDA 食品列表頁，收集所有食品的詳情頁連結
#   2. crawl_food_detail()：對每筆食品詳情頁：
#      a. 點擊「匯出」按鈕下載 Excel 檔案
#      b. 呼叫 FDAExcelParser 解析 Excel 內容
#
# 爬蟲禮貌機制（Politeness）：
#   - 每次請求間隨機等待 1.5–4.0 秒（FoodIngestionService._be_gentle）
#   - 每 10 筆後進入 10–20 秒深度冷卻期（scripts/ingest_data.py）
#   - 模擬真實 Chrome 瀏覽器 User-Agent
#   - 失敗不中斷，記錄失敗清單後繼續（failed_items）
#
# 目標網址：https://consumer.fda.gov.tw/Food/tfnd.aspx?nodeID=178

class FDACrawler(IFoodCrawler):
    ENTRY_URL = "https://consumer.fda.gov.tw/index.aspx"
    FOOD_DB_LIST_URL = "https://consumer.fda.gov.tw/Food/TFND.aspx?nodeID=178"
    BASE_URL = "https://consumer.fda.gov.tw/Food/"

    def __init__(self, excel_parser: FDAExcelParser):
        self.excel_parser = excel_parser
        
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        self.download_dir = os.path.join(os.getcwd(), "downloads")
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir)
            
        warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
        self.failed_items: Dict[str, str] = {}

    def _random_sleep(self, min_sec: float = 1.0, max_sec: float = 3.0):
        time.sleep(random.uniform(min_sec, max_sec))

    def crawl_food_list(self, target_count: int = 10) -> List[str]:
        detail_paths = []
        current_page_num = 1
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent=self.user_agent)
            browser_page = context.new_page()
            
            try:
                print(f"[INFO] 正在存取列表頁面: {self.FOOD_DB_LIST_URL}")
                browser_page.goto(self.FOOD_DB_LIST_URL, wait_until="networkidle")

                search_btn = browser_page.locator("input[type='submit'][value='搜尋']").first
                if search_btn.is_visible():
                    search_btn.click()
                    browser_page.wait_for_selector("#ctl00_content_ListPanel", timeout=15000)
                
                while len(detail_paths) < target_count:
                    browser_page.wait_for_load_state("domcontentloaded")
                    soup = BeautifulSoup(browser_page.content(), "html.parser")
                    data_area = soup.find(id="ctl00_content_ListPanel")
                    
                    if not data_area: break

                    links = data_area.find_all("a", href=re.compile(r"tfndDetail\.aspx"))
                    for link in links:
                        path = link.get("href", "").strip()
                        link_text = link.get_text(strip=True)
                        if "id=" in path and "f=" in path and not link_text.isdigit():
                            if path not in detail_paths:
                                detail_paths.append(path)
                                if len(detail_paths) >= target_count: break
                    
                    if len(detail_paths) >= target_count: break
                    
                    next_page_btn = browser_page.locator("a[title='下一頁']").last
                    if next_page_btn.is_visible():
                        first_row_marker = browser_page.inner_text("#ctl00_content_ListPanel table tr:nth-child(2) td:first-child")
                        next_page_btn.click()
                        try:
                            browser_page.wait_for_function(
                                f"document.querySelector('#ctl00_content_ListPanel table tr:nth-child(2) td:first-child').innerText !== '{first_row_marker}'",
                                timeout=10000
                            )
                            current_page_num += 1
                        except Exception: pass
                        self._random_sleep(2, 4)
                    else: break
                            
                return detail_paths[:target_count]
            finally:
                browser.close()

    def crawl_food_detail(self, full_path: str) -> RawFoodDTO:
        f_match = re.search(r"f=([^&]+)", full_path)
        id_match = re.search(r"id=([^&]+)", full_path)
        unique_id = f"f{f_match.group(1) if f_match else '0'}_{id_match.group(1) if id_match else 'unknown'}"
        url = self.BASE_URL + full_path if not full_path.startswith("http") else full_path
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent=self.user_agent)
            browser_page = context.new_page()
            current_sample_name = "未知名稱"

            try:
                browser_page.goto(url, wait_until="networkidle")
                name_locator = browser_page.locator("#ctl00_content_lbFoodName")
                if name_locator.is_visible(timeout=5000):
                    current_sample_name = name_locator.inner_text().strip()
                
                export_btn = browser_page.locator("input[value*='匯出']").first
                if not export_btn.is_visible(timeout=5000):
                    raise RuntimeError(f"找不到匯出按鈕（UID: {unique_id}）")

                with browser_page.expect_download() as download_info:
                    export_btn.click()
                
                download = download_info.value
                file_path = os.path.join(self.download_dir, f"FDA_Food_{unique_id}.xlsx")
                download.save_as(file_path)
                
                return self.excel_parser.parse(file_path, unique_id)
                
            except Exception as e:
                self.failed_items[unique_id] = current_sample_name
                return RawFoodDTO(basic_info={"integration_code": unique_id, "sample_name_zh": current_sample_name, "error": str(e)}, nutrients=[])
            finally:
                browser.close()

    def print_failed_report(self):
        if not self.failed_items: return
        print(f"\n--- [錯誤報告] 共有 {len(self.failed_items)} 筆項目失敗 ---")
        for uid, name in self.failed_items.items():
            print(f"UID: {uid.ljust(15)} | 名稱: {name}")