import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { CountItem, TicketStatus } from "../../types";
import { STATUS_LABELS } from "../../utils/labels";

export function StatusBarChart({ data }: { data: CountItem[] }) {
  const rows = data.map((item) => ({
    name: STATUS_LABELS[item.key as TicketStatus] ?? item.key,
    count: item.count,
  }));

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        {/* layout="vertical" : barres horizontales, plus lisibles avec des libellés longs et sur mobile */}
        <BarChart
          data={rows}
          layout="vertical"
          margin={{ top: 8, right: 16, bottom: 0, left: 8 }}
        >
          <CartesianGrid
            strokeDasharray="3 3"
            stroke="#e5e7eb"
            horizontal={false}
          />
          <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
          <YAxis
            type="category"
            dataKey="name"
            width={130}
            tick={{ fontSize: 11 }}
          />
          <Tooltip />
          <Bar
            dataKey="count"
            name="Tickets"
            fill="#f97316"
            radius={[0, 4, 4, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
