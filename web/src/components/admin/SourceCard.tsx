import { useState } from "react";
import type { FormEvent } from "react";

import { updateSource } from "../../api/admin";
import type { Source, SourceChanges } from "../../api/types";
import { formatDateTime } from "../../utils/dates";
import { useAction } from "../../hooks/useAction";
import { Field } from "../common/Field";
import { Notice } from "../common/Notice";

export function SourceCard({ source, onChanged }: { source: Source; onChanged: () => void }) {
  const [baseUrl, setBaseUrl] = useState(source.baseUrl);
  const [apiKey, setApiKey] = useState("");
  const action = useAction();

  function change(changes: SourceChanges, done: string) {
    action.run(async () => {
      await updateSource(source.sourceId, changes);
      setApiKey("");
      onChanged();
      return done;
    });
  }

  function save(event: FormEvent) {
    event.preventDefault();
    change({ baseUrl, ...(apiKey && { apiKey }) }, "Source updated.");
  }

  return (
    <li className="card stack">
      <div className="row spread">
        <h2>{source.name}</h2>
        <button type="button" disabled={action.busy}
          onClick={() => change({ isActive: !source.isActive }, "Source updated.")}>
          {source.isActive ? "Turn off" : "Turn on"}
        </button>
      </div>
      <p className="muted">
        {source.isActive ? "Active" : "Not active"} · {source.lastStatus} · last used{" "}
        {formatDateTime(source.lastAccessedAt)}
        {source.pausedUntil && ` · paused until ${formatDateTime(source.pausedUntil)} UTC`}
      </p>
      <Notice error={action.error} message={action.message} />
      <form className="stack" onSubmit={save}>
        <Field label="Base URL" type="url" required value={baseUrl}
          onChange={(event) => setBaseUrl(event.target.value)} />
        <Field label="New API key" type="password" autoComplete="off" value={apiKey}
          hint={source.apiKey ? `Current: ${source.apiKey}` : "No key set"}
          onChange={(event) => setApiKey(event.target.value)} />
        <button type="submit" className="button-primary" disabled={action.busy}>
          Save
        </button>
      </form>
    </li>
  );
}
