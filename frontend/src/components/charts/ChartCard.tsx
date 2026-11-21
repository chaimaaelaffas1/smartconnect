import type { ReactNode } from "react";

import { Card } from "../ui/Card";

/** Cadre commun à tous les graphiques du dashboard. */
export function ChartCard({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return <Card title={title}>{children}</Card>;
}
