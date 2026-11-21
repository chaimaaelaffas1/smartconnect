import { useContext } from "react";

import { ToastContext } from "../context/toast-context";

export function useToast() {
  const context = useContext(ToastContext);
  if (context === undefined) {
    throw new Error("useToast doit être utilisé à l'intérieur d'un <ToastProvider>.");
  }
  return context;
}
