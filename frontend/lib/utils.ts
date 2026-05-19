import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function categoryToBadgeClass(category: string): string {
  switch (category) {
    case "vitamin":
      return "bg-cat-vitamin-tint text-[#8B6E0E]";
    case "mineral":
      return "bg-cat-mineral-tint text-[#2B5BC4]";
    case "omega":
      return "bg-cat-omega-tint text-[#A65322]";
    case "probiotic":
      return "bg-cat-probiotic-tint text-[#66478F]";
    default:
      return "bg-cat-other-tint text-muted";
  }
}

export function severityToBadgeClass(severity: string): string {
  switch (severity) {
    case "info":
      return "bg-sig-info-tint text-sig-info";
    case "warning":
      return "bg-sig-warn-tint text-sig-warn";
    case "danger":
      return "bg-sig-danger-tint text-sig-danger";
    default:
      return "bg-bg-2 text-muted";
  }
}
