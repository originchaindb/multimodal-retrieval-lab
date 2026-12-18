// Generate a deterministic 224 × 224 RGB image for every color, shape, size and backdrop.
const backgrounds = {
  paper: "faf8ef",
  slate: "313a47",
  mist: "d8e5ec",
  sand: "eddbc4",
};
const inks = {
  red: "dc242c",
  orange: "f57b14",
  yellow: "ffce02",
  green: "118746",
  blue: "1c60d5",
  purple: "8739b8",
  pink: "f279b1",
  black: "121016",
};
const inside = {
  circle: (x, y) => x * x + y * y <= 1,
  square: (x, y) => Math.max(Math.abs(x), Math.abs(y)) <= 1,
  diamond: (x, y) => Math.abs(x) + Math.abs(y) <= 1,
  triangle: (x, y) => y <= 1 && Math.abs(x) * 2 <= y + 1,
};
export function* samples() {
  for (const [color, ink] of Object.entries(inks)) {
    for (const [shape, test] of Object.entries(inside)) {
      const label = color + " " + shape;
      for (const [collection, background] of Object.entries(backgrounds)) {
        for (const size of [54, 84]) {
          const id = [color, shape, collection, size].join("-");
          const pixels = new Uint8ClampedArray(224 * 224 * 3);
          const foreground = Buffer.from(ink, "hex");
          const paper = Buffer.from(background, "hex");
          for (let y = 0; y < 224; y++) {
            for (let x = 0; x < 224; x++) {
              const fill = test((x - 111.5) / size, (y - 111.5) / size);
              pixels.set(fill ? foreground : paper, (224 * y + x) * 3);
            }
          }
          yield { id, collection, label, pixels };
        }
      }
    }
  }
}
