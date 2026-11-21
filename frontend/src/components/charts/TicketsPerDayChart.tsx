import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { DayCount } from "../../types";
import { formatDayShort } from "../../utils/format";

export function TicketsPerDayChart({ data }: { data: DayCount[] }) {
  // Recharts lit un tableau d'objets : on prépare une étiquette lisible pour chaque jour
  const rows = data.map((item) => ({ label: formatDayShort(item.day), count: item.count }));

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} margin={{ top: 8, right: 16, bottom: 0, left: -20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
          <XAxis dataKey="label" tick={{ fontSize: 11 }} interval="preserveStartEnd" minTickGap={24} />
          <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
          <Tooltip />
          <Line
            type="monotone"
            dataKey="count"
            name="Tickets créés"
            stroke="#ea580c"
            strokeWidth={2}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
