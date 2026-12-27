/** "cs.CL, cs.AI" -> ["cs.CL", "cs.AI"] */
export function splitList(text: string): string[] {
  return text
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean);
}
