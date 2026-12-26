import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  XCircle,
} from "lucide-react";
import type { ComponentState } from "@/types/health";

interface StatusBadgeProps {
  status: ComponentState;
}

const STATUS_STYLES: Record<
  ComponentState,
  { label: string; className: string; Icon: typeof CheckCircle2 }
> = {
  ok: {
    label: "Online",
    className: "bg-emerald-50 text-emerald-800 border-emerald-200",
    Icon: CheckCircle2,
  },
  configured: {
    label: "Configured",
    className: "bg-sky-50 text-sky-800 border-sky-200",
    Icon: CheckCircle2,
  },
  not_configured: {
    label: "Pending setup",
    className: "bg-stone-100 text-stone-700 border-stone-300",
    Icon: Clock,
  },
  degraded: {
    label: "Needs attention",
    className: "bg-amber-50 text-amber-900 border-amber-300",
    Icon: AlertTriangle,
  },
  error: {
    label: "Error",
    className: "bg-red-50 text-red-800 border-red-200",
    Icon: XCircle,
  },
};

export function StatusBadge({ status }: StatusBadgeProps) {
  const { label, className, Icon } = STATUS_STYLES[status];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${className}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}
