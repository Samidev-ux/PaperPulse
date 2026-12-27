import { NavLink, Outlet } from "react-router-dom";

import { useAuth } from "../../auth/AuthContext";

export interface NavItem {
  to: string;
  label: string;
}

export function Layout({ items }: { items: NavItem[] }) {
  const { session, signOut } = useAuth();
  return (
    <>
      <a className="skip-link" href="#content">
        Skip to content
      </a>
      <header className="header">
        <span className="brand">PaperPulse</span>
        <nav aria-label="Main">
          {items.map((item) => (
            <NavLink key={item.to} to={item.to}>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <span className="muted">{session?.username}</span>
        <button type="button" onClick={signOut}>
          Log out
        </button>
      </header>
      <main id="content" className="content">
        <Outlet />
      </main>
    </>
  );
}
