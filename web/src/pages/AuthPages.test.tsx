import { screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";

import { openApp } from "../test/openApp";
import { fakeServer } from "../test/fakeServer";

const SESSION = { token: "t", role: "USER", username: "newbie" };

test("logs in and out", async () => {
  const requests = fakeServer({
    "POST /api/auth/login": { body: SESSION },
  });
  const user = openApp("/");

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
  const user = openApp("/login");

  await user.type(screen.getByLabelText("Email"), "new@example.com");
  await user.type(screen.getByLabelText("Password"), "wrong");
  await user.click(screen.getByRole("button", { name: "Log in" }));

  expect((await screen.findByRole("alert")).textContent).toBe("Incorrect email or password.");
});

test("does not sign up when the passwords differ", async () => {
  const requests = fakeServer({});
  const user = openApp("/signup");

  await user.type(screen.getByLabelText(/Username/), "newbie");
  await user.type(screen.getByLabelText("Email"), "new@example.com");
  await user.type(screen.getByLabelText(/^Password/), "Strong@123");
  await user.type(screen.getByLabelText("Confirm password"), "Other@123");
  await user.click(screen.getByRole("button", { name: "Sign up" }));

  expect((await screen.findByRole("alert")).textContent).toBe("Passwords do not match.");
  expect(requests).toEqual([]);
});

test("returns to the login page when the session expires", async () => {
  fakeServer({
    "GET /api/papers": { status: 401, body: { error: "Session expired." } },
    "GET /api/categories": { body: { items: [] } },
  });
  openApp("/papers", "USER");

  expect(await screen.findByRole("heading", { name: "Log in" })).toBeTruthy();
});

test("explains when the server cannot be reached", async () => {
  vi.stubGlobal("fetch", () => Promise.reject(new TypeError("offline")));
  const user = openApp("/login");

  await user.type(screen.getByLabelText("Email"), "new@example.com");
  await user.type(screen.getByLabelText("Password"), "Strong@123");
  await user.click(screen.getByRole("button", { name: "Log in" }));

  expect((await screen.findByRole("alert")).textContent).toBe("Cannot reach the server.");
});
