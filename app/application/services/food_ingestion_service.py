from app.domain.interfaces.food_repository import IFoodRepository
from app.domain.interfaces.food_crawler import IFoodCrawler
from app.infrastructure.crawler.parsers.raw_to_domain_parser import RawToDomainParser
from app.domain.entities.food import FoodEntity
import random
import time

# 食品資料匯入服務：透過爬蟲從 FDA 網站取得食品資料並儲存至資料庫
# 此服務為資料維護用途，非正常查詢路徑使用

class FoodIngestionService:
    def __init__(self, food_repo: IFoodRepository, crawler: IFoodCrawler):
        self.food_repo = food_repo
        self.crawler = crawler

    def ingest(self, food_code: str) -> FoodEntity:
        # 流程：
        #   1. _be_gentle()：隨機等待 1.5–4.0 秒（避免對 FDA 伺服器造成過大負荷）
        #   2. crawler.crawl_food_detail(food_code)：呼叫爬蟲取得原始 DTO
        #   3. RawToDomainParser.parse(raw_dto)：解析為領域實體
        #   4. food_repo.save(food_entity)：儲存至資料庫        
        self._be_gentle()
        raw_dto = self.crawler.crawl_food_detail(food_code)
    
        food_entity = RawToDomainParser.parse(raw_dto)
        self.food_repo.save(food_entity)
        
        return food_entity
    
    def _be_gentle(self):
        sleep_time = random.uniform(1.5, 4.0)
        time.sleep(sleep_time)    