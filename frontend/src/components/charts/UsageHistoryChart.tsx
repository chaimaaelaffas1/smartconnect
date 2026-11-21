import {
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface UsageHistoryChartProps {
  rows: { month: string; value: number }[];
  included: number; // quantité incluse dans le forfait (ligne de référence)
  unit: string;
  label: string;
}

export function UsageHistoryChart({
  rows,
  included,
  unit,
  label,
}: UsageHistoryChartProps) {
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={rows}
          margin={{ top: 8, right: 16, bottom: 0, left: -8 }}
        >
          <CartesianGrid
            strokeDasharray="3 3"
            stroke="#e5e7eb"
            vertical={false}
          />
          <XAxis dataKey="month" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} />
          <Tooltip formatter={(value) => [`${String(value)} ${unit}`, label]} />
          <ReferenceLine
            y={included}
            stroke="#dc2626"
            strokeDasharray="4 4"
            label={{
              value: "Inclus dans le forfait",
              position: "insideTopRight",
              fontSize: 11,
              fill: "#dc2626",
            }}
          />
          <Bar
            dataKey="value"
            name={label}
            fill="#f97316"
            radius={[4, 4, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
