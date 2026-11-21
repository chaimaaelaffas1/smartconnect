import type { TicketCategory, TicketPriority, TicketStatus } from "../../types";
import {
  CATEGORY_LABELS,
  PRIORITY_LABELS,
  PRIORITY_STYLES,
  STATUS_LABELS,
  STATUS_STYLES,
} from "../../utils/labels";
import { Badge } from "../ui/Badge";

export function StatusBadge({ status }: { status: TicketStatus }) {
  return (
    <Badge className={STATUS_STYLES[status]}>{STATUS_LABELS[status]}</Badge>
  );
}

export function PriorityBadge({ priority }: { priority: TicketPriority }) {
  return (
    <Badge className={PRIORITY_STYLES[priority]}>
      {PRIORITY_LABELS[priority]}
    </Badge>
  );
}

export function CategoryBadge({ category }: { category: TicketCategory }) {
  return (
    <Badge className="bg-indigo-50 text-indigo-700">
      {CATEGORY_LABELS[category]}
    </Badge>
  );
}
