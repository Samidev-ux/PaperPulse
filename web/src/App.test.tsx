import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { expect, test } from "vitest";

import { App } from "./App";
import { AuthProvider } from "./auth/AuthContext";
import { fakeServer } from "./test/server";

function open(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
  return userEvent.setup();
}

const SESSION = { token: "t", role: "USER", username: "newbie" };

test("logs in and out", async () => {
  const requests = fakeServer({ "POST /api/auth/login": { body: SESSION } });
  const user = open("/");

  await user.type(screen.getByLabelText("Email"), "new@example.com");
  await user.type(screen.getByLabelText("Password"), "Strong@123");
  await user.click(screen.getByRole("button", { name: "Log in" }));

  expect(await screen.findByText("newbie")).toBeTruthy();
  expect(requests[0]?.body).toEqual({ email: "new@example.com", password: "Strong@123" });
  await user.click(screen.getByRole("button", { name: "Log out" }));
  expect(screen.getByRole("heading", { name: "Log in" })).toBeTruthy();
});

test("shows the server's reason when login fails", async () => {
  fakeServer({
    "POST /api/auth/login": { status: 401, body: { error: "Incorrect email or password." } },
  });
  const user = open("/login");

  await user.type(screen.getByLabelText("Email"), "new@example.com");
  await user.type(screen.getByLabelText("Password"), "wrong");
  await user.click(screen.getByRole("button", { name: "Log in" }));

  expect((await screen.findByRole("alert")).textContent).toBe("Incorrect email or password.");
});

test("does not sign up when the passwords differ", async () => {
  const requests = fakeServer({});
  const user = open("/signup");

  await user.type(screen.getByLabelText(/Username/), "newbie");
  await user.type(screen.getByLabelText("Email"), "new@example.com");
  await user.type(screen.getByLabelText(/^Password/), "Strong@123");
  await user.type(screen.getByLabelText("Confirm password"), "Other@123");
  await user.click(screen.getByRole("button", { name: "Sign up" }));

  expect((await screen.findByRole("alert")).textContent).toBe("Passwords do not match.");
  expect(requests).toEqual([]);
});
