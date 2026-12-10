// The live Game of Life divider (.life-divider--live): once it comes into view, its pattern runs a
// few generations, one per --tick, for 5 s at most, then settles on the last one. It reads its seed
// from the static mask in css/components/life.css (unit squares, "M<x> <y>h1v1h-1z"), as many whole
// copies as cover its width, and draws each generation as a new mask tile, repeated across the
// width as the static one is, so a divider that widens later stays filled. The band is a bounded
// universe: cells outside it are dead, so Conway's rules hold on its three rows. Under reduced
// motion it stays static.
const MAX_RUN_MS = 5000;
const SQUARE = /M(\d+) (\d+)h1v1h-1z/g;

function seed(divider) {
  const mask = getComputedStyle(divider).maskImage;
  const encoded = mask.match(/data:image\/svg\+xml,(.+?)"\)/);
  if (!encoded) {
    return null;
  }
  const svg = decodeURIComponent(encoded[1]);
  const box = svg.match(/viewBox='0 0 (\d+) (\d+)'/);
  if (!box) {
    return null;
  }
  return {
    width: Number(box[1]),
    height: Number(box[2]),
    cells: [...svg.matchAll(SQUARE)].map(([, x, y]) => [Number(x), Number(y)]),
  };
}

function step(grid, cols, rows) {
  const next = new Uint8Array(cols * rows);
  for (let y = 0; y < rows; y += 1) {
    for (let x = 0; x < cols; x += 1) {
      let neighbours = 0;
      for (let dy = -1; dy <= 1; dy += 1) {
        for (let dx = -1; dx <= 1; dx += 1) {
          const nx = x + dx;
          const ny = y + dy;
          const inside = nx >= 0 && nx < cols && ny >= 0 && ny < rows;
          if ((dx || dy) && inside && grid[ny * cols + nx]) {
            neighbours += 1;
          }
        }
      }
      const index = y * cols + x;
      next[index] = neighbours === 3 || (neighbours === 2 && grid[index]) ? 1 : 0;
    }
  }
  return next;
}

function mask(grid, cols, rows) {
  let path = "";
  for (let y = 0; y < rows; y += 1) {
    for (let x = 0; x < cols; x += 1) {
      if (grid[y * cols + x]) {
        path += `M${x} ${y}h1v1h-1z`;
      }
    }
  }
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 ${cols} ${rows}' shape-rendering='crispEdges'><path d='${path}'/></svg>`;
  return `url("data:image/svg+xml,${encodeURIComponent(svg)}")`;
}

function run(divider) {
  const pattern = seed(divider);
  const style = getComputedStyle(divider);
  const cell = Number.parseFloat(style.getPropertyValue("--cell")) || 8;
  const tick = Number.parseFloat(style.getPropertyValue("--tick")) || 400;
  if (!pattern) {
    return;
  }
  const rows = pattern.height;
  const copies = Math.max(1, Math.ceil(divider.clientWidth / (pattern.width * cell)));
  const cols = copies * pattern.width;
  let grid = new Uint8Array(cols * rows);
  for (let offset = 0; offset < cols; offset += pattern.width) {
    for (const [x, y] of pattern.cells) {
      grid[y * cols + offset + x] = 1;
    }
  }
  divider.style.maskSize = `${cols * cell}px 100%`;
  const generations = Math.floor(MAX_RUN_MS / tick);
  let done = 0;
  const timer = window.setInterval(() => {
    grid = step(grid, cols, rows);
    divider.style.maskImage = mask(grid, cols, rows);
    done += 1;
    if (done >= generations) {
      window.clearInterval(timer);
    }
  }, tick);
}

if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (entry.isIntersecting) {
        observer.unobserve(entry.target);
        run(entry.target);
      }
    }
  });
  for (const divider of document.querySelectorAll(".life-divider--live")) {
    observer.observe(divider);
  }
}
