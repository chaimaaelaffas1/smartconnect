import type { UsageSummary } from "../../types";
import { formatMonth } from "../../utils/format";
import { ProgressBar } from "../ui/ProgressBar";

export function UsageLineCard({ usage }: { usage: UsageSummary }) {
  return (
    <div className="rounded-lg border border-gray-200 p-4">
      <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <p className="font-semibold text-gray-900">{usage.phone_number}</p>
          <p className="text-sm text-gray-500">{usage.plan_name}</p>
        </div>
        <p className="text-sm capitalize text-gray-500">
          {formatMonth(usage.period_month)}
        </p>
      </div>
      <div className="space-y-4">
        <ProgressBar
          label="Data"
          used={usage.data_used_gb}
          included={usage.data_included_gb}
          unit="Go"
          decimals={1}
        />
        <ProgressBar
          label="Appels"
          used={usage.voice_used_minutes}
          included={usage.voice_included_minutes}
          unit="min"
        />
        <ProgressBar
          label="SMS"
          used={usage.sms_used}
          included={usage.sms_included}
          unit="SMS"
        />
      </div>
    </div>
  );
}
