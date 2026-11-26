import {
  BriefcaseBusiness,
  CircleCheck,
  Clock3,
  UsersRound,
} from "lucide-react";
import type { ReactNode } from "react";
import { Can } from "@/app/guards/require-auth";
import { Button } from "@/components/ui/button";

export function WorkspaceHome({ title = "Good morning" }: { title?: string }) {
  const isJobs = title === "Good morning";
  return (
    <div className="animate-in fade-in duration-500">
      <div className="mb-8 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="mb-2 text-xs font-semibold tracking-[0.18em] text-[#5e8b73] uppercase">
            Your workspace
          </p>
          <h1 className="text-3xl font-semibold tracking-[-0.04em]">
            {isJobs ? "Good morning" : title}
            <span className="text-[#6ea386]">.</span>
          </h1>
          <p className="mt-2 text-sm text-stone-500">
            A clear view of your hiring, all in one place.
          </p>
        </div>
        {isJobs && (
          <Can role="recruiter">
            <Button disabled title="Available in Phase 2">
              <BriefcaseBusiness size={16} /> New job
            </Button>
          </Can>
        )}
      </div>
      <section
        className="grid gap-4 sm:grid-cols-3"
        aria-label="Hiring overview"
      >
        <Metric
          icon={<BriefcaseBusiness size={17} />}
          label="Active roles"
          value="—"
          note="Job tracking arrives next"
        />
        <Metric
          icon={<UsersRound size={17} />}
          label="Candidates"
          value="—"
          note="Your pipeline at a glance"
        />
        <Metric
          icon={<Clock3 size={17} />}
          label="To review"
          value="—"
          note="Keep the momentum going"
        />
      </section>
      <section className="mt-6 overflow-hidden rounded-3xl border border-stone-200/80 bg-white shadow-[0_12px_36px_-28px_rgba(26,48,38,0.22)]">
        <div className="flex items-center justify-between border-b border-stone-100 px-6 py-5">
          <div>
            <h2 className="text-base font-semibold">
              {isJobs ? "Your open roles" : `${title} workspace`}
            </h2>
            <p className="mt-1 text-xs text-stone-400">
              The next chapter is getting ready.
            </p>
          </div>
          <span className="rounded-full bg-[#eef5ef] px-3 py-1 text-[11px] font-semibold text-[#46765c]">
            Phase 1
          </span>
        </div>
        <div className="flex min-h-[300px] flex-col items-center justify-center px-6 py-12 text-center">
          <span className="mb-5 grid size-14 place-items-center rounded-2xl bg-[#edf5ef] text-[#43805e]">
            <CircleCheck size={24} strokeWidth={1.7} />
          </span>
          <h3 className="text-lg font-semibold">Your workspace is ready</h3>
          <p className="mt-2 max-w-sm text-sm leading-6 text-stone-500">
            You’re signed in and all set. Job and candidate tracking will appear
            here in the next phase.
          </p>
        </div>
      </section>
    </div>
  );
}

function Metric({
  icon,
  label,
  value,
  note,
}: {
  icon: ReactNode;
  label: string;
  value: string;
  note: string;
}) {
  return (
    <article className="rounded-2xl border border-stone-200/80 bg-white p-5 shadow-[0_12px_36px_-30px_rgba(26,48,38,0.2)]">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-stone-500">{label}</span>
        <span className="grid size-8 place-items-center rounded-lg bg-[#edf5ef] text-[#43805e]">
          {icon}
        </span>
      </div>
      <p className="mt-4 text-2xl font-semibold tracking-[-0.03em]">{value}</p>
      <p className="mt-1 text-[11px] text-stone-400">{note}</p>
    </article>
  );
}
