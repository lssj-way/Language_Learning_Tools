import { NavLink, Outlet } from "react-router-dom";
import { useStatus } from "../lib/useStatus";
import { useThemeEffect } from "../lib/settings";
import { Icon } from "./Icon";
import { MockBadge } from "./Badges";

const NAV = [
  { to: "/", label: "ホーム", icon: "home", end: true },
  { to: "/documents", label: "教材", icon: "docs" },
  { to: "/vocab", label: "単語帳", icon: "book" },
  { to: "/review", label: "復習", icon: "cards" },
  { to: "/audio", label: "音声", icon: "audio" },
  { to: "/settings", label: "設定", icon: "settings" },
];

export function Layout() {
  useThemeEffect();
  const { data: status, isError } = useStatus();

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-30 border-b border-stone-200 bg-stone-50/90 backdrop-blur dark:border-stone-800 dark:bg-stone-950/90">
        <div className="mx-auto flex h-14 max-w-7xl items-center gap-4 px-4">
          <NavLink to="/" className="flex items-center gap-2 font-semibold tracking-tight">
            <img src="/icon.svg" alt="" className="h-7 w-7" />
            <span className="hidden sm:inline">Multilingual Learning Platform</span>
            <span className="sm:hidden">MLP</span>
          </NavLink>
          <nav className="ml-auto hidden items-center gap-1 md:flex" aria-label="メイン">
            {NAV.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.end}
                className={({ isActive }) =>
                  `rounded-lg px-3 py-1.5 text-sm font-medium ${
                    isActive
                      ? "bg-accent-100 text-accent-900 dark:bg-accent-900/50 dark:text-accent-100"
                      : "text-stone-600 hover:bg-stone-200 dark:text-stone-300 dark:hover:bg-stone-800"
                  }`
                }
              >
                {n.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2 md:ml-2">
            {status?.llm.is_mock && <MockBadge label="AI: モック" />}
            {isError && <span className="chip bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-200">API未接続</span>}
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 pt-4 pb-24 md:pb-10">
        <Outlet />
      </main>

      <nav
        aria-label="モバイルナビゲーション"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-stone-200 bg-white/95 backdrop-blur md:hidden dark:border-stone-800 dark:bg-stone-900/95"
        style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
      >
        <ul className="grid grid-cols-6">
          {NAV.map((n) => (
            <li key={n.to}>
              <NavLink
                to={n.to}
                end={n.end}
                className={({ isActive }) =>
                  `flex flex-col items-center gap-0.5 py-2 text-[11px] ${
                    isActive ? "text-accent-700 dark:text-accent-300" : "text-stone-500 dark:text-stone-400"
                  }`
                }
              >
                <Icon name={n.icon} className="h-5 w-5" />
                {n.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}
