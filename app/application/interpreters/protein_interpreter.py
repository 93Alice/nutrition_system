from typing import Optional


class ProteinInterpreter:

    @staticmethod
    def interpret(protein_quality: Optional[float]) -> Optional[str]:
        if protein_quality is None or protein_quality <= 0:
            return None
 
        if protein_quality >= 90:
            return (
                f"【蛋白質品質】胺基酸組成評分 {protein_quality:.0f}/100，"
                "必需胺基酸組成完整，屬於高品質蛋白質來源。"
            )
        if protein_quality >= 60:
            return (
                f"【蛋白質品質】胺基酸組成評分 {protein_quality:.0f}/100，"
                "蛋白質品質中等，可搭配互補食品（如豆 + 穀物）提升整體品質。"
            )
 
        return (
            f"【蛋白質品質】胺基酸組成評分 {protein_quality:.0f}/100，"
            "部分必需胺基酸不足，建議與高品質蛋白質食品搭配食用。"
        )
