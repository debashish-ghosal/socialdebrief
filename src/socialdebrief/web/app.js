"use strict";
// Everything is built with text nodes, so a post can never run as code.

// Tabs run from broad to specific. Inside each one, the headline comes first and the detail last.
const VIEWS = { overview: "Overview", trends: "Trends", patterns: "Patterns", advice: "Advice check", posts: "Posts", playbook: "Playbook" };
const [, platform, account] = location.pathname.split("/");
const base = `/${platform}/${account}`;
const PAGE = 50;
const NONE = "not available";
let data;

// Display choices. They stay in this browser, in a cookie, because each visit uses a new port and
// other browser storage is kept apart by port. The cookie never holds anything about posts.
const SWITCHES = ["large", "contrast", "still"];
const asks = { dark: matchMedia("(prefers-color-scheme: dark)"), contrast: matchMedia("(prefers-contrast: more)"), still: matchMedia("(prefers-reduced-motion: reduce)") };
const ownChoice = () => ["system", ...SWITCHES.filter((s) => asks[s] && asks[s].matches)]; // what the computer asks for
let display = ownChoice();

function readDisplay() {
  const saved = document.cookie.split("; ").find((c) => c.startsWith("socialdebrief_display="));
  if (!saved) return;
  const parts = saved.split("=")[1].split(".");
  if (["system", "light", "dark"].includes(parts[0])) display = [parts[0], ...SWITCHES.filter((s) => parts.includes(s))];
}

function applyDisplay() {
  const root = document.documentElement;
  root.dataset.theme = display[0] === "system" ? (asks.dark.matches ? "dark" : "light") : display[0];
  for (const s of SWITCHES) root.toggleAttribute(`data-${s}`, display.includes(s));
}

function displayPanel() {
  const panel = document.getElementById("display"), form = panel.querySelector("form"), theme = document.getElementById("theme");
  const show = () => {
    theme.value = display[0];
    for (const s of SWITCHES) document.getElementById(s).checked = display.includes(s);
  };
  const save = (age) => { document.cookie = `socialdebrief_display=${display.join(".")}; Path=/; Max-Age=${age}; SameSite=Strict`; };
  form.addEventListener("change", () => {
    display = [theme.value, ...SWITCHES.filter((s) => document.getElementById(s).checked)];
    save(31536000);
    applyDisplay();
  });
  form.addEventListener("reset", (event) => {
    event.preventDefault();
    display = ownChoice();
    save(0);
    applyDisplay();
    show();
  });
  form.addEventListener("submit", (event) => event.preventDefault());
  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && panel.open) { panel.open = false; panel.querySelector("summary").focus(); }
  });
  document.addEventListener("click", (event) => { if (!panel.contains(event.target)) panel.open = false; });
  asks.dark.addEventListener("change", applyDisplay);
  show();
}

readDisplay();
applyDisplay();
displayPanel();

function el(name, props = {}, ...children) {
  const node = document.createElement(name);
  for (const [key, value] of Object.entries(props)) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

function svg(name, props = {}, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(props)) node.setAttribute(key, value);
  node.append(...children.filter(Boolean));
  return node;
}

// Halves round to the even number, as they do in the program, so both always show the same figure.
const even = (n) => (n % 1 === 0.5 ? 2 * Math.round(n / 2) : Math.round(n));
const whole = (n) => (n === null || n === undefined ? NONE : even(n).toLocaleString("en"));
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
const formatName = (f) => (f ? data.formats[f] || f : NONE);
const capital = (s) => s[0].toUpperCase() + s.slice(1);

function opening(post) {
  if (post.opening) return post.opening;
  return post.text === "" ? "Post without words" : "Text isn't loaded";
}

function outside(post) {
  if (!post.link || !post.link.startsWith("https://")) return null;
  return el("a", { href: post.link, target: "_blank", rel: "noopener noreferrer" },
    `Open on ${data.platform_name}`, el("span", { class: "soft" }, " (new tab)"));
}

function go(view, query = {}) {
  const text = new URLSearchParams(query).toString();
  history.pushState(null, "", `${base}/${view}${text ? `?${text}` : ""}`);
  render(true);
}

function link(text, view, query) {
  const search = new URLSearchParams(query || {}).toString();
  return el("a", {
    href: `${base}/${view}${search ? `?${search}` : ""}`,
    onclick: (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey) return;
      event.preventDefault();
      go(view, query);
    },
  }, text);
}

const numbers = (ids) => ids.map((id) => Number(id.split(":")[2])).join(",");
const seePosts = (ids, text) => (ids.length ? link(text || `See ${plural(ids.length, "post")}`, "posts", { posts: numbers(ids) }) : null);

// Shared pieces

function lead(title, text) {
  return [el("h1", {}, title), el("p", { class: "lead" }, text)];
}

function tally(items) {
  return el("dl", { class: "tally" }, items.filter(Boolean).map(([name, main, tone]) =>
    el("div", { class: tone || null }, el("dt", {}, name), el("dd", {}, String(main)))));
}

function method(...children) {
  return el("details", { class: "method" }, el("summary", {}, "How these numbers are worked out"), children.map((c) => c && el("p", {}, c)));
}

function columns(values, labels) {
  const most = Math.max(...values, 1);
  return el("div", { class: labels ? "columns-chart" : "mini", "aria-hidden": "true" }, values.map((v, i) => {
    const bar = el("i", { class: v ? null : "none", title: labels ? labels[i] : null });
    bar.style.height = `${v ? Math.max(4, 100 * v / most) : 2}%`;
    bar.style.animationDelay = `${Math.min(i * 30, 600)}ms`;
    return bar;
  }));
}

function mixBar(parts, legend) {
  const main = parts.length > 4 ? [...parts.slice(0, 3), { name: "other formats", posts: parts.slice(3).reduce((a, m) => a + m.posts, 0), other: true }] : parts;
  const tone = (m, i) => `part ${m.other ? "other" : `p${i + 1}`}`;
  return [el("div", { class: "mix", "aria-hidden": "true" }, main.map((m, i) => {
    const part = el("i", { class: tone(m, i), title: `${m.name}: ${plural(m.posts, "post")}` });
    part.style.flexGrow = m.posts;
    return part;
  })), legend && el("ul", { class: "mix-key" }, main.map((m, i) => el("li", { class: tone(m, i) }, `${capital(m.name)}: ${m.posts}`)))];
}

// Overview

function overview() {
  const { changes, summary, report, match } = data;
  if (!match.posts_with_metrics) {
    return [...lead("Overview", "There are no metrics yet. Load your metrics file to see results.")];
  }
  const [first, ...rest] = data.stories;
  return [
    first ? hero(first) : el("h1", {}, "Your posts at a glance"),
    el("dl", { class: "strip" }, [["Typical post", whole(summary.typical_impressions), "impressions", "trends"],
      report.goal !== "reach" && [`Typical ${report.measure}`, report.typical_value_text, `from ${plural(report.posts_compared, "post")}`, "patterns"],
      ...data.tiles.filter((t) => ["impressions", "followers", "best"].includes(t.key)).map((t) => [t.title, t.value, t.key === "best" ? "your typical post" : t.note.split(".")[0], t.view, t.query])]
      .filter(Boolean).map(([name, main, note, view, query]) => el("div", {}, el("dt", {}, link(name, view, query)), el("dd", {}, main, el("span", {}, note))))),
    rest.length > 0 && [el("h2", {}, "What your posts say about you"), el("div", { class: "stories" }, rest.map(story))],
    postMap(),
    el("h2", {}, changes.since ? `What changed since ${changes.since}` : "What to know first"),
    el("div", { class: "panel" }, el("ul", { class: "changes" }, changes.lines.map((line) =>
      el("li", {}, icon(line.kind), el("span", {}, line.text, " ", seePosts(line.posts)))))),
    el("h2", {}, "What's working"), ...findings(),
    method(`${formula()} Results are ${report.basis}.`,
      `${match.matched_to_text} of ${plural(match.posts_with_metrics - match.without_words, "post")} with words are matched to their text.`, match.note,
      report.too_new.length ? `${plural(report.too_new.length, "post")} under 7 days old: shown, but not compared.` : null, uncaught())];
}

// Posts are compared at one age, so a post no export caught at that age is only shown.
function uncaught() {
  const n = data.report.not_compared.length;
  return n ? `${plural(n, "post")} had no result at that age. Shown with their newest totals, but not compared.` : "";
}

const ICONS = { first: ["★", "violet"], new: ["+", ""], surprise: ["!", "amber"], rise: ["↑", ""], guesses: ["✓", "violet"], playbook: ["★", "violet"], missing: ["?", "amber"] };
const icon = (kind) => el("span", { class: `icon ${ICONS[kind][1]}`, "aria-hidden": "true" }, ICONS[kind][0]);

function hero(s) {
  const bars = s.visual && s.visual.kind === "pair" ? s.visual.bars : null;
  const most = bars && Math.max(...bars.map((b) => b.value));
  return el("section", { class: "hero" }, el("div", {},
    el("p", { class: "kicker" }, "Your biggest insight"), el("h1", {}, s.headline),
    el("p", { class: "soft" }, s.detail), el("p", { class: "next" }, s.action),
    el("p", {}, link("See the evidence", s.view, s.query))),
  bars ? el("div", { class: "versus-hero" }, bars.map((b, i) => {
    const fill = el("i", { class: i ? null : "up" });
    fill.style.height = `${Math.max(3, 100 * b.value / most)}%`;
    return el("div", {}, el("strong", {}, b.text), el("span", { class: "column", "aria-hidden": "true" }, fill), el("span", {}, `${plural(b.posts, "post")} ${b.name}`));
  })) : el("p", { class: "headline" }, s.big));
}

function story(s) {
  const node = link("", s.view, s.query);
  node.className = `story ${s.key}`;
  const share = s.visual && s.visual.kind === "share" && s.visual.whole <= 200
    ? el("span", { class: "dots", "aria-hidden": "true" }, Array.from({ length: s.visual.whole }, (_, i) => el("i", { class: i < s.visual.part ? "on" : null }))) : null;
  node.append(el("span", { class: "story-big" }, s.big), el("strong", {}, s.headline), share || "", el("span", { class: "tile-note" }, s.detail), el("span", { class: "story-go" }, `${s.action} →`));
  return node;
}

// Every post by how far it went and how well it landed.
const CORNERS = [["hit", "Hits", "seen a lot, landed well"], ["gem", "Hidden gems", "few saw them, landed well"], ["loud", "Seen, not felt", "seen a lot, landed weakly"], ["calm", "Quiet posts", "few saw them, landed weakly"]];

function postMap() {
  const { report, summary } = data;
  const rows = data.posts.filter((p) => p.times_typical !== null && p.impressions > 0);
  const typical = report.typical_impressions;
  if (report.goal === "reach" || summary.top_only || rows.length < 8) return null;
  const corner = (p) => (p.value >= report.typical_value ? (p.impressions >= typical ? "hit" : "gem") : p.impressions >= typical ? "loud" : "calm");
  const wide = 1040, high = 460, edge = 26;
  const scale = (values, size, flip) => {
    const logs = values.map(Math.log), low = Math.min(...logs), top = Math.max(...logs, low + 0.1);
    return (v) => { const part = (Math.log(v) - low) / (top - low); return edge + (flip ? 1 - part : part) * (size - 2 * edge); };
  };
  const lowest = Math.min(...rows.map((p) => p.value).filter((v) => v > 0)) / 2; // posts with no response sit at the bottom
  const level = (p) => Math.max(p.value, lowest);
  const x = scale(rows.map((p) => p.impressions), wide), y = scale(rows.map(level), high, true);
  const midX = x(typical), midY = y(report.typical_value);
  const chart = svg("svg", { viewBox: `0 0 ${wide} ${high}`, "aria-hidden": "true" });
  for (const [key, , , at] of CORNERS.map((c, i) => [...c, [[midX, 0, wide - midX, midY], [0, 0, midX, midY], [midX, midY, wide - midX, high - midY], [0, midY, midX, high - midY]][i]])) {
    chart.append(svg("rect", { class: `corner ${key}`, x: at[0], y: at[1], width: at[2], height: at[3] }));
  }
  chart.append(svg("line", { class: "usual", x1: midX, x2: midX, y1: 0, y2: high }), svg("line", { class: "usual", x1: 0, x2: wide, y1: midY, y2: midY }));
  const tip = el("div", { class: "tip", hidden: true });
  for (const p of rows) {
    const dot = svg("circle", { class: `post-dot ${corner(p)}`, cx: x(p.impressions), cy: y(level(p)), r: 8 });
    dot.addEventListener("pointerenter", () => {
      tip.textContent = `${opening(p)} ${whole(p.impressions)} impressions, ${p.value_text} ${report.measure}.`;
      const size = chart.clientWidth / wide;
      tip.style.left = `${Math.min(x(p.impressions) * size + 12, Math.max(0, chart.clientWidth - 262))}px`;
      tip.style.top = `${y(level(p)) * size + 12}px`;
      tip.hidden = false;
    });
    dot.addEventListener("pointerleave", () => { tip.hidden = true; });
    dot.addEventListener("click", () => go("posts", { posts: numbers([p.id]) }));
    chart.append(dot);
  }
  const counts = CORNERS.map(([key, name, note]) => [key, name, note, rows.filter((p) => corner(p) === key)]);
  return [el("h2", {}, "Where every post landed"),
    el("p", { class: "lead" }, `Further right means more impressions. Higher means a better ${report.measure}. The dashed lines are your typical post.`),
    el("div", { class: "corners" }, counts.map(([key, name, note, group]) => {
      const node = group.length ? link("", "posts", { posts: numbers(group.map((p) => p.id)) }) : el("div");
      node.className = `corner-key ${key}`;
      node.append(el("strong", {}, `${group.length} ${name}`), el("span", {}, note));
      return node;
    })), el("div", { class: "panel chart map" }, chart, tip)];
}

function formula() {
  const { report } = data;
  return report.formula && report.goal !== "reach" ? `${capital(report.measure)} = ${report.formula}.` : "";
}

function findings() {
  const { report } = data;
  if (report.patterns_off) return [el("p", {}, report.patterns_off)];
  if (!report.findings.length) {
    return [el("p", {}, "Nothing clear yet. None of the patterns tested is strong enough to report. ",
      report.next_step && `${report.next_step} `, link("See what was tested", "patterns"))];
  }
  return report.findings.map((key) => pattern(report.patterns.find((p) => p.key === key), "h3"));
}

// Trends

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const monthName = (m) => `${MONTHS[Number(m.slice(5)) - 1]} ${m.slice(0, 4)}`;

function trends() {
  const { months, format_mix: mix, typical_metrics: usual, report } = data;
  const page = [...lead("Trends", "How often you post, how far it travels and what you post. These describe what happened. Patterns has the tests.")];
  if (!months.length) return [...page, el("p", {}, "There are no dated results yet.")];
  const chart = (title, note, field, text) => {
    const peak = months.reduce((a, m) => ((m[field] || 0) > (a[field] || 0) ? m : a));
    return el("section", { class: "panel" }, el("h2", {}, title), el("p", { class: "soft" }, `${note}. Highest: ${whole(peak[field])} in ${monthName(peak.month)}.`),
    columns(months.map((m) => m[field] || 0), months.map((m) => `${monthName(m.month)}: ${text(m)}`)),
    el("p", { class: "ends", "aria-hidden": "true" }, el("span", {}, monthName(months[0].month)), el("span", {}, monthName(months[months.length - 1].month))));
  };
  page.push(el("div", { class: "pair" },
    chart("Typical impressions", "Median post in each month", "typical_impressions", (m) => (m.posts ? `${whole(m.typical_impressions)}, from ${plural(m.posts, "post")}` : "no posts")),
    chart("Posts published", "Posts in your files, by month", "posts", (m) => plural(m.posts, "post"))));
  const shown = data.posts.filter((p) => p.times_typical !== null);
  if (shown.length) page.push(el("h2", {}, `Each post's ${report.measure}, against your typical post`), timeline(shown));
  if (mix.length > 1) {
    page.push(el("h2", {}, "Your mix of formats"), el("div", { class: "panel" }, mixBar(mix, true)),
      table("Formats", ["Format", "Posts", `Typical ${report.measure}`], mix.map((m) => [capital(m.name), m.posts, m.value_text])),
      el("p", {}, link("See whether the difference between formats is real", "patterns", { pattern: "format" })));
  }
  page.push(el("h2", {}, "Every metric, on a typical post"),
    table("Metrics", ["Metric", "Typical post", "Posts with this number"], Object.entries(usual).map(([m, u]) => [capital(metricName(m)), whole(u.typical), u.posts])),
    el("h2", {}, "Month by month"),
    table("Months", ["Month", "Posts", "Typical impressions", "Total impressions"], [...months].reverse().map((m) =>
      [monthName(m.month), m.posts, m.posts ? whole(m.typical_impressions) : NONE, whole(m.impressions)])),
    method(`Typical means the median. Results are ${report.basis}. A month with few posts can swing a lot by chance.`));
  return page;
}

const metricName = (m) => data.metric_labels[m] || m.replaceAll("_", " ");

function table(name, heads, rows) {
  return el("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": name }, el("table", {},
    el("thead", {}, el("tr", {}, heads.map((h, i) => el("th", { scope: "col", class: i ? "number" : null }, h)))),
    el("tbody", {}, rows.map((cells) => el("tr", {}, cells.map((c, i) => (i ? el("td", { class: "number" }, String(c)) : el("th", { scope: "row" }, c))))))));
}

// Charts

function timeline(posts) {
  const wide = 1040, high = 260, left = 48, right = 110, top = 12, bottom = 28;
  const day = (p) => Date.parse(p.day);
  const rows = posts.filter((p) => p.day).sort((a, b) => day(a) - day(b));
  const logs = rows.map((p) => p.times_typical).filter((t) => t > 0).map(Math.log2);
  const most = Math.min(6, Math.max(1, Math.ceil(Math.max(...logs))));
  const least = Math.max(-6, Math.min(-1, Math.floor(Math.min(...logs))));
  const first = day(rows[0]), last = Math.max(day(rows[rows.length - 1]), first + 1);
  const x = (p) => left + (day(p) - first) / (last - first) * (wide - left - right);
  const y = (t) => top + (most - Math.max(least, Math.min(most, Math.log2(t || 1e-9)))) / (most - least) * (high - top - bottom);
  const chart = svg("svg", { viewBox: `0 0 ${wide} ${high}`, role: "img", tabindex: "0",
    "aria-label": `${plural(rows.length, "post")} from ${rows[0].day} to ${rows[rows.length - 1].day}. Use the left and right arrow keys to read each one. The Posts view has the same numbers in a table.` });
  for (let step = least; step <= most; step += 1) {
    if (step !== 0) chart.append(svg("line", { class: "grid", x1: left, x2: wide - right, y1: y(2 ** step), y2: y(2 ** step) }));
    const label = svg("text", { x: left - 8, y: y(2 ** step) + 4, "text-anchor": "end" });
    label.textContent = `${2 ** step}x`;
    chart.append(label);
  }
  chart.append(svg("line", { class: "usual", x1: left, x2: wide - right, y1: y(1), y2: y(1) }));
  const usual = svg("text", { x: wide - right + 8, y: y(1) + 4 });
  usual.textContent = "Typical post, 1x";
  chart.append(usual);
  for (const [post, anchor] of [[rows[0], "start"], [rows[rows.length - 1], "end"]]) {
    const label = svg("text", { x: x(post), y: high - 6, "text-anchor": anchor });
    label.textContent = post.day;
    chart.append(label);
  }
  const side = (p, name) => (p.times_typical < 1 ? `${name} down` : name);
  chart.append(...rows.map((p) => svg("line", { class: side(p, "stem"), x1: x(p), x2: x(p), y1: y(1), y2: y(p.times_typical) })));
  const dots = rows.map((p) => svg("circle", { class: side(p, "dot"), cx: x(p), cy: y(p.times_typical), r: 5 }));
  chart.append(...dots);
  const tip = el("div", { class: "tip", hidden: true });
  const live = el("p", { class: "skip", "aria-live": "polite" });
  const box = el("div", { class: "chart" }, chart, tip, live);
  const legend = el("p", { class: "legend" }, el("span", {}, "Above your typical post"), el("span", {}, "Below it"));
  let at = -1;
  const show = (i, speak) => {
    if (at >= 0) dots[at].classList.remove("on");
    at = i;
    tip.hidden = i < 0;
    if (i < 0) return;
    dots[i].classList.add("on");
    const p = rows[i];
    tip.textContent = `${p.day}: ${p.times_text} typical. ${whole(p.impressions)} impressions. ${opening(p)}`;
    if (speak) live.textContent = tip.textContent;
    const scale = chart.clientWidth / wide;
    const spot = x(p) * scale;
    tip.style.left = `${Math.min(spot + 10, chart.clientWidth - 262 > 0 ? chart.clientWidth - 262 : 0)}px`;
    tip.style.top = `${y(p.times_typical) * scale + 12}px`;
  };
  chart.addEventListener("pointermove", (event) => {
    const area = chart.getBoundingClientRect(), scale = area.width / wide;
    const px = (event.clientX - area.left) / scale, py = (event.clientY - area.top) / scale;
    let best = -1, near = 28 ** 2;
    rows.forEach((p, i) => {
      const gap = (x(p) - px) ** 2 + (y(p.times_typical) - py) ** 2;
      if (gap < near) { near = gap; best = i; }
    });
    if (best !== at) show(best);
  });
  chart.addEventListener("pointerleave", () => show(-1));
  chart.addEventListener("blur", () => show(-1));
  chart.addEventListener("click", () => at >= 0 && go("posts", { posts: numbers([rows[at].id]) }));
  chart.addEventListener("keydown", (event) => {
    if (event.key === "ArrowRight") show(Math.min(rows.length - 1, at + 1), true);
    else if (event.key === "ArrowLeft") show(Math.max(0, at < 0 ? rows.length - 1 : at - 1), true);
    else if (event.key === "Enter" && at >= 0) go("posts", { posts: numbers([rows[at].id]) });
    else if (event.key === "Escape") show(-1);
    else return;
    event.preventDefault();
  });
  return el("div", { class: "panel" }, legend, box);
}

function rangeChart(entry, small) {
  const wide = 400, high = small ? 30 : 62, left = 12, right = 12, middle = small ? 15 : 20, edge = 3;
  const clamp = (t) => Math.max(-edge, Math.min(edge, Math.log2(t || 1e-9)));
  const x = (t) => left + (clamp(t) + edge) / (2 * edge) * (wide - left - right);
  const top = entry.high === null ? 2 ** edge : entry.high;
  const chart = svg("svg", small ? { viewBox: `0 0 ${wide} ${high}` }
    : { viewBox: `0 0 ${wide} ${high}`, role: "img", "aria-label": `About ${entry.effect_text}. Plausibly ${entry.range_text}.` });
  for (const step of small ? [0] : [-3, -2, -1, 0, 1, 2, 3]) {
    const at = x(2 ** step);
    chart.append(svg("line", { class: step === 0 ? "usual" : "grid", x1: at, x2: at, y1: 2, y2: small ? 28 : 38 }));
    if (small) continue;
    const label = svg("text", { x: at, y: 54, "text-anchor": step === -3 ? "start" : step === 3 ? "end" : "middle" });
    label.textContent = step === 0 ? "same" : step < 0 ? `1/${2 ** -step}x` : `${2 ** step}x`;
    chart.append(label);
  }
  chart.append(svg("line", { class: "span", x1: x(entry.low), x2: x(top), y1: middle, y2: middle }),
    svg("circle", { class: "dot", cx: x(entry.effect), cy: middle, r: 8 }));
  return el("div", { class: `chart${entry.effect < 1 ? " lower" : ""}` }, chart);
}

// Patterns

const MARKS = { Likely: "mark strong", Weak: "mark some" };

function pattern(entry, heading) {
  const strong = MARKS[entry.label];
  return el("article", { class: `pattern${strong ? "" : " quiet"}` },
    el("div", {},
      el(heading, {}, entry.name, el("span", { class: strong || "mark" }, entry.label)),
      el("p", {}, entry.sentence),
      el("p", { class: "soft" }, `Typical ${entry.measure}: ${entry.with.value_text} (${plural(entry.with.posts, "post")}) against ${entry.without.value_text} (${plural(entry.without.posts, "post")}). `, entry.reach_sentence),
      el("p", { class: "soft" }, entry.caution),
      el("p", {}, seePosts(entry.with.ids, `See the ${plural(entry.with.posts, "post")} ${entry.with.which}`))),
    entry.effect === null || entry.low === null ? el("div") : el("div", {},
      strong && el("p", { class: "effect" }, entry.effect_text, el("span", { class: "soft" }, ` plausibly ${entry.range_text}`)),
      rangeChart(entry)));
}

function patterns() {
  const { report } = data;
  const page = lead("Patterns", `Groups of your own posts, compared by ${report.measure}. ${report.comparison}`);
  if (report.patterns_off) return [...page, el("p", {}, report.patterns_off)];
  const wanted = new URLSearchParams(location.search).get("pattern");
  const chosen = report.patterns.filter((p) => !wanted || p.key === wanted || p.key.startsWith(`${wanted}:`));
  const order = ["Likely", "Weak", "Nothing clear"];
  const tested = chosen.filter((p) => p.label !== "Not enough posts").sort((a, b) => order.indexOf(a.label) - order.indexOf(b.label));
  const thin = chosen.filter((p) => p.label === "Not enough posts");
  if (wanted) page.push(el("p", {}, link("Show every pattern", "patterns")));
  else {
    const count = (label) => report.patterns.filter((p) => p.label === label).length;
    page.push(tally([["Likely", count("Likely"), "teal"], ["Weak", count("Weak"), "violet"], ["Nothing clear", count("Nothing clear")], ["Not enough posts", count("Not enough posts")]]));
  }
  page.push(...tested.map((p) => pattern(p, "h2")));
  if (thin.length) {
    page.push(el("h2", {}, "Not enough posts to tell"),
      el("ul", { class: "thin" }, thin.map((p) => el("li", {}, `${p.name}. ${p.sentence} `, seePosts(p.with.ids)))));
  }
  page.push(method(formula(), report.allowance, `Results are ${report.basis}.`, "The dot is the size of the difference. The bar is the range it plausibly falls in. If the bar crosses the dashed line, there may be no difference at all."));
  return page;
}

// Advice check

function advice() {
  const { myths, report } = data;
  const can = myths.filter((m) => m.testable), cannot = myths.filter((m) => !m.testable);
  const clear = can.filter((m) => MARKS[m.label]);
  return [...lead("Advice check", `Popular advice, tested on your own posts by ${report.measure}, with reach beside it.`),
    tally([["Tested on your posts", can.filter((m) => m.label && m.label !== "Not enough posts").length, "teal"], ["With a clear answer", clear.length, "violet"], ["Can't be tested", cannot.length]]),
    el("div", { class: "cards" }, can.map((m) => el("section", { class: "card" },
      el("h2", {}, m.claim), m.label && el("p", {}, el("span", { class: MARKS[m.label] || "mark" }, m.label)), el("p", {}, m.answer),
      m.label && el("p", {}, link("See the evidence", "patterns", { pattern: m.pattern }))))),
    el("h2", {}, "Advice your exports can't test"),
    el("ul", { class: "thin" }, cannot.map((m) => el("li", {}, el("strong", {}, `${m.claim}. `), m.answer))),
    el("p", { class: "soft" }, report.caution)];
}

// Posts

const COLUMNS = [
  ["day", "Date", (p) => p.day], ["post", "Post", (p) => opening(p).toLowerCase()],
  ["format", "Format", (p) => p.format && formatName(p.format)],
  ["impressions", "Impressions", (p) => p.impressions], ["value", null, (p) => p.value],
  ["times", "Against typical", (p) => p.times_typical],
];

function posts() {
  const query = new URLSearchParams(location.search);
  const only = new Set((query.get("posts") || "").split(",").filter(Boolean));
  const extra = query.get("sort"); // a metric without its own column, such as followers gained
  const columns_ = extra && extra in data.typical_metrics && extra !== "impressions"
    ? [...COLUMNS, [extra, capital(metricName(extra)), (p) => p.metrics[extra]]] : COLUMNS;
  const all = data.posts.filter((p) => (only.size ? only.has(numbers([p.id])) : p.measured));
  const state = { text: "", format: "", tag: "", sort: columns_.length > COLUMNS.length ? extra : "day", up: false, show: PAGE };
  const body = el("tbody"), head = el("tr"), count = el("p", { class: "soft", role: "status" });
  const more = el("button", { type: "button", onclick: () => { state.show += PAGE * 4; draw(); } }, "Show more posts");

  function draw() {
    const key = columns_.find((c) => c[0] === state.sort)[2];
    const words = state.text.toLowerCase();
    const rows = all.filter((p) => (!words || (p.text || "").toLowerCase().includes(words))
      && (!state.format || p.format === state.format) && (!state.tag || p.tags.includes(state.tag)));
    rows.sort((a, b) => {
      const [m, n] = [key(a), key(b)];
      if (m === n) return a.id < b.id ? -1 : 1;
      if (m === null || m === undefined) return 1; // missing values always come last
      if (n === null || n === undefined) return -1;
      return (m < n ? -1 : 1) * (state.up ? 1 : -1);
    });
    body.replaceChildren(...rows.slice(0, state.show).map((p) => row(p, columns_.length > COLUMNS.length ? extra : null)));
    count.textContent = `${plural(rows.length, "post")}${rows.length > state.show ? `, showing the first ${state.show}` : ""}`;
    more.hidden = rows.length <= state.show;
    head.replaceChildren(...columns_.map(([id, name]) => el("th", {
      scope: "col", class: ["day", "post", "format"].includes(id) ? null : "number",
      "aria-sort": state.sort === id ? (state.up ? "ascending" : "descending") : null,
    }, el("button", { type: "button", "data-sort": id, onclick: () => {
      state.up = state.sort === id ? !state.up : id === "post" || id === "format";
      state.sort = id;
      draw();
      head.querySelector(`[data-sort="${id}"]`).focus();
    } }, name || capital(data.report.measure), state.sort === id ? (state.up ? " ↑" : " ↓") : ""))));
  }

  const pick = (name, field, options, label) => options.length > 1 && el("label", {}, name,
    el("select", { onchange: (e) => { state[field] = e.target.value; state.show = PAGE; draw(); } },
      el("option", { value: "" }, "All"), options.map((o) => el("option", { value: o }, label(o)))));
  const unique = (list) => [...new Set(list.filter(Boolean))].sort();
  draw();
  if (only.size === 1 && all.length === 1) return single(all[0]);
  return [el("h1", {}, only.size ? `Chosen posts (${all.length})` : "Posts"),
    el("p", { class: "lead" }, `${formula()} "Against typical" compares each post with your posts from around the same time. Results are ${data.report.basis}. ${uncaught()}`),
    only.size ? el("p", {}, link("Show all posts", "posts")) : extra ? null : ranked(),
    only.size ? null : el("h2", {}, "Every post"),
    el("div", { class: "filters" },
      el("label", {}, "Search the text", el("input", { type: "search", oninput: (e) => { state.text = e.target.value; state.show = PAGE; draw(); } })),
      pick("Format", "format", unique(all.map((p) => p.format)), formatName),
      pick("Tag", "tag", unique(all.flatMap((p) => p.tags)), (t) => t)),
    count,
    el("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": "Posts" }, el("table", { class: "posts" }, el("thead", {}, head), body)),
    el("p", {}, more)];
}

function ranked() {
  const { report, rankings, summary } = data;
  const list = (title, rows, asRate) => rows && rows.length > 0 && el("section", {}, el("h2", {}, title),
    el("ol", { class: "ranked" }, rows.map((r) => {
      const post = data.posts.find((p) => p.id === r.id);
      return el("li", {}, el("span", { class: !asRate && post.times_typical < 1 ? "score down" : "score" }, asRate ? r.engagement_rate_text : post.times_text || ""),
        el("span", {}, link(opening(post), "posts", { posts: numbers([r.id]) }),
          el("span", { class: "soft" }, `${r.day}. ${whole(post.impressions)} impressions${report.goal === "reach" ? "" : `, ${post.value_text} ${report.measure}`}`)));
    })));
  return [el("div", { class: "columns" }, list(`Best by ${report.measure}`, rankings.best),
    list(`Weakest by ${report.measure}`, rankings.weakest), list("Quiet winners", summary.quiet_winners, true)),
  el("p", { class: "soft" }, summary.top_only ? "Your file lists only top posts, so there is no weakest list. " : "",
    `Scores compare a post's ${report.measure} with your typical post. Quiet winners had low reach and a strong response, and show their engagement rate. These are rankings, not reasons.`)];
}

function single(post) {
  const known = Object.entries(post.metrics);
  const bars = known.filter(([m]) => m in data.typical_metrics).map(([m, n]) => {
    const usual = data.typical_metrics[m].typical, most = Math.max(n, usual, 1);
    const bar = (kind, v, name) => {
      const fill = el("i", { class: kind });
      fill.style.width = `${Math.max(v ? 1 : 0, 100 * v / most)}%`;
      return el("div", { class: "versus-bar" }, el("span", {}, name), el("span", { class: "track", "aria-hidden": "true" }, fill), el("span", { class: "number" }, whole(v)));
    };
    return el("div", { class: "versus" }, el("h3", {}, capital(metricName(m))), bar("this", n, "This post"), bar("usual", usual, "Typical"));
  });
  const results = Object.entries(post.results).map(([kind, n]) => plural(n, kind));
  const groups = data.report.patterns.filter((p) => p.with.ids.includes(post.id));
  return [el("p", { class: "back" }, link("← All posts", "posts")), el("h1", { class: "quote" }, opening(post)),
    el("p", { class: "lead" }, `${post.day || "No date"}, ${formatName(post.format)}`),
    tally([["Impressions", whole(post.impressions), "teal"], data.report.goal !== "reach" && [capital(data.report.measure), post.value_text, "violet"],
      ["Against typical", post.too_new ? "Too new" : post.times_text || NONE, "amber"]]),
    el("h2", {}, "This post beside your typical post"),
    bars.length ? el("div", { class: "panel versus-all" }, bars) : el("p", {}, "There are no metrics for this post."),
    groups.length ? [el("h2", {}, "Groups it belongs to"), el("ul", { class: "groups" }, groups.map((p) =>
      el("li", {}, link(p.name, "patterns", { pattern: p.key }), " ", el("span", { class: MARKS[p.label] || "mark" }, p.label))))] : null,
    results.length ? [el("h2", {}, "Results you logged"), el("p", {}, `${results.join(", ")}. ${data.results.about}`)] : null,
    el("h2", {}, "The post"), el("div", { class: "panel post" }, post.text ? el("pre", {}, post.text) : el("p", {}, opening(post)), outside(post)),
    el("p", { class: "soft" }, "One post never proves a lesson.")];
}

function row(post, extra) {
  const label = metricName;
  const known = Object.entries(post.metrics);
  const results = Object.entries(post.results).map(([kind, n]) => plural(n, kind));
  return el("tr", {},
    el("td", { class: "day" }, post.day || NONE),
    el("td", { class: "post" }, el("details", {}, el("summary", {}, opening(post)),
      el("p", {}, link("See this post in detail", "posts", { posts: numbers([post.id]) })),
      post.text ? el("pre", {}, post.text) : null,
      el("p", { class: "soft" }, known.length ? known.map(([m, n]) => `${label(m)}: ${whole(n)}`).join(", ") : "No metrics for this post"),
      outside(post)),
    post.tags.map((t) => el("span", { class: "mark" }, t)),
    results.length ? el("p", { class: "soft" }, `Results you logged: ${results.join(", ")}`) : null),
    el("td", {}, formatName(post.format)),
    el("td", { class: "number" }, whole(post.impressions)),
    el("td", { class: "number" }, post.value_text),
    el("td", { class: "number" }, post.too_new ? "too new" : post.times_text || NONE),
    extra && el("td", { class: "number" }, whole(post.metrics[extra])));
}

// Playbook

function playbook() {
  const count = (...s) => data.playbook.filter((e) => s.includes(e.status)).length;
  const page = [...lead("My playbook", "What you have learned so far. It shows your playbook.md file. To change it, edit the file or ask your AI tool. Nothing changes without your yes."),
    tally([["Supported", count("Supported"), "teal"], ["Leaning", count("Leaning"), "violet"], ["Untested", count("Untested")], ["Guesses right", `${data.guess_score.right} of ${data.guess_score.settled}`, "amber"]])];
  for (const entry of data.playbook) {
    const lines = Object.entries(entry.lines).filter(([name]) => !["Status", "See the posts"].includes(name));
    const mark = entry.status === "Supported" ? "mark strong" : entry.status === "Leaning" ? "mark some" : "mark";
    page.push(el("section", { class: mark.replace("mark", "entry") },
      el("h2", { class: "title" }, entry.title, " ", el("span", { class: mark }, entry.status)),
      el("dl", { class: "lines" }, lines.map(([name, text]) => [el("dt", {}, name), el("dd", {}, text)])),
      entry.notes ? el("pre", {}, entry.notes) : null,
      entry.edited_by_you ? el("p", { class: "soft" }, "You edited these lines yourself.") : null,
      entry.pattern ? el("p", {}, link("See the evidence", "patterns", { pattern: entry.pattern }), " ", seePosts(entry.posts)) : null));
  }
  page.push(el("h2", {}, "Call your shot"), el("p", {}, data.guess_score.verdict));
  if (data.guesses.length) {
    page.push(el("ul", { class: "thin" }, data.guesses.map((g) =>
      el("li", {}, `${g.day}. ${g.result} `, g.post ? seePosts([g.post], "See the post") : null))));
  }
  const totals = Object.entries(data.results.total);
  page.push(el("h2", {}, "Real results"), el("p", {}, totals.length
    ? `${totals.map(([kind, n]) => plural(n, kind)).join(", ")}. ${data.results.about}` : "You haven't logged any results yet."),
    seePosts(data.results.by_post.map((r) => r.post)));
  return page;
}

function render(move) {
  const views = { overview, trends, patterns, advice, posts, playbook };
  const name = location.pathname.split("/")[3];
  const view = name in views ? name : "overview";
  document.title = `${data.demo ? "Demo: " : ""}${VIEWS[view]} - SocialDebrief`;
  document.getElementById("nav").replaceChildren(...Object.entries(VIEWS).map(([key, text]) => {
    const node = link(text, key);
    if (key === view) node.setAttribute("aria-current", "page");
    return node;
  }));
  const main = document.getElementById("main");
  main.replaceChildren(...views[view]().flat(Infinity).filter(Boolean));
  if (move) { window.scrollTo(0, 0); main.focus({ preventScroll: true }); }
}

async function start() {
  const response = await fetch(`${base}/data.json`);
  data = await response.json();
  if (data.error) throw new Error(data.error);
  document.getElementById("demo").hidden = !data.demo;
  document.getElementById("account").textContent = `${data.platform_name}, ${data.account}`;
  window.addEventListener("popstate", () => render(true));
  render(false);
}

start().catch((error) => {
  document.getElementById("main").replaceChildren(el("h1", {}, "Your numbers couldn't be loaded"), el("p", {}, error.message));
});
