import { screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { todayUtc } from "../utils/dates";
import { PAPER, pageOf } from "../test/fixtures";
import { openApp } from "../test/openApp";
import { fakeServer } from "../test/fakeServer";

const REPLIES = {
  "GET /api/papers": { body: pageOf([PAPER], 25) },
  "GET /api/categories": { body: pageOf([]) },
  "GET /api/papers/7": { body: PAPER },
};

test("searches, filters to today, pages and opens a paper", async () => {
  const requests = fakeServer(REPLIES);
  const user = openApp("/papers", "USER");
  const lastSearch = () => requests.filter((r) => r.key === "GET /api/papers").at(-1)?.url ?? "";

  await user.type(await screen.findByLabelText("Keyword"), "agents");
  await user.click(screen.getByRole("button", { name: "Search" }));
  expect(lastSearch()).toContain("q=agents");

  await user.click(screen.getByRole("button", { name: "New today" }));
  expect(lastSearch()).toContain(`addedOn=${todayUtc()}`);

  await user.click(await screen.findByRole("button", { name: "Next" }));
  expect(lastSearch()).toContain("page=2");

  await user.click(screen.getByRole("link", { name: "Language agents" }));
  expect(await screen.findByText("A summary.")).toBeTruthy();
});

test("offers a retry when the list cannot be loaded", async () => {
  fakeServer({});
  openApp("/papers", "USER");

  expect(await screen.findByRole("button", { name: "Try again" })).toBeTruthy();
});
