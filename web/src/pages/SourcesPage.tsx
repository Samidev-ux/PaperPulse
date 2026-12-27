import { listSources } from "../api/admin";
import { AsyncView } from "../components/common/AsyncView";
import { SourceCard } from "../components/admin/SourceCard";
import { useAsync } from "../hooks/useAsync";

export function SourcesPage() {
  const sources = useAsync(listSources);
  return (
    <>
      <h1>Sources</h1>
      <AsyncView state={sources}>
        {(result) => (
          <ul className="plain-list">
            {result.items.map((source) => (
              <SourceCard key={source.sourceId} source={source} onChanged={sources.reload} />
            ))}
          </ul>
        )}
      </AsyncView>
    </>
  );
}
