import { changeStatus, removeSaved, savePaper } from "../../api/readingList";
import type { ReadingStatus } from "../../api/types";
import type { Action } from "../../hooks/useAction";
import { NEXT_STEP, STATUS_LABELS } from "../../utils/readingStatus";

interface Props {
  paperId: number;
  status: ReadingStatus | null;
  action: Action;
  onChanged: () => void;
}

/** Save a paper, move a saved one to its next status, or remove it. */
export function ReadingControls({ paperId, status, action, onChanged }: Props) {
  function send(change: () => Promise<{ message: string }>) {
    action.run(async () => {
      const reply = await change();
      onChanged();
      return reply.message;
    });
  }

  function update() {
    send(() => (status ? changeStatus(paperId, NEXT_STEP[status].status) : savePaper(paperId)));
  }

  return (
    <div className="row">
      {status && <span className="muted">{STATUS_LABELS[status]}</span>}
      <button type="button" disabled={action.busy} onClick={update}>
        {status ? NEXT_STEP[status].label : "Save to reading list"}
      </button>
      {status && (
        <button type="button" disabled={action.busy}
          onClick={() => send(() => removeSaved(paperId))}>
          Remove from reading list
        </button>
      )}
    </div>
  );
}
