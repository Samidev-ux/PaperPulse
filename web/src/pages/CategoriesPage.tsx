import { useState } from "react";
import type { FormEvent } from "react";

import { addCategory } from "../api/admin";
import { listCategories } from "../api/categories";
import { AsyncView } from "../components/common/AsyncView";
import { Field } from "../components/common/Field";
import { Notice } from "../components/common/Notice";
import { useAction } from "../hooks/useAction";
import { useAsync } from "../hooks/useAsync";
import { splitList } from "../utils/splitList";

const EMPTY = { name: "", codes: "", keywords: "" };

export function CategoriesPage() {
  const categories = useAsync(listCategories);
  const [form, setForm] = useState(EMPTY);
  const action = useAction();
  const set = (name: keyof typeof EMPTY) => (event: { target: { value: string } }) =>
    setForm((current) => ({ ...current, [name]: event.target.value }));

  function add(event: FormEvent) {
    event.preventDefault();
    action.run(async () => {
      const added = await addCategory(form.name, splitList(form.codes), splitList(form.keywords));
      setForm(EMPTY);
      categories.reload();
      return `Category "${added.name}" added.`;
    });
  }

  return (
    <>
      <h1>Categories</h1>
      <form className="card stack" onSubmit={add}>
        <h2>Add a category</h2>
        <Notice error={action.error} message={action.message} />
        <Field label="Name" required maxLength={50} value={form.name} onChange={set("name")} />
        <Field label="arXiv codes" hint="Comma-separated, for example cs.CL, cs.AI"
          value={form.codes} onChange={set("codes")} />
        <Field label="Keywords" hint="Comma-separated" value={form.keywords}
          onChange={set("keywords")} />
        <button type="submit" className="button-primary" disabled={action.busy}>
          Add category
        </button>
      </form>
      <AsyncView state={categories}>
        {(items) => (
          <ul className="plain-list">
            {items.map((category) => (
              <li key={category.categoryId} className="card">
                <h2>{category.name}</h2>
                <p className="muted">
                  Codes: {category.sourceCodes.join(", ") || "none"} · Keywords:{" "}
                  {category.keywords.join(", ") || "none"}
                </p>
              </li>
            ))}
          </ul>
        )}
      </AsyncView>
    </>
  );
}
