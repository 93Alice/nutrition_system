import sys
import os
import time
import random

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.infrastructure.database.session import SessionLocal
from app.infrastructure.repositories.food_repository import FoodRepository
from app.infrastructure.crawler.fda_crawler import FDACrawler
from app.infrastructure.crawler.excel_parser import FDAExcelParser
from app.application.services.food_ingestion_service import FoodIngestionService

# 批次資料匯入腳本：一次性從 FDA 網站爬取所有 ~2,213 筆食品資料
# 執行方式：python scripts/ingest_data.py
#
# 設計考量：
# 1. 跳過已存在記錄（增量更新）：
#    透過 food_repo.get_by_code 檢查是否已存在，避免重複爬取
#
# 2. 禮貌爬蟲機制（避免影響 FDA 伺服器）：
#    - 每次請求間隨機等待 1.5–4.0 秒（_be_gentle）
#    - 每 10 筆後深度冷卻 10–20 秒
#
# 3. 容錯設計：
#    單筆失敗不中斷整體流程，失敗清單於最後統一報告

def run_ingestion(limit: int = 2213):
    db = SessionLocal()

    crawler = FDACrawler(excel_parser=FDAExcelParser())
    food_repo = FoodRepository(db)
    ingestion_service = FoodIngestionService(food_repo=food_repo, crawler=crawler)

    print(f"--- 啟動全量資料補齊任務 (目標: {limit} 筆) ---")

    try:     
        target_ids = crawler.crawl_food_list(target_count=limit)
        process_count = len(target_ids)
        print(f"系統成功獲取 {process_count} 筆待處理編號。")

        success_count = 0
        fail_count = 0

        for idx, fda_id in enumerate(target_ids):       
            if food_repo.get_by_code(fda_id):
                print(f"[{idx+1}/{process_count}] 跳過已存在編號: {fda_id}")
                continue

            print(f"[{idx+1}/{process_count}] 正在抓取並儲存: {fda_id}...", end="", flush=True)
            try:            
                ingestion_service.ingest(fda_id)
                print(" [成功]")
                success_count += 1
            except Exception as e:
                print(f" [失敗: {str(e)}]")
                fail_count += 1

            if (idx + 1) % 10 == 0 and (idx + 1) < process_count:
                print(">> 達到階段批次，進入深度冷卻期...")
                time.sleep(random.uniform(10, 20))

        print("\n--- 任務執行結果 ---")
        print(f"成功補齊: {success_count} 筆")
        print(f"失敗筆數: {fail_count} 筆")
        print("資料補齊完成！")

    finally:
        db.close()


if __name__ == "__main__":  
    run_ingestion(limit=2213)
