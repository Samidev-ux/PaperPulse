import type { Paper } from "../../api/types";
import { formatDate } from "../../utils/dates";

export function PaperStats({ paper }: { paper: Paper }) {
  const stars =
    paper.averageStars === null ? "Not rated" : `★ ${paper.averageStars} (${paper.ratingCount})`;
  return (
    <p className="muted meta">
      <span className="badge">{paper.category}</span>
      <span>{formatDate(paper.publishedAt)}</span>
      <span>Cited {paper.citationCount}</span>
      <span>{stars}</span>
      <span>👍 {paper.likes}</span>
      <span>👎 {paper.dislikes}</span>
    </p>
  );
}
