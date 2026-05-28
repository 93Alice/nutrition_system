from typing import Dict, List

# 共線性（Collinearity）處理政策
# 問題：動物性蛋白食品中，蛋白質、磷、菸鹼素、B1、B2 高度共線（r > 0.85）
#       若全部計入加分，會讓肉類食品因「同一來源的多種營養素」而獲得不公平的高分
# 解法：在同一共線性群組中，只讓評分最高的營養素保留完整分數，
#       其餘同群組的貢獻乘以阻尼因子（damping_factor）降低重複計分

# 群組 1：蛋白質群（動物性蛋白食品中高度共線）
#   含：蛋白質、磷、菸鹼素、維生素 B1、維生素 B2
#   適用：肉類、魚貝類、蛋類、乳品類
#   阻尼因子：0.4（次要共線營養素只計 40% 的貢獻）

# 群組 2：乳品礦物質群（牛奶中鈣/磷/鉀固定比例）
#   含：鈣、磷、鉀
#   適用：乳品類
#   阻尼因子：0.5

# 群組 3：B 群維生素（穀物強化添加時同步升高）
#   含：維生素 B1、B2、菸鹼素、葉酸
#   適用：穀物類、糕餅點心類
#   阻尼因子：0.5

class CollinearityPolicy:
    GROUPS: List[Dict] = [
        {
            "name":           "protein_cluster",
            "nutrients":      ["protein", "phosphorus", "niacin", "vitamin_b1", "vitamin_b2"],
            "damping_factor": 0.4,
            "applies_to":     ["肉類", "魚貝類", "蛋類", "乳品類"],
            "rationale":      "動物性蛋白食品中，蛋白質/磷/B群高度共線（r > 0.85）",
        },
        {
            "name":           "dairy_mineral_cluster",
            "nutrients":      ["calcium", "phosphorus", "potassium"],
            "damping_factor": 0.5,
            "applies_to":     ["乳品類"],
            "rationale":      "乳品的鈣/磷/鉀共線（牛奶礦物質組成固定）",
        },
        {
            "name":           "b_vitamin_cluster",
            "nutrients":      ["vitamin_b1", "vitamin_b2", "niacin", "folate"],
            "damping_factor": 0.5,
            "applies_to":     ["穀物類", "糕餅點心類"],
            "rationale":      "穀物類食品強化添加 B 群時，各 B 群同步升高",
        },
    ]

    @classmethod
    def get_applicable_groups(cls, category: str) -> List[Dict]:
        applicable = []
        for group in cls.GROUPS:
            applies_to = group.get("applies_to", [])
            if not applies_to:
                applicable.append(group)
            elif any(tag in category for tag in applies_to):
                applicable.append(group)
        return applicable

    @classmethod
    def apply_dampening(
        cls,
        contributions: Dict[str, float],
        category: str,
    ) -> Dict[str, float]:
        result = dict(contributions)  

        for group in cls.get_applicable_groups(category):
            nutrients_in_group = group["nutrients"]
            damping            = group["damping_factor"]


            group_items = [
                (name, result[name])
                for name in nutrients_in_group
                if name in result and result[name] > 0
            ]


            if len(group_items) <= 1:
                continue


            group_items.sort(key=lambda x: x[1], reverse=True)

            for i, (name, original) in enumerate(group_items):
                if i == 0:
                    continue 
                result[name] = round(original * damping, 3)

        return result