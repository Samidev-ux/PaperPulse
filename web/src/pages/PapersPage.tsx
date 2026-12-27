import { useCallback } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { listCategories } from "../api/categories";
import { searchPapers } from "../api/papers";
import type { PaperSort } from "../api/types";
import { AsyncView } from "../components/AsyncView";
import { Pagination } from "../components/Pagination";
import { PaperFilters } from "../components/PaperFilters";
import type { Filters } from "../components/PaperFilters";
import { PaperStats } from "../components/PaperStats";
import { todayUtc } from "../format";
import { useAsync } from "../hooks/useAsync";

/** The search lives in the address, so Back, reload and bookmarks keep it. */
export function PapersPage() {
  const [params, setParams] = useSearchParams();
  const newToday = params.get("new") === "1";
  const filters: Filters = {
    q: params.get("q") ?? "",
    from: params.get("from") ?? "",
    to: params.get("to") ?? "",
    categoryId: params.get("categoryId") ?? "",
    sort: (params.get("sort") as PaperSort | null) ?? "relevant",
  };

  const search = params.toString();
  const papers = useAsync(
    useCallback(() => {
      const current = new URLSearchParams(search);
      return searchPapers({
        ...Object.fromEntries(current),
        addedOn: current.get("new") === "1" ? todayUtc() : undefined,
        sort: (current.get("sort") as PaperSort | null) ?? "relevant",
        page: Number(current.get("page")) || 1,
      });
    }, [search]),
  );
  const categories = useAsync(listCategories);

  function show(next: Filters, options: { newToday: boolean; page?: number }) {
    const entries = Object.entries(next).filter(([, value]) => value !== "");
    const address = new URLSearchParams(entries);
    if (options.newToday) address.set("new", "1");
    if (options.page && options.page > 1) address.set("page", String(options.page));
    setParams(address);
  }

  return (
    <>
      <div className="row spread">
        <h1>Papers</h1>
        <button type="button" aria-pressed={newToday}
          onClick={() => show(filters, { newToday: !newToday })}>
          New today
        </button>
      </div>
      <PaperFilters key={search} initial={filters} categories={categories.data ?? []}
        onApply={(next) => show(next, { newToday })} />
      <AsyncView state={papers}>
        {(result) => (
          <>
            <p className="muted">{result.total} results</p>
            {result.items.length === 0 && <p>Nothing found.</p>}
            <ul className="plain-list">
              {result.items.map((paper) => (
                <li key={paper.paperId} className="card">
                  <h2>
                    <Link to={`/papers/${paper.paperId}`}>{paper.title}</Link>
                  </h2>
                  <PaperStats paper={paper} />
                </li>
              ))}
            </ul>
            <Pagination page={result}
              onChange={(next) => show(filters, { newToday, page: next })} />
          </>
        )}
      </AsyncView>
    </>
  );
}
