import { NavLink, Outlet } from "react-router";
import { useAuth } from "@/features/auth/AuthContext";
import { Button } from "./Button";

const navItemClass = ({ isActive }: { isActive: boolean }) =>
  `block px-4 py-2 rounded-full text-sm ${
    isActive ? "bg-tint text-primary font-semibold" : "text-text-secondary hover:bg-tint"
  }`;

export function AppLayout() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen flex">
      <div className="rainbow-bar" aria-hidden="true" />
      <aside className="w-56 border-r border-border bg-surface p-4 flex flex-col">
      <div className="text-xl font-bold mb-6">Tech Recruit</div>
        <nav className="flex flex-col gap-1 flex-1">
          <NavLink to="/" end className={navItemClass}>
            Interviews
          </NavLink>
          <NavLink to="/candidates" className={navItemClass}>
            Candidates
          </NavLink>
          <NavLink to="/questions" className={navItemClass}>
            Question bank
          </NavLink>
          {user?.role === "Admin" && (
            <>
              <NavLink to="/admin/users" className={navItemClass}>
                Users
              </NavLink>
              <NavLink to="/admin/settings" className={navItemClass}>
                Settings
              </NavLink>
            </>
          )}
        </nav>
        <div className="border-t border-border pt-3">
          <p className="text-sm text-text-secondary mb-2">{user?.name}</p>
          <Button variant="secondary" className="w-full" onClick={() => logout()}>
            Log out
          </Button>
        </div>
      </aside>
      <main className="flex-1 p-6">
        <Outlet />
      </main>
    </div>
  );
}
