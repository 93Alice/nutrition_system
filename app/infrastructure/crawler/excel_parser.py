import pandas as pd
import os
from app.shared.dtos.raw_food_dto import RawFoodDTO

class FDAExcelParser:
    def parse(self, file_path: str, unique_id: str) -> RawFoodDTO:
        try:
            df = None
            try:
                df = pd.read_excel(file_path, header=None)
            except Exception:
                try:
                    tables = pd.read_html(file_path)
                    if tables:
                        df = tables[0]
                except Exception as e:
                    raise ValueError(f"檔案格式解析失敗: {str(e)}")

            if df is None or df.empty:
                raise ValueError("讀取到的 Excel 資料為空")

            df = df.fillna("N/A").astype(str)
            basic_info = {"integration_code": unique_id, "file_path": file_path}
            
            def find_value_by_label(label: str):
                for r_idx in range(min(15, len(df))):
                    row_list = df.iloc[r_idx].tolist()
                    for c_idx, cell_text in enumerate(row_list):
                        if label in cell_text:
                            if ":" in cell_text:
                                parts = cell_text.split(":", 1)
                                if len(parts) > 1 and parts[1].strip() and parts[1].strip() != "N/A":
                                    return parts[1].strip()
                            for next_c in range(c_idx + 1, len(row_list)):
                                potential_val = row_list[next_c].strip()
                                if potential_val and potential_val != "N/A":
                                    return potential_val
                return "N/A"

            basic_info.update({
                "sample_name_zh": find_value_by_label("樣品名稱"),
                "category_name": find_value_by_label("食品分類"),
                "sample_name_en": find_value_by_label("英文名稱"),
                "content_description": find_value_by_label("內容物描述"),
                "common_names": find_value_by_label("中文俗名"),
                "waste_rate": find_value_by_label("廢棄率")
            })

            nutrients = []
            start_idx = None
            for idx, row in df.iterrows():
                row_str_content = "".join(str(x) for x in row.tolist())
                if "分析項" in row_str_content or "每100克含量" in row_str_content:
                    start_idx = idx + 1
                    break
            
            if start_idx is not None:
                nutrient_df = df.iloc[start_idx:]
                current_category = "一般成分"
                for _, row in nutrient_df.iterrows():
                    row_list = [str(x).strip() for x in row.tolist()]
                    if not row_list: continue
                    name = row_list[0]
                    if not name or name == "N/A": continue
                    
                    other_columns = row_list[1:]
                    if all(val == "N/A" or not val for val in other_columns):
                        if name not in ["分析項", "單位", "每100克含量", "含量單位"]:
                            current_category = name
                        continue

                    if len(row_list) >= 3:
                        nutrients.append({
                            "nutrient_name": name,
                            "unit": row_list[1] if row_list[1] != "N/A" else "",
                            "value_per_100g": row_list[2].strip(),
                            "analysis_category": current_category
                        })

            return RawFoodDTO(basic_info=basic_info, nutrients=nutrients)
        except Exception as e:
            return RawFoodDTO(basic_info={"integration_code": unique_id, "error": str(e)}, nutrients=[])