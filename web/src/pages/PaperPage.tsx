import { useCallback } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";

import { getPaper } from "../api/papers";
import { AsyncView } from "../components/common/AsyncView";
import { PaperActions } from "../components/papers/PaperActions";
import { PaperStats } from "../components/papers/PaperStats";
import { PaperSummary } from "../components/papers/PaperSummary";
import { useAsync } from "../hooks/useAsync";

export function PaperPage() {
  const paperId = Number(useParams().paperId);
  const navigate = useNavigate();
  // "default" means this page was opened directly, so there is nothing to go back to.
  const openedDirectly = useLocation().key === "default";
  const paper = useAsync(useCallback(() => getPaper(paperId), [paperId]));

  return (
    <>
      <button type="button" onClick={() => (openedDirectly ? navigate("/papers") : navigate(-1))}>
        Back
      </button>
      <AsyncView state={paper}>
        {(detail) => (
          <article>
            <h1>{detail.title}</h1>
            <PaperStats paper={detail} />
            <p>{detail.authors.join(", ")}</p>
            <p>
              <a href={detail.paperUrl} target="_blank" rel="noreferrer">
                Read on arXiv
              </a>
            </p>
            <section className="card">
              <h2>Summary</h2>
              <PaperSummary text={detail.summary} />
            </section>
            <section className="card">
              <h2>Abstract</h2>
              <p>{detail.abstract}</p>
            </section>
            <PaperActions paper={detail} onChanged={paper.reload} />
          </article>
        )}
      </AsyncView>
    </>
  );
}
