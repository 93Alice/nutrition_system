from typing import Optional


_GL_LABEL_ZH: dict[str, str] = {
    "low":    "低升糖負荷（GL < 10）",
    "medium": "中升糖負荷（GL 10–20）",
    "high":   "高升糖負荷（GL > 20）",
}

class GlycemicInterpreter:

    @staticmethod
    def interpret(
        gl_value:    Optional[float],
        gi_estimate: Optional[float],
    ) -> Optional[str]:
        if gl_value is None or gi_estimate is None:
            return None
 
        from app.engines.configs.gi_reference import GIReference
        gl_category = GIReference.classify_gl(gl_value)
        gl_label    = _GL_LABEL_ZH.get(gl_category, "")
 
        if gl_category == "high":
            return (
                f"【升糖負荷】估算 GL ≈ {gl_value:.1f}（{gl_label}），"
                "建議搭配蛋白質、脂肪或纖維以減緩血糖波動。"
            )
        if gl_category == "medium":
            return (
                f"【升糖負荷】估算 GL ≈ {gl_value:.1f}（{gl_label}），"
                "糖尿病或血糖管理族群需注意份量控制。"
            )

        return None
