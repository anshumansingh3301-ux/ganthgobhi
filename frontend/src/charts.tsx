import {
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  BarChart,
  Bar,
  PieChart,
  Pie,
} from "recharts";
const colors = [
  "#9975ff",
  "#31cbd8",
  "#f49372",
  "#65d9a4",
  "#e78bc1",
  "#879cf6",
];
export function Chart({
  rows,
  keys,
  x,
  kind = "line",
}: {
  rows: any[];
  keys: string[];
  x: string;
  kind?: string;
}) {
  const tooltip = (
    <Tooltip
      contentStyle={{
        background: "var(--panel)",
        border: "1px solid var(--line)",
        borderRadius: 10,
      }}
      itemStyle={{ color: "var(--text)" }}
    />
  );
  const axes = (
    <>
      <CartesianGrid vertical={false} stroke="var(--line)" />
      <XAxis dataKey={x} tick={{ fontSize: 11, fill: "var(--muted)" }} />
      <YAxis width={38} tick={{ fontSize: 11, fill: "var(--muted)" }} />
      {tooltip}
    </>
  );
  return (
    <div className="chart">
      <ResponsiveContainer
        width="100%"
        height={225}
        minWidth={1}
        initialDimension={{ width: 280, height: 225 }}
      >
        {kind === "pie" ? (
          <PieChart>
            <Pie
              data={rows.map((a, i) => ({ ...a, fill: colors[i % 6] }))}
              dataKey={keys[0]}
              nameKey={x}
              innerRadius="52%"
              outerRadius="88%"
              stroke="none"
            />
            {tooltip}
          </PieChart>
        ) : kind === "bar" ? (
          <BarChart data={rows}>
            {axes}
            {keys.map((k, i) => (
              <Bar key={k} dataKey={k} fill={colors[i]} radius={[4, 4, 0, 0]} />
            ))}
          </BarChart>
        ) : (
          <LineChart data={rows}>
            {axes}
            {keys.map((k, i) => (
              <Line key={k} dataKey={k} stroke={colors[i]} strokeWidth={2.5} />
            ))}
          </LineChart>
        )}
      </ResponsiveContainer>
      <div className="row wrap">
        {(kind === "pie" ? rows.map((a) => a[x]) : keys).map((k, i) => (
          <small key={k} style={{ color: colors[i % 6] }}>
            ● {k}
          </small>
        ))}
      </div>
    </div>
  );
}
