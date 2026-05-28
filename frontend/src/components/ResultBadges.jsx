import { BADGE_COLOR_MAP } from "../constants/nutritionConfig";

export function ResultBadges({ badges }) {
  if (!badges || badges.length === 0) return null;

  return (
    <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
      {badges.map((badge) => {
        const style = BADGE_COLOR_MAP[badge.color_level] ?? BADGE_COLOR_MAP.info;
        return (
          <span
            key={badge.type}
            title={badge.tooltip ?? ""}
            style={{
              fontSize: 11,
              padding: "3px 10px",
              borderRadius: 20,
              background: style.bg,
              color:      style.color,
              border:     `0.5px solid ${style.border}`,
              cursor:     badge.tooltip ? "help" : "default",
            }}
          >
            {badge.label}
          </span>
        );
      })}
    </div>
  );
}