"use client";

export function Sparkline({
  values,
  color = "#2563eb",
  height = 32,
  invert = false,
}: {
  values: number[];
  color?: string;
  height?: number;
  invert?: boolean;
}) {
  if (values.length === 0) return null;
  const max = Math.max(...values);
  const min = Math.min(...values);
  const range = max - min || 1;
  const w = 120;
  const stepX = w / Math.max(1, values.length - 1);
  const pts = values.map((v, i) => {
    const t = (v - min) / range;
    const y = invert ? t * (height - 4) + 2 : (1 - t) * (height - 4) + 2;
    return [i * stepX, y] as const;
  });
  const d = pts
    .map((p, i) => `${i === 0 ? "M" : "L"} ${p[0]} ${p[1]}`)
    .join(" ");
  const lastY = pts[pts.length - 1][1];

  return (
    <svg viewBox={`0 0 ${w} ${height}`} width="100%" height={height}>
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <circle cx={w} cy={lastY} r="2.5" fill={color} />
    </svg>
  );
}
