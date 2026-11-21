import { formatNumber } from "../../utils/format";

interface ProgressBarProps {
  label: string;
  used: number;
  included: number;
  unit: string;
  decimals?: number;
}

export function ProgressBar({
  label,
  used,
  included,
  unit,
  decimals = 0,
}: ProgressBarProps) {
  const ratio = included > 0 ? used / included : 0;
  const percent = Math.min(100, Math.round(ratio * 100));
  // Vert/orange tant que tout va bien, ambre à partir de 80 %, rouge au-delà de 100 %
  const color =
    ratio >= 1 ? "bg-red-500" : ratio >= 0.8 ? "bg-amber-500" : "bg-brand-500";

  return (
    <div>
      <div className="mb-1 flex items-baseline justify-between text-sm">
        <span className="font-medium text-gray-700">{label}</span>
        <span className="text-gray-600">
          {formatNumber(used, decimals)} / {formatNumber(included, decimals)}{" "}
          {unit}
          <span
            className={
              ratio >= 1
                ? "ml-2 font-semibold text-red-600"
                : "ml-2 text-gray-400"
            }
          >
            {formatNumber(ratio * 100)} %
          </span>
        </span>
      </div>
      <div
        className="h-2.5 w-full overflow-hidden rounded-full bg-gray-200"
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
      >
        <div
          className={`h-full rounded-full ${color}`}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}
