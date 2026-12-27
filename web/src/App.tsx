import { Navigate, Route, Routes } from "react-router-dom";

import { useAuth } from "./auth/AuthContext";
import { Layout } from "./components/Layout";
import type { NavItem } from "./components/Layout";
import { AlertSettingsPage } from "./pages/AlertSettingsPage";
import { LoginPage } from "./pages/LoginPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { PaperPage } from "./pages/PaperPage";
import { PapersPage } from "./pages/PapersPage";
import { ReadingListPage } from "./pages/ReadingListPage";
import { SignUpPage } from "./pages/SignUpPage";

const USER_NAV: NavItem[] = [
  { to: "/papers", label: "Papers" },
  { to: "/reading-list", label: "Reading list" },
  { to: "/notifications", label: "Notifications" },
  { to: "/alerts", label: "Alert settings" },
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

  return (
    <Routes>
      <Route element={<Layout items={USER_NAV} />}>
        <Route path="/papers" element={<PapersPage />} />
        <Route path="/papers/:paperId" element={<PaperPage />} />
        <Route path="/reading-list" element={<ReadingListPage />} />
        <Route path="/notifications" element={<NotificationsPage />} />
        <Route path="/alerts" element={<AlertSettingsPage />} />
        <Route path="*" element={<Navigate to="/papers" replace />} />
      </Route>
    </Routes>
  );
}
