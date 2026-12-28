import { screen, waitFor } from "@testing-library/react";
import { expect, test } from "vitest";

import { PAPER, pageOf } from "../test/fixtures";
import { openApp } from "../test/openApp";
import { fakeServer } from "../test/fakeServer";

const OK = { body: { message: "Done." } };

test("likes, saves and rates a paper", async () => {
  const requests = fakeServer({
    "GET /api/papers/7": { body: PAPER },
    "PUT /api/papers/7/reaction": OK,
    "PUT /api/papers/7/rating": OK,
    "POST /api/reading-list": OK,
  });
  const user = openApp("/papers/7", "USER");
  const sent = (key: string) => requests.find((r) => r.key === key)?.body;

  await user.click(await screen.findByRole("button", { name: /^👍/ }));
  await user.click(screen.getByRole("button", { name: "Save to reading list" }));
  await user.selectOptions(screen.getByLabelText("Your rating"), "4");
  await user.click(screen.getByRole("button", { name: "Save rating" }));

  expect(sent("PUT /api/papers/7/reaction")).toEqual({ kind: "LIKE" });
  expect(sent("POST /api/reading-list")).toEqual({ paperId: 7 });
  expect(sent("PUT /api/papers/7/rating")).toEqual({ stars: 4, review: "" });
});

test("moves a saved paper to its next status", async () => {
  const item = { paperId: 7, title: "Saved", status: "READING", savedAt: PAPER.publishedAt };
  const requests = fakeServer({
    "GET /api/reading-list": { body: pageOf([item]) },
    "PATCH /api/reading-list/7": OK,
  });
  const user = openApp("/reading-list", "USER");

  await user.click(await screen.findByRole("button", { name: "Mark as done" }));

  expect(requests.find((r) => r.key.startsWith("PATCH"))?.body).toEqual({ status: "DONE" });
});

test("marks the alerts it shows as read", async () => {
  const alert = {
    notificationId: 3,
    paperId: 7,
    message: "[keyword agents] Language agents",
    createdAt: PAPER.publishedAt,
    isRead: false,
  };
  const requests = fakeServer({
    "GET /api/notifications": { body: pageOf([alert]) },
    "POST /api/notifications/read": OK,
  });
  openApp("/notifications", "USER");

  expect(await screen.findByText(alert.message)).toBeTruthy();
  await waitFor(() =>
    expect(requests.at(-1)?.body).toEqual({ notificationIds: [alert.notificationId] }),
  );
});

test("saves alert settings and offers email verification", async () => {
  const preferences = { categoryIds: [], keywords: [], emailEnabled: true, emailVerified: false };
  const category = { categoryId: 1, name: "NLP", sourceCodes: ["cs.CL"], keywords: [] };
  const requests = fakeServer({
    "GET /api/categories": { body: pageOf([category]) },
    "GET /api/notifications/preferences": { body: preferences },
    "PUT /api/notifications/preferences": { body: preferences },
    "POST /api/auth/email/code": OK,
  });
  const user = openApp("/alerts", "USER");

  await user.click(await screen.findByLabelText("NLP"));
  await user.type(screen.getByLabelText(/Keywords/), "agents, RAG");
  await user.click(screen.getByRole("button", { name: "Save settings" }));
  await user.click(screen.getByRole("button", { name: "Send me a code" }));

  expect(requests.find((r) => r.key.startsWith("PUT"))?.body).toEqual({
    categoryIds: [1],
    keywords: ["agents", "RAG"],
    emailEnabled: true,
  });
  expect(requests.at(-1)?.key).toBe("POST /api/auth/email/code");
});

test("shows why an action on a paper failed", async () => {
  fakeServer({
    "GET /api/papers/7": { body: PAPER },
    "POST /api/reading-list": { status: 409, body: { error: "Already on your reading list." } },
  });
  const user = openApp("/papers/7", "USER");

  await user.click(await screen.findByRole("button", { name: "Save to reading list" }));

  expect((await screen.findByRole("alert")).textContent).toBe("Already on your reading list.");
});

test("takes back a like, a rating and a saved paper", async () => {
  const mine = { ...PAPER, myReaction: "LIKE", myStars: 4, readingStatus: "UNREAD" };
  const requests = fakeServer({
    "GET /api/papers/7": { body: mine },
    "DELETE /api/papers/7/reaction": OK,
    "DELETE /api/papers/7/rating": OK,
    "DELETE /api/reading-list/7": OK,
  });
  const user = openApp("/papers/7", "USER");

  await user.click(await screen.findByRole("button", { name: /^👍/ }));
  await user.click(screen.getByRole("button", { name: "Remove rating" }));
  await user.click(screen.getByRole("button", { name: "Remove from reading list" }));

  const removed = requests.filter((r) => r.key.startsWith("DELETE")).map((r) => r.url);
  expect(removed).toEqual([
    "/api/papers/7/reaction",
    "/api/papers/7/rating",
    "/api/reading-list/7",
  ]);
});
