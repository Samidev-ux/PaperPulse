import type { Page } from "../../api/types";

interface Props {
  page: Page<unknown>;
  onChange: (page: number) => void;
}

export function Pagination({ page, onChange }: Props) {
  const pages = Math.max(1, Math.ceil(page.total / page.pageSize));
  if (pages === 1) return null;
  return (
    <nav className="row spread" aria-label="Pages">
      <button type="button" disabled={page.page <= 1} onClick={() => onChange(page.page - 1)}>
        Previous
      </button>
      <span className="muted">
        Page {page.page} of {pages}
      </span>
      <button type="button" disabled={page.page >= pages} onClick={() => onChange(page.page + 1)}>
        Next
      </button>
    </nav>
  );
}
