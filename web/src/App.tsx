import { Navigate, Route, Routes } from "react-router-dom";

import { useAuth } from "./auth/AuthContext";
import { Layout } from "./components/Layout";
import type { NavItem } from "./components/Layout";
import { LoginPage } from "./pages/LoginPage";
import { PaperPage } from "./pages/PaperPage";
import { PapersPage } from "./pages/PapersPage";
import { SignUpPage } from "./pages/SignUpPage";

const USER_NAV: NavItem[] = [{ to: "/papers", label: "Papers" }];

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
        <Route path="*" element={<Navigate to="/papers" replace />} />
      </Route>
    </Routes>
  );
}
