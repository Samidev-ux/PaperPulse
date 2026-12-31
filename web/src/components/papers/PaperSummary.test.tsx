import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { PaperSummary } from "./PaperSummary";

test("labels the parts of an AI summary and leaves other text alone", () => {
  render(<PaperSummary text={"Problem: Too slow.\nPlain sentence: with a colon."} />);

  expect(screen.getByText("Problem").tagName).toBe("STRONG");
  expect(screen.getByText("Plain sentence: with a colon.")).toBeTruthy();
});
