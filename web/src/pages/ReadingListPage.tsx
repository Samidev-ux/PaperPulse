import { useCallback, useState } from "react";
import { Link } from "react-router-dom";

import { listReadingList } from "../api/readingList";
import type { Page, ReadingItem } from "../api/types";
import { AsyncView } from "../components/common/AsyncView";
import { Notice } from "../components/common/Notice";
import { Pagination } from "../components/common/Pagination";
import { ReadingControls } from "../components/papers/ReadingControls";
import { formatDate } from "../utils/dates";
import { useAction } from "../hooks/useAction";
import { useAsync } from "../hooks/useAsync";
import { STATUS_LABELS } from "../utils/readingStatus";

export function ReadingListPage() {
  const [filter, setFilter] = useState({ status: "", page: 1 });
  const items = useAsync(
    useCallback(() => loadPage(filter.status, filter.page), [filter]),
  );

  return (
    <>
      <h1>Reading list</h1>
      <label className="field card">
        <span className="field-label">Status</span>
        <select value={filter.status}
          onChange={(event) => setFilter({ status: event.target.value, page: 1 })}>
          <option value="">All</option>
          {Object.entries(STATUS_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <AsyncView state={items}>
        {(result) => (
          <>
            {result.items.length === 0 && <p>No saved papers here.</p>}
            <ul className="plain-list">
              {result.items.map((item) => (
                <Entry key={item.paperId} item={item} onChanged={items.reload} />
              ))}
            </ul>
            <Pagination page={result} onChange={(page) => setFilter({ ...filter, page })} />
          </>
        )}
      </AsyncView>
    </>
  );
}

function Entry({ item, onChanged }: { item: ReadingItem; onChanged: () => void }) {
  const action = useAction();
  return (
    <li className="card">
      <h2>
        <Link to={`/papers/${item.paperId}`}>{item.title}</Link>
      </h2>
      <p className="muted">Saved {formatDate(item.savedAt)}</p>
      <Notice error={action.error} />
      <ReadingControls paperId={item.paperId} status={item.status} action={action}
        onChanged={onChanged} />
    </li>
  );
}

/** After the last paper on a page is removed, show the page before it. */
async function loadPage(status: string, page: number): Promise<Page<ReadingItem>> {
  const result = await listReadingList(status, page);
  return result.items.length > 0 || page === 1 ? result : loadPage(status, page - 1);
}
