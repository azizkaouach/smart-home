// Draws a syntax tree as in a syntax course. A tree is a nested list from Python:
// ["VP", ["V", "open"], ["NP", ["Det", "the"], ["N", "window"]]]

const SVG = "http://www.w3.org/2000/svg";
const ROW = 33, GAP = 14, LETTER = 8.6;
const MOVABLE = ["PP", "AdvP"]; // "in ten minutes", "now"

function make(name, attributes, text) {
  const element = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  if (text) element.textContent = text;
  return element;
}

export function drawTree(tree) {
  const svg = make("svg", { role: "img", "aria-label": words(tree).join(" ") });
  let right = 0, depth = 0;

  // Words are placed from left to right. A parent stands above the middle of its children.
  function place(node, level, inPhrase) {
    depth = Math.max(depth, level + 1);
    const [label, ...children] = node;
    const isPhrase = inPhrase || MOVABLE.includes(label); // the phrase whose attachment matters
    const kind = isPhrase ? "pp" : "";
    let x;
    if (typeof children[0] === "string") {
      const width = Math.max(children[0].length, label.length) * LETTER + GAP;
      x = right + width / 2;
      right += width;
      svg.append(make("line", { x1: x, y1: level * ROW + 20, x2: x, y2: (level + 1) * ROW + 4, class: kind }));
      svg.append(make("text", { x, y: (level + 1) * ROW + 18, class: `word ${kind}` }, children[0]));
    } else {
      const below = children.map((child) => [child, place(child, level + 1, isPhrase)]);
      x = (below[0][1] + below.at(-1)[1]) / 2;
      for (const [child, childX] of below) {
        const attached = MOVABLE.includes(child[0]) && !inPhrase;
        svg.append(make("line", { x1: x, y1: level * ROW + 20, x2: childX, y2: (level + 1) * ROW + 4,
          class: attached ? "pp attachment" : kind }));
      }
    }
    svg.append(make("text", { x, y: level * ROW + 16, class: `label ${kind}` }, label));
    return x;
  }

  place(tree, 0, false);
  const height = (depth + 1) * ROW - 6;
  svg.setAttribute("viewBox", `0 0 ${right} ${height}`);
  svg.setAttribute("preserveAspectRatio", "xMinYMin");
  svg.style.maxWidth = `${right * 1.15}px`;
  return svg;
}

function words(node) {
  return node.slice(1).flatMap((child) => (typeof child === "string" ? [child] : words(child)));
}
