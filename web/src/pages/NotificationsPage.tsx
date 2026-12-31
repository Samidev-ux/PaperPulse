import { useCallback, useState } from "react";
import { Link } from "react-router-dom";

import { listAlerts, markRead } from "../api/notifications";
import type { Page, Alert } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { AsyncView } from "../components/common/AsyncView";
import { Pagination } from "../components/common/Pagination";
import { formatDate } from "../utils/dates";
import { useAsync } from "../hooks/useAsync";

export function NotificationsPage() {
  const [page, setPage] = useState(1);
  const alerts = useAsync(useCallback(() => loadAndMarkRead(page), [page]));
  const canOpenPapers = useAuth().session?.role === "USER";

  return (
    <>
      <h1>Notifications</h1>
      <AsyncView state={alerts}>
        {(result) => (
          <>
            {result.items.length === 0 && <p>No notifications.</p>}
            <ul className="plain-list">
              {result.items.map((alert) => (
                <li key={alert.notificationId} className={`card ${alert.isRead ? "" : "unread"}`}>
                  <p>{alert.message}</p>
                  <p className="muted">
                    {formatDate(alert.createdAt)}
                    {!alert.isRead && " · new"}
                  </p>
                  {canOpenPapers && alert.paperId !== null && (
                    <Link to={`/papers/${alert.paperId}`}>Open paper</Link>
                  )}
                </li>
              ))}
            </ul>
            <Pagination page={result} onChange={setPage} />
          </>
        )}
      </AsyncView>
    </>
  );
}

/** Alerts keep their "new" mark while on screen; the server records them as read. */
async function loadAndMarkRead(page: number): Promise<Page<Alert>> {
  const result = await listAlerts(page);
  const unread = result.items.filter((alert) => !alert.isRead).map((a) => a.notificationId);
  if (unread.length > 0) await markRead(unread);
  return result;
}
