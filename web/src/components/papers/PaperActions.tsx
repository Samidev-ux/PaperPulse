import { useState } from "react";
import type { FormEvent } from "react";

import { ratePaper, reactToPaper } from "../../api/papers";
import type { PaperDetail, ReactionKind } from "../../api/types";
import { useAction } from "../../hooks/useAction";
import { Notice } from "../common/Notice";
import { ReadingControls } from "./ReadingControls";

const STAR_CHOICES = [1, 2, 3, 4, 5];
const REVIEW_MAX_LENGTH = 500;
const REACTIONS: { kind: ReactionKind; label: string }[] = [
  { kind: "LIKE", label: "👍 Like" },
  { kind: "DISLIKE", label: "👎 Dislike" },
];

/** What a user can do with one paper: react, save and rate. */
export function PaperActions({ paper, onChanged }: { paper: PaperDetail; onChanged: () => void }) {
  const [stars, setStars] = useState(paper.myStars ?? 0);
  const [review, setReview] = useState(paper.myReview ?? "");
  const action = useAction();

  function send(change: () => Promise<{ message: string }>) {
    action.run(async () => {
      const reply = await change();
      onChanged();
      return reply.message;
    });
  }

  function rate(event: FormEvent) {
    event.preventDefault();
    send(() => ratePaper(paper.paperId, stars, review));
  }

  return (
    <section className="card stack" aria-label="Your activity">
      <Notice error={action.error} message={action.message} />
      <div className="row">
        {REACTIONS.map(({ kind, label }) => (
          <button key={kind} type="button" aria-pressed={paper.myReaction === kind}
            disabled={action.busy} onClick={() => send(() => reactToPaper(paper.paperId, kind))}>
            {label}
          </button>
        ))}
      </div>
      <ReadingControls paperId={paper.paperId} status={paper.readingStatus} action={action}
        onChanged={onChanged} />
      <form className="stack" onSubmit={rate}>
        <label className="field">
          <span className="field-label">Your rating</span>
          <select required value={stars || ""} onChange={(e) => setStars(Number(e.target.value))}>
            <option value="" disabled>
              Choose stars
            </option>
            {STAR_CHOICES.map((count) => (
              <option key={count} value={count}>
                {"★".repeat(count)}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="field-label">Review (optional)</span>
          <textarea maxLength={REVIEW_MAX_LENGTH} value={review}
            onChange={(event) => setReview(event.target.value)} />
        </label>
        <button type="submit" className="button-primary" disabled={action.busy}>
          Save rating
        </button>
      </form>
    </section>
  );
}
