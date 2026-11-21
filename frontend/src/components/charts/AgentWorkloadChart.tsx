import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { AgentWorkload } from "../../types";
import { EmptyState } from "../ui/EmptyState";

export function AgentWorkloadChart({ data }: { data: AgentWorkload[] }) {
  if (data.length === 0) return <EmptyState title="Aucun agent" />;

  const rows = data.map((agent) => ({
    name: agent.agent_name,
    active: agent.active_tickets,
    done: agent.done_tickets,
  }));

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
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
            width={120}
            tick={{ fontSize: 11 }}
          />
          <Tooltip />
          <Legend />
          {/* stackId identique : les deux barres s'empilent */}
          <Bar
            dataKey="active"
            name="En cours de traitement"
            stackId="workload"
            fill="#f97316"
          />
          <Bar
            dataKey="done"
            name="Traités"
            stackId="workload"
            fill="#16a34a"
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
