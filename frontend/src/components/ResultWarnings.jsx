import { WARNING_COLOR_MAP, WARNING_ICON } from "../constants/nutritionConfig"

export function ResultWarnings({ warnings }) {
  if (!warnings || warnings.length === 0) return null;

  return (
    <div>
      {warnings.map((w, i) => {
        const style = WARNING_COLOR_MAP[w.level] ?? WARNING_COLOR_MAP.warning;
        const icon  = WARNING_ICON[w.level] ?? "⚠️";
        return (
          <div
            key={i}
            style={{
              background:   style.bg,
              border:       `0.5px solid ${style.border}`,
              borderRadius: 8,
              padding:      "8px 12px",
              fontSize:     13,
              color:        style.color,
              marginBottom: 6,
            }}
          >
            {icon} {w.message}
          </div>
        );
      })}
    </div>
  );
}