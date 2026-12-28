import type { CSSProperties } from "react";

import type { Paper } from "../../api/types";
import { categoryHue } from "../../utils/categoryHue";
import { formatDate } from "../../utils/dates";

export function PaperStats({ paper }: { paper: Paper }) {
  const stars =
    paper.averageStars === null ? "Not rated" : `★ ${paper.averageStars} (${paper.ratingCount})`;
  return (
    <p className="muted meta">
      <span className="badge" style={{ "--hue": categoryHue(paper.category) } as CSSProperties}>
        {paper.category}
      </span>
      <span>{formatDate(paper.publishedAt)}</span>
      <span className="stat-citations">Cited {paper.citationCount}</span>
      <span className="stat-rating">{stars}</span>
      <span>👍 {paper.likes}</span>
      <span>👎 {paper.dislikes}</span>
    </p>
  );
}
