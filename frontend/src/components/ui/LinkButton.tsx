import { Link } from "react-router-dom";
import type { LinkProps } from "react-router-dom";

interface LinkButtonProps extends LinkProps {
  variant?: "primary" | "secondary";
}

const VARIANTS = {
  primary: "bg-brand-600 text-white hover:bg-brand-700",
  secondary:
    "bg-white text-gray-700 ring-1 ring-inset ring-gray-300 hover:bg-gray-50",
} as const;

export function LinkButton({
  variant = "primary",
  className = "",
  ...rest
}: LinkButtonProps) {
  return (
    <Link
      className={`inline-flex items-center justify-center rounded-lg px-4 py-2 text-sm font-medium transition focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 ${VARIANTS[variant]} ${className}`}
      {...rest}
    />
  );
}
