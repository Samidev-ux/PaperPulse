import type { Paper } from "../../api/types";
import { formatDate } from "../../utils/dates";

export function PaperStats({ paper }: { paper: Paper }) {
  const stars =
    paper.averageStars === null ? "not rated" : `★ ${paper.averageStars} (${paper.ratingCount})`;
  return (
    <p className="muted">
      {paper.category} · {formatDate(paper.publishedAt)} · cited {paper.citationCount} · {stars} ·{" "}
      {paper.likes} likes · {paper.dislikes} dislikes
    </p>
  );
}
