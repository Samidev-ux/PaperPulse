import { useState } from "react";
import type { FormEvent } from "react";

import type { Category, PaperSort } from "../../api/types";
import { Field } from "../common/Field";

const SORT_LABELS: Record<PaperSort, string> = {
  relevant: "Most relevant",
  top_rated: "Top rated",
  most_cited: "Most cited",
  newest: "Newest",
};

export interface Filters {
  q: string;
  from: string;
  to: string;
  categoryId: string;
  sort: PaperSort;
}

interface Props {
  initial: Filters;
  categories: Category[];
  onApply: (filters: Filters) => void;
}

export function PaperFilters({ initial, categories, onApply }: Props) {
  const [filters, setFilters] = useState(initial);
  const set = (name: keyof Filters) => (event: { target: { value: string } }) =>
    setFilters((current) => ({ ...current, [name]: event.target.value }));

  function submit(event: FormEvent) {
    event.preventDefault();
    onApply(filters);
  }

  return (
    <form className="card row" onSubmit={submit} role="search">
      <Field label="Keyword" type="search" maxLength={100} value={filters.q} onChange={set("q")} />
      <label className="field">
        <span className="field-label">Category</span>
        <select value={filters.categoryId} onChange={set("categoryId")}>
          <option value="">All</option>
          {categories.map((category) => (
            <option key={category.categoryId} value={category.categoryId}>
              {category.name}
            </option>
          ))}
        </select>
      </label>
      <Field label="From" type="date" value={filters.from} onChange={set("from")} />
      <Field label="To" type="date" value={filters.to} onChange={set("to")} />
      <label className="field">
        <span className="field-label">Sort by</span>
        <select value={filters.sort} onChange={set("sort")}>
          {Object.entries(SORT_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <button type="submit" className="button-primary">
        Search
      </button>
    </form>
  );
}
