import type { ReactNode } from "react";

type AlertType = "error" | "success" | "info" | "warning";

const STYLES: Record<AlertType, string> = {
  error: "border-red-200 bg-red-50 text-red-800",
  success: "border-green-200 bg-green-50 text-green-800",
  info: "border-blue-200 bg-blue-50 text-blue-800",
  warning: "border-amber-200 bg-amber-50 text-amber-800",
};

interface AlertProps {
  type?: AlertType;
  className?: string;
  children: ReactNode;
}

export function Alert({ type = "info", className = "", children }: AlertProps) {
  return (
    <div
      role={type === "error" ? "alert" : "status"}
      className={`rounded-lg border px-4 py-3 text-sm ${STYLES[type]} ${className}`}
    >
      {children}
    </div>
  );
}
