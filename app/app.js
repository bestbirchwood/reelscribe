"use strict";
// ReelScribe web UI. All texts are set with textContent (never innerHTML with foreign data).
const $ = (s, e = document) => e.querySelector(s);
const LANG = (navigator.language || "en").toLowerCase().startsWith("de") ? "de" : "en";
document.documentElement.lang = LANG;

const T = {
  en: {
    subtitle: "Your saved Instagram reels as searchable text: what is said and what is shown, read locally on your own machine.",
    runNow: "Check now", logout: "Log out", loginTitle: "Log in", password: "Password", login: "Log in",
    collections: "Collections", linkLabel: "Link to a saved collection", watchDaily: "Check daily for new reels",
    add: "Add", addHint: "Without the tick the collection is read completely once and not checked again. To get the link, open Saved on instagram.com in your browser, open the collection and copy the address.",
    search: "Search", searchPlaceholder: "Text, author or note", collection: "Collection", allCollections: "All collections",
    copyYourself: "Please copy it yourself", copyYourselfText: "The browser does not allow automatic copying here. The text is selected: copy it with Ctrl+C or Cmd+C.",
    text: "Text", close: "Close",
    fOpen: "Open", fLater: "Later", fDone: "Done", fDismissed: "Dismissed", fAll: "All",
    sNew: "New", sLater: "Later", sDone: "Done", sDismissed: "Dismissed",
    screen: "Text on screen", speech: "Spoken", note: "Note", notePlaceholder: "For example: try this in my homelab",
    copy: "Copy as text", copied: "Copied", retry: "Try again",
    stQueued: "Waiting to be read", stFailed: "Reading failed", found: "found",
    taskN: (n) => `Copy ${n} saved for later as AI task`, taskNone: "Nothing saved for later yet",
    taskCopied: "Copied. Now paste it into your AI chat",
    empty: "Nothing in this view.", emptyAll: "No reels yet. Add a collection above.",
    unreachable: "Service not reachable: ",
    nCollections: (n, w) => `${n} ${n === 1 ? "collection" : "collections"}, ${w} checked daily.`,
    noCollections: "No collection added yet.",
    nCounts: (d, q, f) => `${d} ${d === 1 ? "reel" : "reels"} read, ${q} waiting, ${f} failed.`,
    runs: (l, n) => `Last run: ${l}. Next run: ${n}.`,
    windowAlways: "Reels are read any time", windowFrom: (w) => `Reels are read between ${w}`,
    perReel: (n) => `, about ${n} ${n === 1 ? "minute" : "minutes"} per reel.`,
    never: "none yet", noCookie: "No Instagram cookie configured. Set IG_SESSIONID in your .env file and restart.",
    running: "Running: ",
    colWait: "Will be read in the next run.", colReading: (t) => `Being read, ${t} so far. The rest follows in the next runs.`,
    colWatched: (t, z) => `${t}. Checked daily, last time ${z}.`, colOnce: (t, d) => `${t}. Read completely once on ${d}, not checked any more.`,
    colProblem: (e) => `Problem in the last run: ${e}`, reelsN: (n, q) => `${n} ${n === 1 ? "reel" : "reels"}` + (q ? `, ${q} of them waiting` : ""),
    daily: "Check daily", check: "Check", remove: "Remove", reallyRemove: "Really remove?",
    removeHint: "The reels stay in the list; only the collection is no longer checked.", asking: "Asking Instagram …",
    added: (n) => `“${n}” is added and is being read now. The videos are processed in the processing window.`,
    aiIntro: "Here are reels I saved for later in ReelScribe. Please:",
    ai1: "1. Summarise each reel in one sentence.",
    ai2: (ctx) => `2. Judge whether it is useful for me${ctx ? ` (my setup: ${ctx})` : ""}.`,
    ai3: "3. Sort them by benefit and effort, ask me which ones to implement, then help me implement them.",
    aiLink: "Link", aiNote: "My note", aiScreen: "Text on screen", aiSpeech: "Spoken", aiCaption: "Caption",
    by: "Reel by",
  },
  de: {
    subtitle: "Deine gespeicherten Instagram-Reels als durchsuchbarer Text: was gesagt und was gezeigt wird, lokal auf deinem eigenen Rechner ausgelesen.",
    runNow: "Jetzt prüfen", logout: "Abmelden", loginTitle: "Anmelden", password: "Passwort", login: "Anmelden",
    collections: "Sammlungen", linkLabel: "Link zu einer gespeicherten Sammlung", watchDaily: "Täglich auf neue Reels prüfen",
    add: "Hinzufügen", addHint: "Ohne Haken wird die Sammlung einmal komplett eingelesen und danach nicht mehr geprüft. Den Link findest du auf instagram.com im Browser unter Gespeichert: Sammlung öffnen und die Adresse kopieren.",
    search: "Suchen", searchPlaceholder: "Text, Autor oder Notiz", collection: "Sammlung", allCollections: "Alle Sammlungen",
    copyYourself: "Bitte selbst kopieren", copyYourselfText: "Der Browser erlaubt hier kein automatisches Kopieren. Der Text ist markiert: mit Strg+C oder Cmd+C kopieren.",
    text: "Text", close: "Schließen",
    fOpen: "Offen", fLater: "Merken", fDone: "Umgesetzt", fDismissed: "Verworfen", fAll: "Alle",
    sNew: "Neu", sLater: "Merken", sDone: "Umgesetzt", sDismissed: "Verworfen",
    screen: "Text im Bild", speech: "Gesprochenes", note: "Notiz", notePlaceholder: "Zum Beispiel: im Homelab ausprobieren",
    copy: "Als Text kopieren", copied: "Kopiert", retry: "Neu versuchen",
    stQueued: "Wird noch ausgelesen", stFailed: "Auslesen fehlgeschlagen", found: "gefunden am",
    taskN: (n) => `${n} gemerkte als KI-Auftrag kopieren`, taskNone: "Noch nichts gemerkt",
    taskCopied: "Kopiert. Jetzt im KI-Chat einfügen",
    empty: "Nichts in dieser Ansicht.", emptyAll: "Noch keine Reels. Oben eine Sammlung hinzufügen.",
    unreachable: "Dienst nicht erreichbar: ",
    nCollections: (n, w) => `${n} ${n === 1 ? "Sammlung" : "Sammlungen"}, davon ${w} mit täglicher Prüfung.`,
    noCollections: "Noch keine Sammlung eingetragen.",
    nCounts: (d, q, f) => `${d} ${d === 1 ? "Reel" : "Reels"} ausgelesen, ${q} in der Warteschlange, ${f} Fehler.`,
    runs: (l, n) => `Letzter Lauf: ${l}. Nächster Lauf: ${n}.`,
    windowAlways: "Ausgelesen wird jederzeit", windowFrom: (w) => `Ausgelesen wird zwischen ${w} Uhr`,
    perReel: (n) => `, im Schnitt ${n} ${n === 1 ? "Minute" : "Minuten"} pro Reel.`,
    never: "noch keiner", noCookie: "Kein Instagram-Cookie hinterlegt. IG_SESSIONID in der .env-Datei eintragen und neu starten.",
    running: "Läuft gerade: ",
    colWait: "Wird beim nächsten Lauf eingelesen.", colReading: (t) => `Wird gerade eingelesen, bisher ${t}. Der Rest folgt bei den nächsten Läufen.`,
    colWatched: (t, z) => `${t}. Wird täglich geprüft, zuletzt ${z}.`, colOnce: (t, d) => `${t}. Einmal komplett eingelesen am ${d}, wird nicht mehr geprüft.`,
    colProblem: (e) => `Problem beim letzten Lauf: ${e}`, reelsN: (n, q) => `${n} ${n === 1 ? "Reel" : "Reels"}` + (q ? `, davon ${q} in der Warteschlange` : ""),
    daily: "Täglich prüfen", check: "Prüfen", remove: "Entfernen", reallyRemove: "Wirklich entfernen?",
    removeHint: "Die Reels bleiben in der Liste, nur die Sammlung wird nicht mehr geprüft.", asking: "Frage Instagram …",
    added: (n) => `„${n}“ ist eingetragen und wird jetzt eingelesen. Das Auslesen der Videos folgt im Zeitfenster.`,
    aiIntro: "Hier sind Reels, die ich mir in ReelScribe gemerkt habe. Bitte:",
    ai1: "1. Fasse jedes Reel in einem Satz zusammen.",
    ai2: (ctx) => `2. Bewerte, ob es für mich nützlich ist${ctx ? ` (mein Setup: ${ctx})` : ""}.`,
    ai3: "3. Sortiere nach Nutzen und Aufwand, frag mich, was ich umsetzen will, und hilf mir dann dabei.",
    aiLink: "Link", aiNote: "Meine Notiz", aiScreen: "Text im Bild", aiSpeech: "Gesprochen", aiCaption: "Beschreibung",
    by: "Reel von",
  },
}[LANG];

document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = T[e.dataset.t]; });
$("#suche").placeholder = T.searchPlaceholder;

const STATES = [["new", T.sNew], ["later", T.sLater], ["done", T.sDone], ["dismissed", T.sDismissed]];
const FILTERS = [["open", T.fOpen], ["later", T.fLater], ["done", T.fDone], ["dismissed", T.fDismissed], ["all", T.fAll]];
let reels = [], filter = "open", suche = "", stand = "", sammlungen = [], sStand = "", sFilter = "", status = {};

async function api(path, data) {
  const opt = data === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-ReelScribe": "1" },
    body: JSON.stringify(data),
  };
  const r = await fetch(path, opt);
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 && j.login) { zeigeAnmeldung(); throw new Error(j.error || "login"); }
  if (!r.ok) throw new Error(j.error || "HTTP " + r.status);
  return j;
}

const loc = LANG === "de" ? "de-DE" : "en-GB";
const datum = (iso) => iso ? new Date(iso).toLocaleDateString(loc, { day: "2-digit", month: "2-digit", year: "numeric" }) : "";
const zeit = (iso) => iso ? new Date(iso).toLocaleString(loc, { weekday: "short", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : T.never;

// ---------- login
function zeigeAnmeldung() {
  $("#inhalt").hidden = true; $("#anmeldung").hidden = false; $("#jetzt").hidden = true;
  $("#passwort").focus();
}
$("#anmelde-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api("/api/login", { password: $("#passwort").value });
    $("#passwort").value = ""; $("#anmelde-meldung").textContent = "";
    $("#anmeldung").hidden = true; $("#inhalt").hidden = false; $("#jetzt").hidden = false;
    stand = ""; sStand = ""; laden();
  } catch (e) { $("#anmelde-meldung").textContent = e.message; }
});
$("#abmelden").addEventListener("click", async () => { await api("/api/logout", {}).catch(() => {}); zeigeAnmeldung(); });

// ---------- status
function statusZeigen(s) {
  status = s;
  const el = $("#status");
  el.replaceChildren();
  const z = s.counts || {};
  const watched = sammlungen.filter((x) => x.watch).length;
  const lines = [
    sammlungen.length ? T.nCollections(sammlungen.length, watched) : T.noCollections,
    T.nCounts(z.done || 0, z.queued || 0, z.failed || 0),
    T.runs(zeit(s.last_run), zeit(s.next_run)),
    (!s.window || ["always", "immer"].includes(s.window) ? T.windowAlways : T.windowFrom(s.window.replace("-", " – ")))
      + (s.sec_per_reel ? T.perReel(Math.max(1, Math.round(s.sec_per_reel / 60))) : "."),
  ];
  if (s.download) lines.push(s.download);
  lines.forEach((t) => { const p = document.createElement("p"); p.textContent = t; el.append(p); });
  const msg = document.createElement("p");
  msg.textContent = s.running ? T.running + s.message : s.message;
  if (!s.cookie) { msg.textContent = T.noCookie; msg.className = "warn"; }
  else if (s.login === "expired") msg.className = "warn";
  el.append(msg);
  $("#jetzt").disabled = !!s.running;
  $("#abmelden").hidden = !s.password;
}

// ---------- copy (navigator.clipboard only exists on HTTPS/localhost; on a LAN address we fall back)
async function kopiere(text) {
  if (navigator.clipboard && window.isSecureContext) {
    try { await navigator.clipboard.writeText(text); return true; } catch { /* fall back */ }
  }
  const ta = document.createElement("textarea");
  ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.top = "-1000px";
  document.body.append(ta); ta.select();
  let ok = false;
  try { ok = document.execCommand("copy"); } catch { ok = false; }
  ta.remove();
  if (ok) return true;
  const t = $("#manuell-text"); t.value = text;
  $("#manuell").showModal(); t.focus(); t.select();
  return false;
}

const kuerzen = (t, n) => (t && t.length > n ? t.slice(0, n) + " […]" : t || "");
const reelLink = (code) => `https://www.instagram.com/reel/${encodeURIComponent(code)}/`;

function alsText(r) {
  return [
    `${T.by} @${r.author}: ${reelLink(r.code)}`,
    r.caption ? `${T.aiCaption}: ${r.caption}` : "",
    r.screen_text ? `${T.aiScreen}:\n${r.screen_text}` : "",
    r.transcript ? `${T.aiSpeech}: ${r.transcript}` : "",
    r.note ? `${T.aiNote}: ${r.note}` : "",
  ].filter(Boolean).join("\n\n");
}

function auftrag() {
  const liste = reels.filter((r) => r.status === "later");
  const kopf = [T.aiIntro, T.ai1, T.ai2(status.ai_context || ""), T.ai3].join("\n");
  const teile = liste.map((r, i) => [
    `## ${i + 1}. @${r.author || "?"}`,
    `${T.aiLink}: ${reelLink(r.code)}`,
    r.note ? `${T.aiNote}: ${r.note}` : "",
    r.screen_text ? `${T.aiScreen}:\n${kuerzen(r.screen_text, 3000)}` : "",
    r.transcript ? `${T.aiSpeech}: ${kuerzen(r.transcript, 4000)}` : "",
    r.caption ? `${T.aiCaption}: ${kuerzen(r.caption, 1500)}` : "",
  ].filter(Boolean).join("\n"));
  return kopf + "\n\n---\n\n" + teile.join("\n\n");
}

// ---------- collections
function sammlungLink(x) {
  let slug = x.slug || "";
  try { slug = decodeURIComponent(slug); } catch { /* keep */ }
  return `https://www.instagram.com/${encodeURIComponent(x.owner || "")}/saved/${encodeURIComponent(slug)}/${encodeURIComponent(x.id)}/`;
}

function sammlungInfo(x) {
  if (x.error) return [T.colProblem(x.error), true];
  const t = T.reelsN(x.count, x.queued);
  if (!x.checked_at) return [T.colWait, false];
  if (!x.complete_at) return [T.colReading(t), false];
  if (x.watch) return [T.colWatched(t, zeit(x.checked_at)), false];
  return [T.colOnce(t, datum(x.complete_at)), false];
}

function sammlungZeile(x) {
  const li = document.createElement("li");
  const a = document.createElement("a");
  a.className = "s-name"; a.textContent = x.name; a.href = sammlungLink(x);
  a.target = "_blank"; a.rel = "noopener noreferrer";
  const [text, fehler] = sammlungInfo(x);
  const info = document.createElement("p");
  info.className = "s-info" + (fehler ? " fehler" : ""); info.textContent = text;
  const ergebnis = document.createElement("p");
  ergebnis.className = "s-ergebnis"; ergebnis.setAttribute("aria-live", "polite");
  const akt = document.createElement("div"); akt.className = "s-aktionen";
  const haken = document.createElement("label"); haken.className = "haken";
  const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = !!x.watch;
  haken.append(cb, " " + T.daily);
  cb.addEventListener("change", async () => {
    try { await api("/api/collections/" + x.id, { watch: cb.checked }); sStand = ""; laden(); }
    catch (e) { cb.checked = !cb.checked; ergebnis.textContent = e.message; }
  });
  const pruefen = document.createElement("button"); pruefen.type = "button"; pruefen.textContent = T.check;
  pruefen.addEventListener("click", async () => {
    pruefen.disabled = true; ergebnis.textContent = T.asking;
    try { ergebnis.textContent = (await api("/api/collections/" + x.id, { check: true })).message; }
    catch (e) { ergebnis.textContent = e.message; }
    pruefen.disabled = false;
  });
  const weg = document.createElement("button"); weg.type = "button"; weg.textContent = T.remove;
  let sicher = null;
  weg.addEventListener("click", async () => {
    if (!sicher) {
      weg.textContent = T.reallyRemove; weg.classList.add("warnen"); ergebnis.textContent = T.removeHint;
      sicher = setTimeout(() => { weg.textContent = T.remove; weg.classList.remove("warnen"); ergebnis.textContent = ""; sicher = null; }, 5000);
      return;
    }
    clearTimeout(sicher);
    try { await api("/api/collections/" + x.id, { remove: true }); sStand = ""; laden(); }
    catch (e) { ergebnis.textContent = e.message; }
  });
  akt.append(haken, pruefen, weg);
  li.append(a, akt, info, ergebnis);
  return li;
}

function sammlungenZeichnen() {
  $("#sammlung-liste").replaceChildren(...sammlungen.map(sammlungZeile));
  const sel = $("#filter-sammlung"), wert = sel.value;
  const opt = (v, t) => { const o = document.createElement("option"); o.value = v; o.textContent = t; return o; };
  sel.replaceChildren(opt("", T.allCollections), ...sammlungen.map((x) => opt(x.id, x.name)));
  sel.value = sammlungen.some((x) => x.id === wert) ? wert : "";
  sFilter = sel.value;
}

$("#neu-sammlung").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const m = $("#neu-meldung"), knopf = $("#neu-sammlung button");
  knopf.disabled = true; m.className = "meldung"; m.textContent = "";
  try {
    const r = await api("/api/collections", { link: $("#neu-link").value.trim(), watch: $("#neu-ueberwachen").checked });
    m.textContent = T.added(r.name);
    $("#neu-link").value = ""; $("#neu-ueberwachen").checked = true; sStand = "";
    setTimeout(laden, 1500);
  } catch (e) { m.className = "meldung fehler"; m.textContent = e.message; }
  knopf.disabled = false;
});
$("#filter-sammlung").addEventListener("change", (e) => { sFilter = e.target.value; zeichnen(); });

// ---------- reels
function passt(r) {
  if (sFilter && !(r.collections || "").split(",").includes(sFilter)) return false;
  if (filter === "open" && r.status !== "new") return false;
  if (!["open", "all"].includes(filter) && r.status !== filter) return false;
  if (!suche) return true;
  return [r.author, r.caption, r.transcript, r.screen_text, r.note].some((t) => (t || "").toLowerCase().includes(suche));
}

function karte(r) {
  const k = $("#karte").content.firstElementChild.cloneNode(true);
  const a = $(".autor", k);
  a.textContent = "@" + (r.author || "?"); a.href = reelLink(r.code);
  $(".datum", k).textContent = T.found + " " + datum(r.found_at);
  $(".sprache", k).textContent = r.language ? r.language.toUpperCase() : "";
  const ts = $(".tstatus", k);
  ts.textContent = { queued: T.stQueued, failed: T.stFailed }[r.state] || "";
  if (r.state === "failed") ts.classList.add("fehler");
  const cap = $(".caption", k);
  cap.textContent = r.caption || "";
  cap.addEventListener("click", () => cap.classList.toggle("offen"));
  const bdet = $(".bdetails", k), tdet = $(".tdetails", k);
  $("summary", bdet).textContent = T.screen; $("summary", tdet).textContent = T.speech;
  if (r.screen_text) { $(".bildtext", k).textContent = r.screen_text; if (!r.transcript) bdet.open = true; } else bdet.remove();
  if (r.transcript) { $(".transkript", k).textContent = r.transcript; if (!r.caption && !r.screen_text) tdet.open = true; } else tdet.remove();
  $(".fehler", k).textContent = r.state !== "done" && r.error ? r.error : "";
  $(".notizlabel", k).textContent = T.note;
  const notiz = $(".notiz", k);
  notiz.placeholder = T.notePlaceholder; notiz.value = r.note || "";
  notiz.addEventListener("change", async () => {
    try { await api("/api/reels/" + r.code, { note: notiz.value }); r.note = notiz.value; }
    catch (e) { $(".fehler", k).textContent = e.message; }
  });
  const stati = $(".stati", k);
  for (const [s, label] of STATES) {
    const b = document.createElement("button");
    b.type = "button"; b.dataset.s = s; b.textContent = label;
    b.setAttribute("aria-pressed", String(r.status === s));
    b.addEventListener("click", async () => {
      try { await api("/api/reels/" + r.code, { status: s }); r.status = s; zeichnen(); }
      catch (e) { $(".fehler", k).textContent = e.message; }
    });
    stati.append(b);
  }
  const kb = $(".kopieren", k);
  kb.textContent = T.copy;
  kb.addEventListener("click", async () => {
    if (await kopiere(alsText(r))) { kb.textContent = T.copied; setTimeout(() => (kb.textContent = T.copy), 1500); }
  });
  const nochmal = $(".nochmal", k);
  if (r.state === "failed") {
    nochmal.textContent = T.retry;
    nochmal.addEventListener("click", async () => {
      try { await api("/api/reels/" + r.code, { retry: true }); r.state = "queued"; zeichnen(); }
      catch (e) { $(".fehler", k).textContent = e.message; }
    });
  } else nochmal.remove();
  return k;
}

function zeichnen() {
  const f = $("#filter");
  f.replaceChildren();
  for (const [id, label] of FILTERS) {
    const n = reels.filter((r) => id === "all" || (id === "open" ? r.status === "new" : r.status === id)).length;
    const b = document.createElement("button");
    b.type = "button"; b.setAttribute("role", "tab"); b.textContent = `${label} (${n})`;
    b.setAttribute("aria-selected", String(filter === id));
    b.addEventListener("click", () => { filter = id; zeichnen(); });
    f.append(b);
  }
  const n = reels.filter((r) => r.status === "later").length;
  const ab = $("#auftrag");
  ab.disabled = n === 0; ab.textContent = n ? T.taskN(n) : T.taskNone;
  const liste = $("#liste");
  const sichtbar = reels.filter(passt);
  liste.replaceChildren(...sichtbar.map(karte));
  if (!sichtbar.length) {
    const p = document.createElement("p");
    p.className = "leer"; p.textContent = reels.length ? T.empty : T.emptyAll;
    liste.append(p);
  }
}

async function laden() {
  try {
    const [s, d, sm] = await Promise.all([api("/api/status"), api("/api/reels"), api("/api/collections")]);
    $("#inhalt").hidden = false; $("#anmeldung").hidden = true; $("#jetzt").hidden = false;
    const neuS = JSON.stringify(sm.collections);
    const imFormular = document.activeElement && document.activeElement.closest && document.activeElement.closest("#neu-sammlung");
    if (neuS !== sStand && !imFormular) { sStand = neuS; sammlungen = sm.collections; sammlungenZeichnen(); }
    statusZeigen(s);
    const neu = JSON.stringify(d.reels);
    if (neu === stand) return;                // unchanged → open details stay open
    if (document.activeElement && document.activeElement.classList.contains("notiz")) return;
    stand = neu; reels = d.reels; zeichnen();
  } catch (e) {
    if (!$("#anmeldung").hidden) return;
    $("#inhalt").hidden = false;
    $("#status").textContent = T.unreachable + e.message;
  }
}

$("#auftrag").addEventListener("click", async (ev) => {
  const b = ev.currentTarget, alt = b.textContent;
  if (await kopiere(auftrag())) { b.textContent = T.taskCopied; setTimeout(() => (b.textContent = alt), 2500); }
});
$("#suche").addEventListener("input", (e) => { suche = e.target.value.trim().toLowerCase(); zeichnen(); });
$("#jetzt").addEventListener("click", async () => {
  try { await api("/api/run", {}); setTimeout(laden, 1500); }
  catch (e) { $("#status").lastChild.textContent = e.message; }
});
laden();
setInterval(() => { if ($("#anmeldung").hidden) laden(); }, 30000);
