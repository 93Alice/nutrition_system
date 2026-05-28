export function ExplanationCard({ text, isOpener = false, type = "default" }) {
  const style = _getStyle(isOpener, type);

  return (
    <div
      style={{
        background:   style.bg,
        border:       `0.5px solid ${style.border}`,
        borderRadius: 8,
        padding:      "10px 12px",
        marginBottom: 8,
        fontSize:     13,
        lineHeight:   1.6,
      }}
    >
      {text}
    </div>
  );
}

function _getStyle(isOpener, type) {
  if (isOpener) {
    return { bg: "#eff6ff", border: "#93c5fd" }; 
  }
  switch (type) {
    case "positive": return { bg: "#f0fdf4", border: "#86efac" };
    case "negative": return { bg: "#fffbeb", border: "#fcd34d" };
    default:         return { bg: "#f9fafb", border: "#e5e7eb" };
  }
}