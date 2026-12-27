import { screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { pageOf } from "../test/fixtures";
import { openApp } from "../test/openApp";
import { fakeServer } from "../test/fakeServer";

const SOURCE = {
  sourceId: 1,
  name: "arXiv",
  kind: "PAPERS",
  baseUrl: "https://export.arxiv.org/api/query",
  apiKey: "",
  isActive: true,
  lastStatus: "OK",
  lastAccessedAt: null,
  pausedUntil: null,
};

test("turns a source off without touching its key", async () => {
  const requests = fakeServer({
    "GET /api/admin/sources": { body: pageOf([SOURCE]) },
    "PUT /api/admin/sources/1": { body: SOURCE },
  });
  const user = openApp("/", "ADMIN");

  await user.click(await screen.findByRole("button", { name: "Turn off" }));

  expect(requests.find((r) => r.key.startsWith("PUT"))?.body).toEqual({ isActive: false });
});

test("adds a category from comma-separated lists", async () => {
  const category = { categoryId: 9, name: "Databases", sourceCodes: ["cs.DB"], keywords: [] };
  const requests = fakeServer({
    "GET /api/categories": { body: pageOf([]) },
    "POST /api/admin/categories": { status: 201, body: category },
  });
  const user = openApp("/categories", "ADMIN");

  await user.type(screen.getByLabelText("Name"), "Databases");
  await user.type(screen.getByLabelText(/arXiv codes/), "cs.DB, ");
  await user.click(screen.getByRole("button", { name: "Add category" }));

  expect((await screen.findByRole("status")).textContent).toContain("Databases");
  expect(requests.find((r) => r.key.startsWith("POST"))?.body).toEqual({
    name: "Databases",
    sourceCodes: ["cs.DB"],
    keywords: [],
  });
});

test("reports that a fetch is already running", async () => {
  fakeServer({
    "GET /api/admin/fetch-logs": { body: pageOf([]) },
    "GET /api/admin/sources": { body: pageOf([SOURCE]) },
    "POST /api/admin/fetch": { status: 409, body: { error: "A fetch is already running." } },
  });
  const user = openApp("/fetch", "ADMIN");

  await user.click(screen.getByRole("button", { name: "Fetch now" }));

  expect((await screen.findByRole("alert")).textContent).toBe("A fetch is already running.");
});

test("keeps admin screens away from normal users", async () => {
  fakeServer({
    "GET /api/papers": { body: pageOf([]) },
    "GET /api/categories": { body: pageOf([]) },
  });
  openApp("/sources", "USER");

  expect(await screen.findByRole("heading", { name: "Papers" })).toBeTruthy();
});
