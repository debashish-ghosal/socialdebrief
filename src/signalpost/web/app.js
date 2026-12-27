"use strict";
// Everything is built with text nodes, so a post can never run as code.

// Tabs run from broad to specific. Inside each one, the headline comes first and the detail last.
const VIEWS = { overview: "Overview", trends: "Trends", patterns: "Patterns", advice: "Advice check", posts: "Posts", playbook: "Playbook" };
const [, platform, account] = location.pathname.split("/");
const base = `/${platform}/${account}`;
const PAGE = 50;
const NONE = "not available";
let data;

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
  const line = (post.text || "").split("\n").find((l) => l.trim());
  if (line) return line.length > 90 ? `${line.slice(0, 90)}...` : line;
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
  return [
    el("section", { class: "hero" },
      el("div", {}, el("h1", {}, "Your posts at a glance"),
        el("p", { class: "headline" }, whole(summary.typical_impressions)),
        el("p", { class: "soft" }, `impressions on your typical post. Median of ${plural(summary.posts_compared, "post")}.`),
        report.goal !== "reach" && el("p", { class: "second" }, el("strong", {}, report.typical_value_text),
          ` typical ${report.measure}. Median of ${plural(report.posts_compared, "post")}.`)),
      signal()),
    el("h2", { class: "skip" }, "Insights"),
    el("div", { class: "tiles" }, data.tiles.map(tile)),
    el("h2", {}, changes.since ? `What changed since ${changes.since}` : "What to know first"),
    el("div", { class: "panel" }, el("ul", { class: "changes" }, changes.lines.map((line) =>
      el("li", {}, icon(line.kind), el("span", {}, line.text, " ", seePosts(line.posts)))))),
    el("h2", {}, "What's working"), ...findings(),
    method(`${formula()} Results are ${report.basis}.`,
      `${match.matched_to_text} of ${plural(match.posts_with_metrics - match.without_words, "post")} with words are matched to their text.`,
      report.too_new.length ? `${plural(report.too_new.length, "post")} under 7 days old: shown, but not compared.` : null)];
}

const TILE_ICONS = { impressions: "◉", followers: "+", working: "↗", best: "★", quiet: "◆", discussed: "❝", formats: "▤", playbook: "✎", matches: "?" };

function tile(t) {
  let visual = null;
  if (t.visual && t.visual.kind === "columns" && t.visual.values.length > 1) visual = columns(t.visual.values);
  if (t.visual && t.visual.kind === "mix") [visual] = mixBar(t.visual.parts);
  if (t.visual && t.visual.kind === "range" && t.visual.low !== null) visual = rangeChart(t.visual, true);
  const node = link("", t.view, t.query);
  node.className = `tile ${t.key}`;
  node.append(el("span", { class: "tile-top" }, el("span", { class: "tile-icon", "aria-hidden": "true" }, TILE_ICONS[t.key]), t.title),
    el("span", { class: t.value.length > 11 ? "tile-value long" : "tile-value" }, t.value), el("span", { class: "tile-note" }, t.note),
    visual ? el("span", { class: "tile-visual", "aria-hidden": "true" }, visual) : el("span", { class: "tile-go", "aria-hidden": "true" }, "→"));
  return node;
}

const ICONS = { first: ["★", "violet"], new: ["+", ""], surprise: ["!", "amber"], rise: ["↑", ""], guesses: ["✓", "violet"], playbook: ["★", "violet"], missing: ["?", "amber"] };
const icon = (kind) => el("span", { class: `icon ${ICONS[kind][1]}`, "aria-hidden": "true" }, ICONS[kind][0]);

function signal() {
  // The logo's signal bars, drawn from the user's own latest posts.
  const last = data.posts.filter((p) => p.reach_times_typical !== null && p.day)
    .sort((a, b) => (a.day < b.day ? -1 : 1)).slice(-24);
  if (last.length < 8) return el("div");
  const most = Math.max(...last.map((p) => p.reach_times_typical));
  return el("div", {}, el("div", { class: "signal", "aria-hidden": "true" }, last.map((p, i) => {
    const bar = el("i", { class: p.reach_times_typical > 1 ? "up" : null, title: `${p.day}: ${whole(p.impressions)} impressions` });
    bar.style.height = `${Math.max(3, 100 * p.reach_times_typical / most)}%`;
    bar.style.animationDelay = `${i * 25}ms`;
    return bar;
  })), el("p", { class: "soft" }, `Reach of your last ${last.length} compared posts. Bright bars beat your typical post.`));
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
      link("See what was tested", "patterns"))];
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
    el("p", { class: "lead" }, `${formula()} "Against typical" compares each post with your posts from around the same time. Results are ${data.report.basis}.`),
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
  const list = (title, rows) => rows && rows.length > 0 && el("section", {}, el("h2", {}, title),
    el("ol", { class: "ranked" }, rows.map((r) => {
      const post = data.posts.find((p) => p.id === r.id);
      return el("li", {}, el("span", { class: post.times_typical < 1 ? "score down" : "score" }, post.times_text || ""),
        el("span", {}, link(opening(post), "posts", { posts: numbers([r.id]) }),
          el("span", { class: "soft" }, `${r.day}. ${whole(post.impressions)} impressions${report.goal === "reach" ? "" : `, ${post.value_text} ${report.measure}`}`)));
    })));
  return [el("div", { class: "columns" }, list(`Best by ${report.measure}`, rankings.best),
    list(`Weakest by ${report.measure}`, rankings.weakest), list("Quiet winners", summary.quiet_winners)),
  el("p", { class: "soft" }, summary.top_only ? "Your file lists only top posts, so there is no weakest list. " : "",
    `Scores compare a post's ${report.measure} with your typical post. Quiet winners had low reach and a strong response. These are rankings, not reasons.`)];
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
    page.push(el("ul", { class: "ranked" }, data.guesses.map((g) =>
      el("li", {}, `${g.made.slice(0, 10)}. ${g.result} `, g.post ? seePosts([g.post], "See the post") : null))));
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
  document.title = `${data.demo ? "Demo: " : ""}${VIEWS[view]} - SignalPost`;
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
