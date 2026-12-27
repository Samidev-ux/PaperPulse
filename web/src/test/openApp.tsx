import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";

import { App } from "../App";
import type { Role } from "../api/types";
import { AuthProvider } from "../auth/AuthContext";

/** Opens the whole app at an address, logged in when a role is given. */
export function openApp(path: string, role?: Role) {
  if (role) {
    const session = { token: "t", role, username: "newbie" };
    sessionStorage.setItem("paperpulse.session", JSON.stringify(session));
  }
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
  return userEvent.setup();
}
