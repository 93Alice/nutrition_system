from typing import Optional


_NOVA_LABEL_ZH: dict[int, str] = {
    1: "未加工 / 最低度加工食品",
    2: "廚房用加工食材",
    3: "加工食品",
    4: "超加工食品（Ultra-Processed）",
}


class NovaInterpreter:

    @staticmethod
    def interpret(nova_level: Optional[int]) -> Optional[str]:
        if nova_level is None:
            return None

        nova_zh = _NOVA_LABEL_ZH.get(nova_level, "")

        if nova_level == 4:
            return (
                f"【加工程度】此食品屬於 NOVA {nova_level} 級（{nova_zh}），"
                "含有工業化添加物，建議控制攝取頻率。"
            )
        if nova_level == 3:
            return (
                f"【加工程度】此食品屬於 NOVA {nova_level} 級（{nova_zh}），"
                "保存過程中可能增加鈉或糖含量，注意整體攝取量。"
            )

        return None