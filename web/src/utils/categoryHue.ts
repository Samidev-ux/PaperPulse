/** A steady colour for each category, including ones an Admin adds later. */
const HUE_STEP = 47;
const HUE_COUNT = 360;

export function categoryHue(name: string): number {
  return [...name].reduce((hue, letter) => (hue * HUE_STEP + letter.charCodeAt(0)) % HUE_COUNT, 0);
}
