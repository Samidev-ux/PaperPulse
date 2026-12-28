/** AI summaries arrive as "Problem: …" lines; the opening of an abstract has no labels. */
const LABELLED_LINE = /^(Problem|Approach|Result):\s*(.*)$/;

export function PaperSummary({ text }: { text: string }) {
  return (
    <div className="summary">
      {text.split("\n").map((line) => {
        const [, label, rest] = LABELLED_LINE.exec(line) ?? [];
        return (
          <p key={line}>
            {label && <strong>{label}</strong>}
            {label ? rest : line}
          </p>
        );
      })}
    </div>
  );
}
