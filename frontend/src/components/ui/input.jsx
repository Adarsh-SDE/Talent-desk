import { cn } from "@/lib/utils";
export function Input({ className, ...props }) {
  return (
    <input
      className={cn(
        "h-11 w-full rounded-xl border border-sky-200 bg-white px-3.5 text-sm text-stone-900 shadow-sm placeholder:text-stone-400 focus:border-sky-600 focus:ring-4 focus:ring-sky-600/10 focus:outline-none",
        className,
      )}
      {...props}
    />
  );
}
