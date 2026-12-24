"use strict";
const $ = id => document.getElementById(id);
const SIDE = {ct: "CT", t: "T"};
const PREVIEW = 4; // players shown per position when a question matches several positions
const fold = text => (text || "").normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
let picker = null, chosenMap = null, asked = 0, scrolledTo = 0, region = "", country = "";

/** Build an element. Text always goes in as text, never as HTML. */
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.filter(c => c !== null && c !== undefined && c !== false));
  return node;
}
const link = (href, text, extra = {}) => el("a", {href, target: "_blank", rel: "noreferrer", ...extra}, text);
/** An image that is replaced by `instead` (or removed) when it cannot be loaded. */
const picture = (src, cls, alt = "", instead = null) => el("img", {src, class: cls, alt, loading: "lazy", referrerpolicy: "no-referrer",
  onerror: e => instead ? e.target.replaceWith(instead) : e.target.remove()});
const flag = code => code ? picture(`https://cdn.jsdelivr.net/npm/flag-icons@7.2.3/flags/4x3/${code}.svg`, "chip-flag") : null;
const day = iso => new Date(iso + "T12:00").toLocaleDateString(undefined, {day: "numeric", month: "short", year: "numeric"});

// --- cards ---

function nextMatch(p) {
  const m = p.match;
  if (!m) return picker.matches ? el("div", {class: "next small"}, "No match listed right now") : null;
  if (m.live) return el("div", {class: "next"}, el("span", {class: "live"}, "Live now "), link(m.url, `vs ${m.opponent}`));
  const when = m.starts_at ? new Date(m.starts_at * 1000).toLocaleString(undefined, {weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit"}) : "soon";
  return el("div", {class: "next"}, `Plays ${when} `, link(m.url, `vs ${m.opponent}`));
}

function front(p, group, first, flip, pick, picked) {
  const rating = p.ratings[group.side];
  const initial = el("span", {class: "initial", "aria-hidden": "true"}, p.name[0].toUpperCase());
  const mapName = group.map ? picker.maps.find(m => m.key === group.map)?.name || group.map : "";
  const pov = "https://www.youtube.com/results?search_query=" + encodeURIComponent(["CS2", p.name, "POV", mapName, SIDE[group.side], "side"].filter(Boolean).join(" "));
  // With several positions on screen the whole card picks the player's team, except its buttons and links.
  const choose = pick && (e => { if (!e.target.closest("a, button:not(.photo)")) pick(p); });
  return el("div", {class: "face front", onclick: choose},
    el(pick ? "button" : "div", {class: "photo", type: pick && "button", "aria-label": pick && (picked ? "Show all teams" : `Show ${p.name}'s team in every position`)},
      p.logo && picture(p.logo, "logo"),
      p.photo ? picture(p.photo, "person", p.name, initial) : initial,
      first && el("span", {class: "first"}, "Highest rated")),
    el("div", {class: "info"},
      el("div", {class: "title"}, el("h3", {class: p.name.length > 8 && "long"}, pick ? p.name : link(p.url, p.name)),
        rating ? el("div", {class: "rating"}, rating.toFixed(2), el("small", {}, `${SIDE[group.side]} rating`)) : null),
      el("div", {class: "small"}, p.flag && picture(`https://cdn.jsdelivr.net/npm/flag-icons@7.2.3/flags/4x3/${p.flag}.svg`, "", p.country || ""), [p.full_name || p.country, p.age].filter(Boolean).join(", ")),
      el("div", {class: "team"}, p.logo && picture(p.logo, ""), p.team, p.rank && el("span", {}, `#${p.rank}`)),
      p.roles[group.side] && el("div", {class: "small"}, `Usual ${SIDE[group.side]} role: ${p.roles[group.side]}`),
      !p.in_lineup && el("div", {class: "small"}, "Not in HLTV's current lineup"),
      p.old_team && el("div", {class: "small"}, `Positions from ${p.old_team}`),
      nextMatch(p),
      el("div", {class: "buttons"}, el("button", {type: "button", onclick: flip}, "All positions"), link(pov, "Find POVs"))));
}

function back(p, group, flip) {
  const rows = picker.maps.filter(m => p.positions[m.key]).map(m => {
    const mine = m.key === group.map, cell = side => el("td", {class: mine && side === group.side && "asked"}, p.positions[m.key][side] || "–");
    return el("tr", {class: mine && "asked"}, el("th", {scope: "row"}, m.name), cell("ct"), cell("t"));
  });
  const rate = s => p.ratings[s] ? p.ratings[s].toFixed(2) : "–";
  return el("div", {class: "face back", inert: true},
    el("div", {class: "info"},
      el("h3", {}, p.name),
      el("div", {class: "small"}, `CT ${rate("ct")}, T ${rate("t")}`),
      el("table", {}, el("thead", {}, el("tr", {}, el("th", {scope: "col"}, "Map"), el("th", {scope: "col"}, "CT"), el("th", {scope: "col"}, "T"))), el("tbody", {}, ...rows)),
      p.updated && el("div", {class: "small next"}, `Updated ${day(p.updated)}`),
      el("div", {class: "buttons"}, el("button", {type: "button", onclick: flip}, "Back"), link(p.url, "HLTV profile"))));
}

function card(p, group, first, open, pick, picked) {
  const node = el("li", {class: `card${pick ? " pickable" : ""}${picked ? " picked" : ""}`});
  const flip = () => {
    const flipped = node.classList.toggle("flipped");
    sides[0].inert = flipped;
    sides[1].inert = !flipped;
    sides[flipped ? 1 : 0].querySelector("button").focus({preventScroll: true});
  };
  const sides = [front(p, group, first, flip, pick, picked), back(p, group, flip)];
  node.append(el("div", {class: "turn"}, ...sides));
  if (open) { node.classList.add("both"); sides[1].inert = false; }
  return node;
}

// --- results ---

/** Draw the results. `chosen` is the player whose team fills every position, if one was clicked. */
function show(data, chosen = null) {
  const out = [], wasAsked = data.asked, several = data.groups.length > 1;
  const groups = chosen ? data.groups : data.groups.filter(g => g.players.length);
  const everyone = () => { show(data); window.scrollTo({top: scrolledTo}); };
  const pick = several && (p => {
    if (chosen && chosen.id === p.id) return everyone();
    if (!chosen) scrolledTo = window.scrollY;
    show(data, p);
    $("results").scrollIntoView();
    $("results").querySelector(".picked .photo")?.focus({preventScroll: true});
  });
  $("results").classList.toggle("lineup", Boolean(chosen));
  if (chosen) out.push(el("div", {class: "chosen"}, el("p", {}, `${chosen.team} with ${chosen.name}`), el("button", {class: "more", type: "button", onclick: everyone}, "Show all teams")));
  for (const g of groups) {
    const cut = !chosen && groups.length > 2 && g.players.length > PREVIEW;
    const players = chosen ? [...g.players, ...g.others].filter(p => p.team === chosen.team) : cut ? g.players.slice(0, PREVIEW) : g.players;
    const named = Boolean(wasAsked.player);
    out.push(el("section", {class: `group ${g.side}`},
      el("h2", {}, g.title), !chosen && g.what && el("p", {}, g.what),
      players.length ? el("ul", {class: "cards"}, ...players.map(p => card(p, g, p === g.players[0] && g.players.length > 1, named, pick, chosen && chosen.id === p.id)))
        : el("p", {class: "nobody"}, `The database lists nobody from ${chosen.team} here.`),
      cut && el("button", {class: "more", type: "button", onclick: () => ask(g.query)}, `Show all ${g.players.length}`)));
  }
  $("results").replaceChildren(...out);
}

async function run(q) {
  const mine = ++asked;
  $("q").value = q;
  $("results").classList.remove("lineup");
  document.title = q ? `${q} · Who do I watch?` : "Who do I watch?";
  if (!q.trim()) {
    $("results").replaceChildren();
    $("picker").hidden = true;
    return;
  }
  try {
    const resp = await fetch(`/api/search?q=${encodeURIComponent(q)}&top=${$("top").value}&region=${encodeURIComponent(region)}&country=${encodeURIComponent(country)}`);
    if (!resp.ok) throw new Error(resp.status);
    const data = await resp.json();
    if (mine !== asked || !data.ready) return; // a newer search has started, or the first download is still running
    show(data);
    const map = picker.maps.some(m => m.key === data.asked.map) ? data.asked.map : typedMap(q);
    if (!map) { $("picker").hidden = true; return; }
    chosenMap = map;
    drawPicker(data.groups.length === 1 ? data.groups[0] : null);
  } catch {
    if (mine === asked) $("results").replaceChildren();
  }
}

/** The page address holds the question and the filters, so a copied link shows the same players. */
function address(q) {
  const parts = new URLSearchParams();
  if (q) parts.set("q", q);
  if ($("top").value !== "30") parts.set("top", $("top").value);
  if (region) parts.set("region", region);
  if (country) parts.set("country", country);
  return parts.size ? `/?${parts}` : "/";
}

function drawFilters() {
  const term = fold($("region-search")?.value || "");
  const regions = $("regions");
  const countries = $("countries");
  const avail = availableRegions();
  const showRegion = r => !term || fold(r).includes(term);
  const visibleRegions = avail.filter(showRegion);
  const regionButton = r => el("button", {type: "button", "aria-pressed": String(region === r), onclick: () => setFilter(region === r ? "" : r, "")}, r, el("span", {class: "chip-flags"}, ...(picker.countries[r] || []).map(c => c.flag).filter(Boolean).slice(0, 2).map(code => flag(code))));
  if (!term) {
    regions.replaceChildren(el("button", {type: "button", "aria-pressed": String(!region), onclick: () => setFilter("", "")}, "All regions"), ...visibleRegions.map(regionButton));
    countries.hidden = !region || !avail.includes(region);
    if (avail.includes(region)) {
      countries.replaceChildren(el("button", {type: "button", "aria-pressed": String(!country), onclick: () => setFilter(region, "")}, `All ${region}`), ...availableCountries(region).map(c => el("button", {type: "button", "aria-pressed": String(country === c.name), onclick: () => setFilter(region, c.name)}, flag(c.flag), c.name)));
    } else {
      countries.replaceChildren();
    }
  } else {
    const allCountries = avail.flatMap(r => (picker.countries[r] || []));
    const matchCountries = allCountries.filter(c => fold(c.name).includes(term));
    regions.replaceChildren(...visibleRegions.map(regionButton));
    if (visibleRegions.length === 0 && matchCountries.length === 0) {
      regions.replaceChildren(el("span", {class: "filter-empty"}, "No matching region or country"));
    }
    countries.hidden = matchCountries.length === 0;
    if (!countries.hidden) {
      countries.replaceChildren(...matchCountries.map(c => el("button", {type: "button", "aria-pressed": String(country === c.name), onclick: () => setFilter(c.region, country === c.name ? "" : c.name)}, flag(c.flag), c.name)));
    } else {
      countries.replaceChildren();
    }
  }
}

function setFilter(nextRegion, nextCountry) {
  region = nextRegion;
  country = nextCountry;
  history.replaceState(null, "", address($("q").value));
  drawFilters();
  run($("q").value);
}

const availableCountries = r => (picker.countries[r] || []).filter(c => !picker.ranked || (c.rank && c.rank <= Number($("top").value)));
const availableRegions = () => picker.regions.filter(r => !picker.ranked || (picker.region_ranks?.[r] && picker.region_ranks[r] <= Number($("top").value)) || availableCountries(r).length > 0);

function openAddress() {
  const parts = new URLSearchParams(location.search);
  const choose = (id, value, usual) => { $(id).value = value; if ($(id).selectedIndex < 0) $(id).value = usual; };
  choose("top", parts.get("top") || "30", "30");
  let wantedRegion = parts.get("region") || "";
  const wantedCountry = parts.get("country") || "";
  if (wantedCountry && !wantedRegion) wantedRegion = Object.keys(picker.countries).find(r => (picker.countries[r] || []).some(c => c.name === wantedCountry)) || "";
  region = availableRegions().includes(wantedRegion) ? wantedRegion : "";
  country = availableCountries(region).some(c => c.name === wantedCountry) ? wantedCountry : "";
  drawFilters();
  run(parts.get("q") || "");
}

function ask(q) {
  history.pushState(null, "", address(q));
  run(q);
  window.scrollTo({top: 0});
}

// --- position picker ---

/** The key of the map named in the text, if it is one the picker has. */
function typedMap(text) {
  const words = ` ${fold(text)} `;
  return picker?.maps.find(m => m.words.some(w => words.includes(` ${w} `)))?.key;
}

function drawPicker(found) {
  chosenMap = chosenMap || picker.maps[0].key;
  const map = picker.maps.find(m => m.key === chosenMap);
  $("maps").replaceChildren(...picker.maps.map(m => el("button", {type: "button", "aria-pressed": String(m === map), onclick: () => { chosenMap = m.key; drawPicker(null); $("maps").querySelector("[aria-pressed=true]").focus(); }}, m.name)));
  $("spots").replaceChildren(...["ct", "t"].map(side => el("div", {class: side}, el("b", {}, SIDE[side]),
    ...map[side].map(p => el("button", {type: "button", title: p.what, onclick: () => ask(`${map.name} ${SIDE[side]} ${p.name}`),
      "aria-pressed": String(Boolean(found && found.map === map.key && found.side === side && found.position === p.name))}, p.name)))));
  $("picker").hidden = false;
}

$("q").addEventListener("input", () => {
  const map = typedMap($("q").value);
  if (!map) { $("picker").hidden = true; return; }
  chosenMap = map;
  drawPicker(null);
});
$("filters-button").addEventListener("click", () => {
  $("filters").hidden = !$("filters").hidden;
  $("filters-button").setAttribute("aria-expanded", String(!$("filters").hidden));
});

/** Load the picker. On the very first start the data is still downloading, so ask again until it is there. */
async function load() {
  let data;
  try { data = await (await fetch("/api/positions")).json(); }
  catch { return setTimeout(load, 5000); }
  $("problems").textContent = data.problems.length ? `Last refresh had a problem: ${data.problems.join("; ")}. Showing the saved copy.` : "";
  if (!data.ready) {
    return setTimeout(load, 5000);
  }
  picker = data;
  $("published").textContent = data.published ? `, published ${day(data.published)}` : "";
  $("hltv").textContent = data.hltv_at ? `, saved ${day(new Date(data.hltv_at * 1000).toISOString().slice(0, 10))}` : "";
  openAddress();
}

$("form").addEventListener("submit", e => { e.preventDefault(); ask($("q").value); });
$("top").addEventListener("change", () => {
  if (!availableRegions().includes(region)) region = "";
  if (region && !availableCountries(region).some(c => c.name === country)) country = "";
  history.replaceState(null, "", address($("q").value));
  drawFilters();
  run($("q").value);
});
$("region-search").addEventListener("input", drawFilters);
window.addEventListener("popstate", openAddress);
load();
