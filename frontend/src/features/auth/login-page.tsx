import { zodResolver } from "@hookform/resolvers/zod";
import {
  ArrowRight,
  BriefcaseBusiness,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
} from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, Navigate, useLocation, useNavigate } from "react-router";
import { z } from "zod";
import { useAuth } from "@/app/auth-context";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { DEMO_ACCOUNTS } from "@/lib/constants";

const loginSchema = z.object({
  email: z.email("Enter a valid email address."),
  password: z.string().min(1, "Enter your password."),
});
type LoginValues = z.infer<typeof loginSchema>;

type LoginLocationState = { from?: { pathname?: string } };

export function LoginPage() {
  const { user, isReady, login } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const showDemo = import.meta.env.VITE_SHOW_DEMO_HINT === "true";
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  if (isReady && user) return <Navigate to="/jobs" replace />;

  const onSubmit = handleSubmit(async ({ email, password }) => {
    setServerError(null);
    try {
      await login(email.trim(), password);
      const state = location.state as LoginLocationState | null;
      await navigate(state?.from?.pathname ?? "/jobs", { replace: true });
    } catch (error) {
      setServerError(
        error instanceof Error
          ? error.message
          : typeof error === "object" &&
              error !== null &&
              "message" in error &&
              typeof error.message === "string"
            ? error.message
            : "Sign-in failed. Please try again.",
      );
    }
  });

  return (
    <main className="relative grid min-h-svh overflow-hidden bg-[#f7f8f5] text-[#17231f] lg:grid-cols-[1.08fr_0.92fr]">
      <div className="pointer-events-none absolute -top-48 -left-40 size-[34rem] rounded-full bg-[#dceee3] opacity-70 blur-3xl" />
      <section className="relative hidden flex-col justify-between overflow-hidden bg-[#173d31] px-12 py-10 text-white lg:flex xl:px-20 xl:py-14">
        <div className="absolute top-24 -right-36 size-[30rem] rounded-full border border-white/10" />
        <div className="absolute top-40 -right-20 size-[22rem] rounded-full border border-white/10" />
        <Brand light />
        <div className="relative max-w-xl pb-10">
          <p className="mb-5 text-xs font-semibold tracking-[0.24em] text-[#a8cfb9] uppercase">
            A little more human
          </p>
          <h1 className="max-w-lg text-5xl leading-[1.08] font-semibold tracking-[-0.04em] xl:text-6xl">
            Good people.
            <br />
            Better placed.
          </h1>
          <p className="mt-6 max-w-md text-base leading-7 text-white/70">
            A thoughtful home for your hiring pipeline, your team, and the
            conversations that move work forward.
          </p>
          <div className="mt-12 flex items-center gap-3 text-sm text-white/70">
            <div className="flex -space-x-2">
              {["M", "A", "J", "S"].map((initial, index) => (
                <span
                  key={initial}
                  className="grid size-8 place-items-center rounded-full border-2 border-[#173d31] bg-[#c4ddce] text-xs font-semibold text-[#224d3e]"
                  style={{ opacity: 1 - index * 0.08 }}
                >
                  {initial}
                </span>
              ))}
            </div>
            <span>Made for teams who care about the fit.</span>
          </div>
        </div>
        <p className="text-xs text-white/45">
          © 2026 TalentDesk. A calmer way to hire.
        </p>
      </section>

      <section className="relative flex min-h-svh items-center justify-center px-5 py-12 sm:px-10">
        <div className="w-full max-w-[420px]">
          <div className="mb-10 lg:hidden">
            <Brand />
          </div>
          <div className="mb-8">
            <p className="mb-3 text-xs font-semibold tracking-[0.2em] text-[#58836f] uppercase">
              Welcome back
            </p>
            <h2 className="text-3xl font-semibold tracking-[-0.035em]">
              Sign in to your desk
            </h2>
            <p className="mt-2 text-sm leading-6 text-stone-500">
              Pick up where your team left off.
            </p>
          </div>

          <form
            onSubmit={(event) => void onSubmit(event)}
            noValidate
            className="space-y-5"
          >
            <div>
              <label
                htmlFor="email"
                className="mb-2 block text-sm font-medium text-stone-700"
              >
                Work email
              </label>
              <div className="relative">
                <Mail
                  aria-hidden="true"
                  size={17}
                  className="absolute top-1/2 left-3.5 -translate-y-1/2 text-stone-400"
                />
                <Input
                  id="email"
                  type="email"
                  autoComplete="username"
                  placeholder="you@company.com"
                  aria-invalid={Boolean(errors.email)}
                  aria-describedby={errors.email ? "email-error" : undefined}
                  className="pl-10"
                  {...register("email")}
                />
              </div>
              {errors.email && (
                <p id="email-error" className="mt-1.5 text-xs text-rose-700">
                  {errors.email.message}
                </p>
              )}
            </div>
            <div>
              <div className="mb-2">
                <label
                  htmlFor="password"
                  className="text-sm font-medium text-stone-700"
                >
                  Password
                </label>
              </div>
              <div className="relative">
                <LockKeyhole
                  aria-hidden="true"
                  size={17}
                  className="absolute top-1/2 left-3.5 -translate-y-1/2 text-stone-400"
                />
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  aria-invalid={Boolean(errors.password)}
                  aria-describedby={
                    errors.password ? "password-error" : undefined
                  }
                  className="pr-12 pl-10"
                  {...register("password")}
                />
                <button
                  type="button"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  onClick={() => setShowPassword((visible) => !visible)}
                  className="absolute top-1/2 right-3 -translate-y-1/2 rounded p-1 text-stone-400 hover:text-stone-700"
                >
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
              {errors.password && (
                <p id="password-error" className="mt-1.5 text-xs text-rose-700">
                  {errors.password.message}
                </p>
              )}
            </div>
            {serverError && (
              <p
                role="alert"
                className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
              >
                {serverError}
              </p>
            )}
            <Button
              type="submit"
              disabled={isSubmitting}
              className="w-full justify-between px-5"
            >
              <span>{isSubmitting ? "Signing you in…" : "Sign in"}</span>
              <ArrowRight size={17} />
            </Button>
          </form>

          {showDemo && (
            <aside className="mt-6 rounded-2xl border border-[#d8e9dd] bg-[#edf5ef] p-4 text-xs text-[#345547]">
              <div className="mb-2 flex items-center gap-2 font-semibold">
                <BriefcaseBusiness size={14} /> Demo access
              </div>
              <p>
                Recruiter: <code>{DEMO_ACCOUNTS.recruiter.email}</code> /{" "}
                <code>{DEMO_ACCOUNTS.recruiter.password}</code>
              </p>
              <p className="mt-1">
                Viewer: <code>{DEMO_ACCOUNTS.viewer.email}</code> /{" "}
                <code>{DEMO_ACCOUNTS.viewer.password}</code>
              </p>
            </aside>
          )}
          <p className="mt-8 text-center text-xs text-stone-400">
            Protected workspace · Secure sign-in
          </p>
        </div>
      </section>
    </main>
  );
}

function Brand({ light = false }: { light?: boolean }) {
  return (
    <Link
      to="/login"
      className={`inline-flex w-fit items-center gap-3 rounded-xl ${light ? "text-white" : "text-[#173d31]"}`}
      aria-label="TalentDesk home"
    >
      <span
        className={`grid size-10 place-items-center rounded-xl ${light ? "bg-white/10" : "bg-[#1f604a] text-white"}`}
      >
        <BriefcaseBusiness size={20} strokeWidth={1.8} />
      </span>
      <span className="text-lg font-semibold tracking-[-0.04em]">
        TalentDesk
        <span
          className={`ml-0.5 ${light ? "text-[#afd4bd]" : "text-[#4a8d6c]"}`}
        >
          .
        </span>
      </span>
    </Link>
  );
}
