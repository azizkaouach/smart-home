// The page: conversation, analysis, devices and feedback.
// Python decides what happens. This file only sends requests and shows results.

import { scenarios } from "./demo.js";
import { drawTree } from "./tree.js";
import { createRecorder } from "./voice.js";

const $ = (selector) => document.querySelector(selector);
const messages = $("#messages");
const input = $("#command");

let state = null;
let house3d = null;

// ---------- small helpers ----------

function make(tag, text = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  return element;
}

function makeButton(label, onClick) {
  const button = make("button", label);
  button.type = "button";
  button.addEventListener("click", onClick);
  return button;
}

async function send(url, body, method = "POST") {
  const isSound = body instanceof Blob;
  const response = await fetch(url, body === undefined ? { method } : {
    method,
    headers: isSound ? {} : { "Content-Type": "application/json" },
    body: isSound ? body : JSON.stringify(body),
  }).catch(() => { throw new Error("I can't reach the house. Check that app.py is still running."); });
  const data = await response.json().catch(() => ({})); // an error page is not JSON
  if (!response.ok) throw new Error(data.error || "The request failed.");
  return data;
}

// ---------- conversation: numbered utterances ----------

function addLine(who, text) {
  const line = make("p", "", who);
  line.append(make("span", who === "user" ? "You" : "House", "who"), make("span", text, "what"));
  return line;
}

function addTurn(text, note) {
  const turn = make("li");
  turn.append(addLine("user", text));
  if (note) turn.append(make("small", note));
  messages.append(turn);
  turn.scrollIntoView({ block: "end" });
  return turn;
}

function showError(error, turn) {
  console.error(error);
  (turn || messages.appendChild(make("li", "", "unnumbered"))).append(addLine("error", error.message));
  messages.lastElementChild.scrollIntoView({ block: "end" });
}

// Buttons under a question. Once it is answered they become plain text.
function addChoices(turn, choices) {
  const row = make("div", "", "choices");
  for (const [label, onClick] of choices) row.append(makeButton(label, onClick));
  turn.append(row);
  turn.scrollIntoView({ block: "end" });
}

async function say(text, { spoken = false, heard = "" } = {}) {
  document.querySelectorAll(".choices button").forEach((button) => button.replaceWith(make("span", button.textContent)));
  const turn = addTurn(text, heard && heard !== text ? `Heard “${heard}”` : "");
  try {
    const data = await send("/api/command", { text, spoken, linguistics: $("#linguistics").checked });
    const options = data.reasoning.options;
    turn.append(addLine("bot", options.length ? "Do you mean:" : data.reply));
    addChoices(turn, options.map((option, i) => [`${i + 1}. ${option}`, () => say(`${i + 1}`)]));
    turn.tabIndex = 0;
    turn.title = "Show the analysis again";
    const select = () => showAnalysis(data, turn);
    turn.addEventListener("click", (event) => { if (!event.target.closest("button")) select(); });
    turn.addEventListener("keydown", (event) => { if (event.key === "Enter" && event.target === turn) select(); });
    showState(data.state); // first, because the house has already acted
    if ($("#speak").checked) speak(data.reply);
    select();
  } catch (error) {
    showError(error, turn);
  }
}

$("#command-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  say(text);
});

// ---------- voice ----------

const mic = $("#mic");
const recorder = createRecorder(listen, (recording) => {
  mic.setAttribute("aria-pressed", recording);
  mic.textContent = recording ? "Stop" : "Speak";
});

mic.addEventListener("click", async () => {
  try {
    await recorder.toggle();
  } catch {
    showError(new Error("The browser gave no access to a microphone. You can still type."));
  }
});

async function listen(sound) {
  mic.disabled = true;
  mic.textContent = "Listening";
  try {
    const { heard, text, check } = await send("/api/speech", sound);
    if (!text) throw new Error("I didn't hear any words.");
    if (check) { // "on" or "off"? Ask before doing the opposite.
      const turn = addTurn(text, "Spoken");
      turn.append(addLine("bot", "I didn't hear that well. Did you say:"));
      addChoices(turn, [text, check].map((option) => [option, () => say(option, { spoken: true })]));
    } else {
      await say(text, { spoken: true, heard });
    }
  } catch (error) {
    showError(error);
  }
  mic.disabled = false;
  mic.textContent = "Speak";
}

function speak(text) {
  const speech = new SpeechSynthesisUtterance(text);
  speech.lang = "en-GB";
  speechSynthesis.cancel();
  speechSynthesis.speak(speech);
}

// ---------- analysis ----------

function showAnalysis({ reasoning, memory }, turn) {
  messages.querySelector("[aria-current]")?.removeAttribute("aria-current");
  turn.setAttribute("aria-current", "true");
  $("#analysis-empty").hidden = true;
  $("#analysis-body").hidden = false;
  $("#r-guess").textContent = `${reasoning.guess.replace("_", " ")} (${Math.round(reasoning.confidence * 100)}%), ${reasoning.guessed_sentiment}`;
  $("#r-act").textContent = reasoning.linguistics ? reasoning.act : "rules are off";
  $("#r-sentiment").textContent = reasoning.sentiment;
  const reasons = reasoning.reasons.length ? reasoning.reasons
    : [reasoning.linguistics ? "No rule applies, so the classifier decides" : "Only the classifier decides"];
  $("#r-reasons").replaceChildren(...reasons.map((reason) => make("li", reason)));
  $("#r-memory").textContent = memory.join(", ") || "nothing";
  $("#trees").replaceChildren(...reasoning.trees.map(({ tree, means, dropped }) => {
    const figure = make("figure", "", dropped ? "dropped" : "");
    const caption = make("figcaption", [means.join(" / "), dropped].filter(Boolean).join(": "));
    figure.append(caption, drawTree(tree));
    return figure;
  }));
  $("#trees").scrollLeft = 0;
}

// ---------- demo ----------

const picker = $("#scenario");
const next = $("#next");
let step = 0;

picker.append(...scenarios.map((scenario, i) => new Option(`${i + 1}. ${scenario.title}`, i)));

function showNext() {
  const sentences = scenarios[picker.value].say;
  next.textContent = step < sentences.length ? `Say: “${sentences[step]}”` : "Start this example again";
}

async function playNext() {
  const sentences = scenarios[picker.value].say;
  if (step >= sentences.length) step = 0;
  next.disabled = true;
  if (step === 0) await reset();
  await say(sentences[step]);
  step += 1;
  next.disabled = false;
  next.focus({ preventScroll: true }); // Enter or Space plays the next sentence
  showNext();
}

next.addEventListener("click", playNext);
picker.addEventListener("change", () => { step = 0; showNext(); });
$("#linguistics").addEventListener("change", () => { step = 0; showNext(); }); // the same example without rules
showNext();

// ---------- devices ----------

async function act(device, action, room) {
  try {
    showState((await send("/api/action", { device, action, room })).state);
  } catch (error) {
    showError(error);
  }
}

// Clicking a device switches it to its other state.
function toggle(device, room) {
  if (!state) return;
  if (device === "thermostat") return act(device, "up");
  const current = device === "lights" ? state.lights[room] : state[device];
  const opposite = { on: "off", off: "on", open: "close", closed: "open" };
  return act(device, opposite[current], room);
}

// Built once and then updated, so keyboard focus is never lost.
const rows = [
  { name: "Living room light", device: "lights", room: "living room" },
  { name: "Kitchen light", device: "lights", room: "kitchen" },
  { name: "Window", device: "window" },
  { name: "Door", device: "door" },
  { name: "Oven", device: "oven" },
  { name: "Heating", device: "thermostat" },
];
for (const row of rows) {
  const item = make("li");
  row.value = make("span", "", "value");
  if (row.device === "thermostat") {
    const colder = makeButton("−", () => act("thermostat", "down"));
    const warmer = makeButton("+", () => act("thermostat", "up"));
    colder.setAttribute("aria-label", "Colder");
    warmer.setAttribute("aria-label", "Warmer");
    item.append(colder, make("span", row.name), row.value, warmer);
    item.className = "heating";
  } else {
    row.button = makeButton("", () => toggle(row.device, row.room));
    row.button.append(make("span", row.name), row.value);
    item.append(row.button);
  }
  $("#devices").append(item);
}

function showState(newState) {
  state = newState;
  for (const { device, room, value, button } of rows) {
    const now = device === "lights" ? state.lights[room] : state[device];
    value.textContent = device === "thermostat" ? `${now}°C` : now;
    button?.classList.toggle("active", now === "on" || now === "open");
  }
  $("#waiting").replaceChildren(...state.waiting.map(({ minutes, text }) => make("li", `In ${minutes} min: ${text}`)));
  $("#later").hidden = state.waiting.length === 0;
  house3d?.update(state);
}

$("#wait").addEventListener("click", async () => {
  try { showState((await send("/api/wait")).state); } catch (error) { showError(error); }
});

async function reset() {
  try {
    showState((await send("/api/reset")).state);
    messages.replaceChildren();
    $("#analysis-empty").hidden = false;
    $("#analysis-body").hidden = true;
  } catch (error) {
    showError(error);
  }
}
$("#reset").addEventListener("click", () => { step = 0; showNext(); reset(); });

// ---------- feedback ----------

async function showFeedback(feedback) {
  const { negative, positive } = feedback || await send("/api/feedback", undefined, "GET");
  const total = negative.length + positive.length;
  $("#feedback-summary").textContent = total
    ? `${total} message${total === 1 ? "" : "s"} with a feeling: ${negative.length} negative, ${positive.length} positive. Neutral messages are not kept.`
    : "No feedback yet. Every positive or negative message to the house appears here.";
  $("#clear-feedback").hidden = $("#by-device").hidden = $(".columns").hidden = total === 0;

  for (const [name, entries] of Object.entries({ negative, positive })) {
    $(`#${name}-title`).textContent = `${name === "negative" ? "Negative" : "Positive"} (${entries.length})`;
    $(`#${name}`).replaceChildren(...entries.map((entry) => {
      const item = make("li");
      const when = new Date(entry.time).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
      item.append(make("q", entry.text), make("small", `${when}, ${entry.spoken ? "spoken" : "typed"}`));
      return item;
    }));
  }

  const devices = ["lights", "window", "door", "oven", "thermostat", null];
  const count = (entries, device) => entries.filter((entry) => entry.device === device).length;
  const table = $("#by-device");
  const headRow = make("tr");
  headRow.append(make("th", "About"), make("th", "Negative"), make("th", "Positive"));
  table.replaceChildren(headRow, ...devices.filter((device) => count(negative, device) + count(positive, device)).map((device) => {
    const row = make("tr");
    const label = { thermostat: "Heating", null: "The house in general" }[device] || device[0].toUpperCase() + device.slice(1);
    row.append(make("th", label));
    for (const [entries, kind] of [[negative, "negative"], [positive, "positive"]]) {
      const cell = make("td");
      const bar = make("span", String(count(entries, device)), `bar ${kind}`);
      bar.style.setProperty("--share", count(entries, device) / Math.max(1, total));
      cell.append(bar);
      row.append(cell);
    }
    return row;
  }));
}

$("#clear-feedback").addEventListener("click", async () => {
  if (confirm("Delete all feedback? This cannot be undone.")) showFeedback(await send("/api/feedback", undefined, "DELETE"));
});

for (const tab of document.querySelectorAll("[data-view]")) {
  tab.addEventListener("click", () => {
    for (const other of document.querySelectorAll("[data-view]")) {
      other.setAttribute("aria-pressed", other === tab);
      $(`#${other.dataset.view}`).hidden = other !== tab;
    }
    if (tab.dataset.view === "feedback") showFeedback().catch(showError);
  });
}

// ---------- start ----------

send("/api/state", undefined, "GET").then(showState).catch(showError);

import("./house3d.js")
  .then(({ createHouse }) => {
    house3d = createHouse($("#house"), $("#tooltip"), toggle);
    if (state) house3d.update(state);
  })
  .catch((error) => {
    console.error(error);
    $("#house").replaceChildren(make("p", "The 3D house could not start. Everything else still works.", "failed"));
  });
