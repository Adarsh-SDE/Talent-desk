import {
  BriefcaseBusiness,
  Bot,
  FileText,
  UsersRound,
  LogOut,
  Sparkles,
  Moon,
  Sun,
} from "lucide-react";
import { lazy, Suspense, useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router";
import { useAuth } from "@/app/auth-context";
import { Button } from "@/components/ui/button";
const ChatPanel = lazy(() =>
  import("@/features/chat/chat-panel").then((module) => ({
    default: module.ChatPanel,
  })),
);
export function AppShell() {
  const { user, logout } = useAuth();
  const [theme, setTheme] = useState(
    () => localStorage.getItem("talentdesk.theme.v2") || "light",
  );
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("talentdesk.theme.v2", theme);
  }, [theme]);
  return (
    <div className="min-h-svh bg-[#f3f9ff] text-[#15344c]">
      <aside className="fixed inset-y-0 left-0 z-20 hidden w-[248px] flex-col border-r border-stone-200/80 bg-white px-5 py-6 lg:flex">
        <NavLink
          to="/jobs"
          className="mb-10 flex items-center gap-3 rounded-xl px-2 py-1"
        >
          <span className="grid size-10 place-items-center rounded-xl bg-[#1687c9] text-white">
            <BriefcaseBusiness size={20} />
          </span>
          <span className="text-lg font-semibold tracking-[-0.04em]">
            TalentDesk<span className="text-[#40a8e8]">.</span>
          </span>
        </NavLink>
        <p className="mb-3 px-3 text-[10px] font-bold tracking-[0.18em] text-stone-400 uppercase">
          Workspace
        </p>
        <nav aria-label="Main navigation" className="space-y-1">
          <NavLink
            to="/jobs"
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? "bg-[#e4f4ff] text-[#135b8d]" : "text-stone-600 hover:bg-stone-50"}`
            }
          >
            <BriefcaseBusiness size={17} /> Jobs
          </NavLink>
          <NavLink
            to="/candidates"
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? "bg-[#e4f4ff] text-[#135b8d]" : "text-stone-600 hover:bg-stone-50"}`
            }
          >
            <UsersRound size={17} /> Candidates
          </NavLink>
          <NavLink
            to="/documents"
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? "bg-[#e4f4ff] text-[#135b8d]" : "text-stone-600 hover:bg-stone-50"}`
            }
          >
            <FileText size={17} /> Documents
          </NavLink>
        </nav>
        <div className="mt-auto rounded-2xl bg-[#eaf6ff] p-4">
          <div className="mb-3 flex size-9 items-center justify-center rounded-xl bg-white text-[#1886c5] shadow-sm">
            <Sparkles size={17} />
          </div>
          <p className="text-sm font-semibold">A helpful hand</p>
          <p className="mt-1 text-xs leading-5 text-stone-500">
            Ask questions about candidates, jobs, and uploaded documents.
          </p>
          <p className="mt-3 inline-flex items-center gap-2 text-xs font-semibold text-[#1886c5]">
            <Bot size={14} /> Assistant is ready below
          </p>
        </div>
      </aside>

      <div className="lg:pl-[248px]">
        <header className="sticky top-0 z-10 flex h-[72px] items-center justify-between border-b border-stone-200/80 bg-[#f3f9ff]/90 px-5 backdrop-blur-xl sm:px-8">
          <NavLink
            to="/jobs"
            className="flex items-center gap-2 text-sm font-semibold tracking-tight lg:hidden"
          >
            <BriefcaseBusiness size={18} className="text-[#1886c5]" />{" "}
            TalentDesk
          </NavLink>
          <div className="hidden text-xs text-stone-400 sm:block">
            Your hiring, in good hands.
          </div>
          <nav
            aria-label="Mobile navigation"
            className="flex items-center gap-1 lg:hidden"
          >
            <NavLink
              to="/jobs"
              className={({ isActive }) =>
                `rounded-lg px-2 py-2 text-xs font-medium ${isActive ? "bg-[#e4f4ff] text-[#135b8d]" : "text-stone-500"}`
              }
            >
              Jobs
            </NavLink>
            <NavLink
              to="/candidates"
              className={({ isActive }) =>
                `rounded-lg px-2 py-2 text-xs font-medium ${isActive ? "bg-[#e4f4ff] text-[#135b8d]" : "text-stone-500"}`
              }
            >
              Candidates
            </NavLink>
            <NavLink
              to="/documents"
              className={({ isActive }) =>
                `rounded-lg px-2 py-2 text-xs font-medium ${isActive ? "bg-[#e4f4ff] text-[#135b8d]" : "text-stone-500"}`
              }
            >
              Documents
            </NavLink>
          </nav>
          <div className="flex items-center gap-3">
            <Button
              type="button"
              variant="ghost"
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
              title={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
              className="size-9 min-h-9 px-0"
              onClick={() =>
                setTheme((value) => (value === "dark" ? "light" : "dark"))
              }
            >
              {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
            </Button>
            {user && (
              <div className="hidden text-right sm:block">
                <p className="text-xs font-semibold text-stone-700">
                  {user.email}
                </p>
                <p className="mt-0.5 text-[10px] text-stone-400 capitalize">
                  {user.role}
                </p>
              </div>
            )}
            {user && (
              <span
                aria-label={`Role: ${user.role}`}
                className="grid size-9 place-items-center rounded-full bg-[#dff2ff] text-xs font-bold text-[#135b8d] uppercase"
              >
                {user.email.slice(0, 1)}
              </span>
            )}
            <Button
              type="button"
              variant="ghost"
              className="h-9 min-h-9 px-2.5 text-xs"
              onClick={logout}
            >
              <LogOut size={15} />
              <span className="hidden sm:inline">Sign out</span>
            </Button>
          </div>
        </header>
        <main className="mx-auto max-w-[1440px] px-5 py-8 sm:px-8 lg:px-10">
          <Outlet />
        </main>
      </div>
      <Suspense fallback={null}>
        <ChatPanel />
      </Suspense>
    </div>
  );
}
