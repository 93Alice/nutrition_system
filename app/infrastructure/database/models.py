from sqlalchemy import Column, Integer, String, Numeric, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship, declarative_base

# 資料庫 ORM 模型（SQLAlchemy）
# 對應資料庫中兩張核心資料表

Base = declarative_base()

class FoodORM(Base):
    # foods 資料表：存放食品基本資訊
    # 資料來源：台灣 FDA 食品資料庫（2026/4/30，共 2,213 筆）    
    __tablename__ = "foods"

    id = Column(Integer, primary_key=True, autoincrement=True)  # 自動遞增主鍵
    integration_code = Column(String(50), unique=True, index=True, nullable=False)  # FDA 整合編號（唯一索引），格式 "f{N}_{ID}"
    sample_name_zh = Column(String(255), nullable=False)  # 食品中文名稱，例如「大麥仁」
    sample_name_en = Column(String(255))                 # 英文名稱（可為空）
    category_name = Column(String(100), index=True)      # 食品分類（已建索引），例如「穀物類」
    content_description = Column(Text)                   # 內容物描述，記錄樣品狀態
    common_names = Column(Text)                           # 中文俗名（逗號分隔字串）
    waste_rate = Column(Numeric(5, 2), default=0)         # 廢棄率（Decimal 5,2）

    nutrients = relationship("FoodNutrientORM", back_populates="food", cascade="all, delete-orphan")

class FoodNutrientORM(Base):
    # food_nutrients 資料表：存放每種食品的各項營養素含量
    # 與 foods 為一對多關係（一筆食品對應約 70–100 筆營養素記錄）    
    __tablename__ = "food_nutrients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    food_id = Column(Integer, ForeignKey("foods.id", ondelete="CASCADE"), nullable=False) # 外鍵（→ foods.id），CASCADE DELETE
    
    nutrient_name = Column(String(100), index=True, nullable=False) # 營養素名稱（與 FDA 原始名稱一致）
    unit = Column(String(20)) # 單位（g / mg / ug / kcal / I.U. 等）
    value_per_100g = Column(String(100), nullable=False)  # 原始值字串（保留「微量」「<0.1」等特殊格式）
    numeric_value = Column(Numeric(12, 4), index=True)      # 已解析數值（Decimal 12,4，解析失敗時為 NULL）
    standard_deviation = Column(Numeric(12, 4))
    analysis_category = Column(String(100), index=True) # 分析類別（「一般成分」「礦物質」「維生素A」「胺基酸」等）

    food = relationship("FoodORM", back_populates="nutrients")

    # 唯一約束：(food_id, nutrient_name, analysis_category) 組合唯一
    __table_args__ = (  
        UniqueConstraint('food_id', 'nutrient_name', 'analysis_category', name='_food_nutrient_uc'),
    )