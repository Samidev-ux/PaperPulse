import { useCallback, useState } from "react";

import { listFetchLogs, listSources, startFetch } from "../api/admin";
import type { FetchLog } from "../api/types";
import { AsyncView } from "../components/common/AsyncView";
import { Notice } from "../components/common/Notice";
import { Pagination } from "../components/common/Pagination";
import { formatDateTime } from "../utils/dates";
import { useAction } from "../hooks/useAction";
import { useAsync } from "../hooks/useAsync";

export function FetchPage() {
  const [page, setPage] = useState(1);
  const logs = useAsync(useCallback(() => listFetchLogs(page), [page]));
  const sources = useAsync(listSources);
  const action = useAction();
  const nameOf = (sourceId: number) =>
    sources.data?.items.find((source) => source.sourceId === sourceId)?.name ?? `#${sourceId}`;

  function fetchNow() {
    action.run(async () => {
      const reply = await startFetch();
      logs.reload();
      return reply.message;
    });
  }

  return (
    <>
      <h1>Fetching</h1>
      <Notice error={action.error} message={action.message} />
      <div className="row card">
        <button type="button" className="button-primary" disabled={action.busy} onClick={fetchNow}>
          Fetch now
        </button>
        <button type="button" onClick={logs.reload}>
          Refresh log
        </button>
      </div>
      <AsyncView state={logs}>
        {(result) => (
          <>
            {result.items.length === 0 ? (
              <p>No fetches yet.</p>
            ) : (
              <LogTable logs={result.items} nameOf={nameOf} />
            )}
            <Pagination page={result} onChange={setPage} />
          </>
        )}
      </AsyncView>
    </>
  );
}

function LogTable({ logs, nameOf }: { logs: FetchLog[]; nameOf: (sourceId: number) => string }) {
  return (
    <div className="card table-scroll">
      <table>
        <thead>
          <tr>
            {["Started (UTC)", "Source", "Status", "Added", "Skipped", "Started by"].map((name) => (
              <th key={name} scope="col">
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {logs.map((log) => (
            <tr key={log.fetchLogId}>
              <td>{formatDateTime(log.startedAt)}</td>
              <td>{nameOf(log.sourceId)}</td>
              <td>
                {log.status}
                {log.errorMessage && <div className="muted">{log.errorMessage}</div>}
              </td>
              <td>{log.papersAdded}</td>
              <td>{log.papersSkipped}</td>
              <td>{log.trigger}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
