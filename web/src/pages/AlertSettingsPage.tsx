import { useCallback, useState } from "react";
import type { FormEvent } from "react";

import { listCategories } from "../api/categories";
import { getPreferences, savePreferences } from "../api/notifications";
import type { Category, SavedPreferences } from "../api/types";
import { AsyncView } from "../components/common/AsyncView";
import { EmailVerification } from "../components/alerts/EmailVerification";
import { Field } from "../components/common/Field";
import { Notice } from "../components/common/Notice";
import { useAction } from "../hooks/useAction";
import { useAsync } from "../hooks/useAsync";
import { splitList } from "../utils/splitList";

export function AlertSettingsPage() {
  const settings = useAsync(
    useCallback(
      async () => ({
        categories: await listCategories(),
        preferences: await getPreferences(),
      }),
      [],
    ),
  );

  return (
    <>
      <h1>Alert settings</h1>
      <AsyncView state={settings}>
        {({ categories, preferences }) => (
          <>
            <PreferenceForm categories={categories} initial={preferences} />
            {!preferences.emailVerified && <EmailVerification onVerified={settings.reload} />}
          </>
        )}
      </AsyncView>
    </>
  );
}

function PreferenceForm({
  categories,
  initial,
}: {
  categories: Category[];
  initial: SavedPreferences;
}) {
  const [followed, setFollowed] = useState(initial.categoryIds);
  const [keywords, setKeywords] = useState(initial.keywords.join(", "));
  const [emailEnabled, setEmailEnabled] = useState(initial.emailEnabled);
  const action = useAction();

  function toggle(categoryId: number) {
    setFollowed((current) =>
      current.includes(categoryId)
        ? current.filter((id) => id !== categoryId)
        : [...current, categoryId],
    );
  }

  function save(event: FormEvent) {
    event.preventDefault();
    action.run(async () => {
      await savePreferences({
        categoryIds: followed,
        keywords: splitList(keywords),
        emailEnabled,
      });
      return "Alert settings saved.";
    });
  }

  return (
    <form className="card stack" onSubmit={save}>
      <Notice error={action.error} message={action.message} />
      <fieldset className="row">
        <legend>Categories to follow</legend>
        {categories.map((category) => (
          <label key={category.categoryId}>
            <input type="checkbox" checked={followed.includes(category.categoryId)}
              onChange={() => toggle(category.categoryId)} />{" "}
            {category.name}
          </label>
        ))}
      </fieldset>
      <Field label="Keywords" hint="Separate with commas. Up to 20." value={keywords}
        onChange={(event) => setKeywords(event.target.value)} />
      <label>
        <input type="checkbox" checked={emailEnabled}
          onChange={(event) => setEmailEnabled(event.target.checked)} />{" "}
        Send me alerts by email
      </label>
      <button type="submit" className="button-primary" disabled={action.busy}>
        Save settings
      </button>
    </form>
  );
}
