import { Navigate, Route, Routes } from "react-router-dom";

import { useAuth } from "./auth/AuthContext";
import { Layout } from "./components/common/Layout";
import type { NavItem } from "./components/common/Layout";
import { AlertSettingsPage } from "./pages/AlertSettingsPage";
import { CategoriesPage } from "./pages/CategoriesPage";
import { FetchPage } from "./pages/FetchPage";
import { LoginPage } from "./pages/LoginPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { PaperPage } from "./pages/PaperPage";
import { PapersPage } from "./pages/PapersPage";
import { ReadingListPage } from "./pages/ReadingListPage";
import { SignUpPage } from "./pages/SignUpPage";
import { SourcesPage } from "./pages/SourcesPage";

const USER_NAV: NavItem[] = [
  { to: "/papers", label: "Papers" },
  { to: "/reading-list", label: "Reading list" },
  { to: "/notifications", label: "Notifications" },
  { to: "/alerts", label: "Alert settings" },
];

const ADMIN_NAV: NavItem[] = [
  { to: "/sources", label: "Sources" },
  { to: "/categories", label: "Categories" },
  { to: "/fetch", label: "Fetching" },
  { to: "/notifications", label: "Notifications" },
];

export function App() {
  const { session } = useAuth();

  if (!session) {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignUpPage />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  const isAdmin = session.role === "ADMIN";

  return (
    <Routes>
      <Route element={<Layout items={isAdmin ? ADMIN_NAV : USER_NAV} />}>
        <Route path="/notifications" element={<NotificationsPage />} />
        {isAdmin ? (
          <>
            <Route path="/sources" element={<SourcesPage />} />
            <Route path="/categories" element={<CategoriesPage />} />
            <Route path="/fetch" element={<FetchPage />} />
          </>
        ) : (
          <>
            <Route path="/papers" element={<PapersPage />} />
            <Route path="/papers/:paperId" element={<PaperPage />} />
            <Route path="/reading-list" element={<ReadingListPage />} />
            <Route path="/alerts" element={<AlertSettingsPage />} />
          </>
        )}
        <Route path="*" element={<Navigate to={isAdmin ? "/sources" : "/papers"} replace />} />
      </Route>
    </Routes>
  );
}
