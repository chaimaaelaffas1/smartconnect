import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

import type { CountItem, TicketCategory } from "../../types";
import { CATEGORY_LABELS } from "../../utils/labels";
import { EmptyState } from "../ui/EmptyState";

const COLORS = [
  "#ea580c",
  "#2563eb",
  "#16a34a",
  "#9333ea",
  "#0891b2",
  "#ca8a04",
  "#6b7280",
];

export function CategoryPieChart({ data }: { data: CountItem[] }) {
  // On n'affiche pas les catégories à 0 (tranches invisibles qui encombrent la légende)
  const rows = data
    .filter((item) => item.count > 0)
    .map((item) => ({
      name: CATEGORY_LABELS[item.key as TicketCategory] ?? item.key,
      value: item.count,
    }));

  if (rows.length === 0) return <EmptyState title="Aucune donnée" />;

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={rows}
            dataKey="value"
            nameKey="name"
            innerRadius={50}
            outerRadius={90}
            paddingAngle={2}
          >
            {rows.map((row, index) => (
              <Cell key={row.name} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
