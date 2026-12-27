import { changeStatus, savePaper } from "../../api/readingList";
import type { ReadingStatus } from "../../api/types";
import type { Action } from "../../hooks/useAction";
import { NEXT_STEP, STATUS_LABELS } from "../../utils/readingStatus";

interface Props {
  paperId: number;
  status: ReadingStatus | null;
  action: Action;
  onChanged: () => void;
}

/** Save a paper, or move a saved one to its next status. */
export function ReadingControls({ paperId, status, action, onChanged }: Props) {
  function update() {
    action.run(async () => {
      const reply = status
        ? await changeStatus(paperId, NEXT_STEP[status].status)
        : await savePaper(paperId);
      onChanged();
      return reply.message;
    });
  }

  return (
    <div className="row">
      {status && <span className="muted">{STATUS_LABELS[status]}</span>}
      <button type="button" disabled={action.busy} onClick={update}>
        {status ? NEXT_STEP[status].label : "Save to reading list"}
      </button>
    </div>
  );
}
