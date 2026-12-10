// Live backgrounds (.backdrop): the Game of Life (data-backdrop="life") or a pixel space scene
// (data-backdrop="space"), drawn on a canvas under the content, cells and stars on the 8 px cell grid
// (--cell), in the motif colour tokens, one generation or star frame per --tick.
//
// Each background has a pause toggle (.backdrop__control). The choice is kept in localStorage under
// "antoine-design:motion" ("paused" or "playing") and applies to every background of the site; with
// no choice, backgrounds play. Under prefers-reduced-motion they start paused whatever the choice,
// and a switch to reduce pauses them; the toggle still plays one for the visitor who asks.
// data-start="paused" holds one paused on load whatever the choice (the preview catalog). Only one
// background plays at a time on a page. A playing background stops drawing while it is off screen or
// the tab is hidden; a paused one keeps its last frame, still. A resize redraws once it settles, and
// seeds a new colony only when the cell grid changes size.
const STORAGE_KEY = "antoine-design:motion";
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const backdrops = [];

function storedChoice() {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

function storeChoice(choice) {
  try {
    localStorage.setItem(STORAGE_KEY, choice);
  } catch {
    // Storage blocked: the choice lasts for this page only.
  }
}

function startsPlaying(element) {
  if (element.dataset.start === "paused" || reducedMotion.matches) {
    return false;
  }
  return storedChoice() !== "paused";
}

function tickOf(element) {
  return Number.parseFloat(getComputedStyle(element).getPropertyValue("--tick")) || 400;
}

// Custom properties hold light-dark() pairs: a probe's computed colour resolves them in the theme
// the backdrop renders in.
function resolveColours(probe, names) {
  return Object.fromEntries(
    names.map((name) => {
      probe.style.color = `var(--color-${name})`;
      return [name, getComputedStyle(probe).color];
    }),
  );
}

function randomCell(cols, rows) {
  return [Math.floor(Math.random() * cols), Math.floor(Math.random() * rows)];
}

const GLIDER = [
  [1, 0],
  [2, 1],
  [0, 2],
  [1, 2],
  [2, 2],
];

// Conway's Game of Life on a torus, every cell in the dim motif tone: low contrast on purpose.
// When the colony stalls (the same population for twelve generations), a few gliders drop in.
function life() {
  let cols = 0;
  let rows = 0;
  let cells = new Uint8Array(0);
  let stalled = 0;
  let lastPopulation = -1;

  const set = (x, y) => {
    cells[((y + rows) % rows) * cols + ((x + cols) % cols)] = 1;
  };

  const dropGliders = (count) => {
    for (let index = 0; index < count; index += 1) {
      const [x, y] = randomCell(cols, rows);
      for (const [dx, dy] of GLIDER) {
        set(x + dx, y + dy);
      }
    }
  };

  return {
    colours: ["motif-dim"],
    resize(nextCols, nextRows) {
      cols = nextCols;
      rows = nextRows;
      cells = new Uint8Array(cols * rows);
      for (let index = 0; index < cells.length; index += 1) {
        cells[index] = Math.random() < 0.16 ? 1 : 0;
      }
      dropGliders(3);
      // A still frame worth looking at: let the soup settle into structures first.
      for (let generation = 0; generation < 40; generation += 1) {
        this.step();
      }
    },
    step() {
      const next = new Uint8Array(cols * rows);
      let population = 0;
      for (let y = 0; y < rows; y += 1) {
        for (let x = 0; x < cols; x += 1) {
          let neighbours = 0;
          for (let dy = -1; dy <= 1; dy += 1) {
            for (let dx = -1; dx <= 1; dx += 1) {
              if (dx || dy) {
                neighbours += cells[((y + dy + rows) % rows) * cols + ((x + dx + cols) % cols)];
              }
            }
          }
          const index = y * cols + x;
          const alive = neighbours === 3 || (neighbours === 2 && cells[index] === 1);
          next[index] = alive ? 1 : 0;
          population += next[index];
        }
      }
      cells = next;
      stalled = population === lastPopulation ? stalled + 1 : 0;
      lastPopulation = population;
      if (stalled >= 12 || population < (cols * rows) / 50) {
        dropGliders(4);
        stalled = 0;
      }
    },
    draw(context, colours, size) {
      context.fillStyle = colours["motif-dim"];
      for (let y = 0; y < rows; y += 1) {
        for (let x = 0; x < cols; x += 1) {
          const index = y * cols + x;
          if (cells[index]) {
            context.fillRect(x * size, y * size, size, size);
          }
        }
      }
    },
  };
}

// A pixel space scene: square stars on the cell grid that blink on and off, and a small galaxy of
// pixel clusters in the accents, its arms turning one step per frame around its core.
function space() {
  let cols = 0;
  let rows = 0;
  let stars = [];
  let turn = 0;
  const arms = ["motif-1", "motif-2", "motif-3"];

  return {
    colours: ["motif-dim", "motif-bright", "motif-1", "motif-2", "motif-3", "motif-4"],
    resize(nextCols, nextRows) {
      cols = nextCols;
      rows = nextRows;
      stars = Array.from({ length: Math.round((cols * rows) / 40) }, () => {
        const [x, y] = randomCell(cols, rows);
        return { x, y, bright: Math.random() < 0.2, lit: Math.random() < 0.8 };
      });
    },
    step() {
      for (const star of stars) {
        if (Math.random() < 0.06) {
          star.lit = !star.lit;
        }
      }
      turn += 0.06;
    },
    draw(context, colours, size) {
      const half = size / 2;
      for (const star of stars) {
        if (star.lit) {
          context.fillStyle = star.bright ? colours["motif-bright"] : colours["motif-dim"];
          context.fillRect(star.x * size, star.y * size, half, half);
        }
      }
      const cx = Math.round(cols * 0.68);
      const cy = Math.round(rows * 0.5);
      const reach = Math.min(cols, rows) * 0.42;
      arms.forEach((arm, armIndex) => {
        context.fillStyle = colours[arm];
        for (let step = 3; step < reach; step += 0.7) {
          const angle = turn + (armIndex * 2 * Math.PI) / arms.length + step * 0.32;
          const x = Math.round(cx + Math.cos(angle) * step);
          const y = Math.round(cy + Math.sin(angle) * step * 0.55);
          context.fillRect(x * size, y * size, size, size);
        }
      });
      context.fillStyle = colours["motif-4"];
      context.fillRect((cx - 1) * size, cy * size, 3 * size, size);
      context.fillRect(cx * size, (cy - 1) * size, size, 3 * size);
    },
  };
}

const RENDERERS = { life, space };

function setUp(element) {
  const canvas = element.querySelector(".backdrop__canvas");
  const control = element.querySelector(".backdrop__control");
  const label = control?.querySelector(".backdrop__label");
  const make = RENDERERS[element.dataset.backdrop];
  if (!canvas || !make) {
    return null;
  }
  const context = canvas.getContext("2d");
  const renderer = make();
  const probe = document.createElement("span");
  probe.hidden = true;
  element.append(probe);
  const state = { element, playing: false, visible: true, timer: 0 };
  let size = 8;
  let grid = "";
  let settle = 0;

  const draw = () => {
    context.clearRect(0, 0, canvas.width, canvas.height);
    renderer.draw(context, resolveColours(probe, renderer.colours), size);
  };

  const resize = () => {
    const ratio = window.devicePixelRatio || 1;
    const cell = Number.parseFloat(getComputedStyle(element).getPropertyValue("--cell")) || 8;
    size = Math.max(1, Math.round(cell * ratio));
    canvas.width = Math.round(element.clientWidth * ratio);
    canvas.height = Math.round(element.clientHeight * ratio);
    const cols = Math.ceil(canvas.width / size);
    const rows = Math.ceil(canvas.height / size);
    if (`${cols}x${rows}` !== grid) {
      grid = `${cols}x${rows}`;
      renderer.resize(cols, rows);
    }
    draw();
  };

  const schedule = () => {
    window.clearInterval(state.timer);
    state.timer = 0;
    if (state.playing && state.visible && !document.hidden) {
      state.timer = window.setInterval(() => {
        renderer.step();
        draw();
      }, tickOf(element));
    }
  };

  state.setPlaying = (playing) => {
    state.playing = playing;
    if (control) {
      control.toggleAttribute("data-playing", playing);
      if (label) {
        label.textContent = playing ? label.dataset.pause : label.dataset.play;
      }
    }
    schedule();
  };
  state.schedule = schedule;
  state.redraw = draw;

  // The first size draws at once; later ones wait a tick of calm, so a window drag or a font swap
  // doesn't recompute the colony on every frame.
  new ResizeObserver(() => {
    window.clearTimeout(settle);
    if (grid) {
      settle = window.setTimeout(resize, tickOf(element));
    } else {
      resize();
    }
  }).observe(element);
  new IntersectionObserver(([entry]) => {
    state.visible = entry.isIntersecting;
    schedule();
  }).observe(element);

  control?.addEventListener("click", () => {
    const playing = !state.playing;
    storeChoice(playing ? "playing" : "paused");
    if (playing) {
      for (const other of backdrops) {
        if (other !== state && other.playing) {
          other.setPlaying(false);
        }
      }
    }
    state.setPlaying(playing);
  });
  if (control) {
    control.hidden = false;
  }
  return state;
}

for (const element of document.querySelectorAll(".backdrop")) {
  const state = setUp(element);
  if (state) {
    backdrops.push(state);
  }
}

let playingOne = false;
for (const state of backdrops) {
  const playing = !playingOne && startsPlaying(state.element);
  playingOne ||= playing;
  state.setPlaying(playing);
}

document.addEventListener("visibilitychange", () => {
  for (const state of backdrops) {
    state.schedule();
  }
});

// A switch to reduced motion pauses what plays, without storing a choice.
reducedMotion.addEventListener("change", () => {
  if (!reducedMotion.matches) {
    return;
  }
  for (const state of backdrops) {
    if (state.playing) {
      state.setPlaying(false);
    }
  }
});

// A theme switch changes the colours: redraw the still frames.
new MutationObserver(() => {
  for (const state of backdrops) {
    state.redraw();
  }
}).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
  for (const state of backdrops) {
    state.redraw();
  }
});
