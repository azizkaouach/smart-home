// The page: chat, device buttons, and passing the house state to the 3D view.
// Python decides what happens. This file only sends requests and shows results.

const messages = document.querySelector("#messages");
const form = document.querySelector("#command-form");
const input = document.querySelector("#command");
const rulesSwitch = document.querySelector("#linguistics");
const deviceList = document.querySelector("#devices");

let state = null;
let house3d = null;

// ---------- talking to Python ----------

async function send(url, body) {
  const options = body && {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "The request failed.");
  return data;
}

function showState(newState) {
  state = newState;
  drawDevices();
  house3d?.update(state);
}

// ---------- chat ----------

function addMessage(who, text, note) {
  const item = document.createElement("li");
  item.className = who;
  item.textContent = text;
  if (note) {
    const small = document.createElement("small");
    small.textContent = note;
    item.append(small);
  }
  messages.append(item);
  messages.scrollTop = messages.scrollHeight;
}

function showError(error) {
  const offline = error instanceof TypeError;
  addMessage("error", offline ? "I can't reach the house. Check that app.py is still running." : error.message);
}

// The panel over the house: what the classifier guessed and what the rules did.
function showReasoning(reasoning) {
  const describe = (intent, sentiment) => `${intent.replace("_", " ")}, ${sentiment}`;
  const guess = describe(reasoning.guess, reasoning.guessed_sentiment);
  const final = describe(reasoning.intent, reasoning.sentiment);
  document.querySelector("#r-guess").textContent = `${guess} (${Math.round(reasoning.confidence * 100)}% sure of the intent)`;
  document.querySelector("#r-act").textContent = reasoning.act || (reasoning.linguistics ? "no rule applies" : "not checked");
  const reasons = reasoning.reasons.length ? reasoning.reasons : [reasoning.linguistics ? "none" : "rules are off"];
  document.querySelector("#r-reasons").replaceChildren(...reasons.map((reason) => {
    const item = document.createElement("li");
    item.textContent = reason;
    return item;
  }));
  const answer = document.querySelector("#r-final");
  answer.textContent = reasoning.sure ? final : `${final} (too unsure, so I asked)`;
  answer.classList.toggle("corrected", guess !== final);
  document.querySelector("#reasoning").hidden = false;
}

async function say(text) {
  addMessage("user", text);
  try {
    const data = await send("/api/command", { text, linguistics: rulesSwitch.checked });
    addMessage("bot", data.reply, data.reasoning.linguistics ? "" : "Linguistic rules off");
    showReasoning(data.reasoning);
    showState(data.state);
  } catch (error) {
    showError(error);
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  say(text);
});

document.querySelector("#examples").addEventListener("click", (event) => {
  if (event.target.matches("button")) say(event.target.textContent);
});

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

// Rows are built once and then updated, so keyboard focus is never lost.
const rows = [
  { name: "Living room light", device: "lights", room: "living room" },
  { name: "Kitchen light", device: "lights", room: "kitchen" },
  { name: "Window", device: "window" },
  { name: "Door", device: "door" },
  { name: "Oven", device: "oven" },
  { name: "Thermostat", device: "thermostat" },
];

function makeButton(label, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.addEventListener("click", onClick);
  return button;
}

for (const row of rows) {
  const item = document.createElement("li");
  const name = document.createElement("span");
  name.className = "name";
  name.textContent = row.name;
  row.value = document.createElement("span");
  item.append(name, row.value);
  if (row.device === "thermostat") {
    const down = makeButton("−2°", () => act("thermostat", "down"));
    const up = makeButton("+2°", () => act("thermostat", "up"));
    down.setAttribute("aria-label", "Lower the thermostat by 2 degrees");
    up.setAttribute("aria-label", "Raise the thermostat by 2 degrees");
    item.append(down, up);
  } else {
    row.button = makeButton("…", () => toggle(row.device, row.room));
    item.append(row.button);
  }
  deviceList.append(item);
}

function drawDevices() {
  const nextLabel = { on: "Turn off", off: "Turn on", open: "Close", closed: "Open" };
  for (const row of rows) {
    const value = row.room ? state.lights[row.room] : state[row.device];
    row.value.textContent = row.device === "thermostat" ? `${value}°C` : value;
    row.value.className = value === "on" || value === "open" ? "value active" : "value";
    if (row.button) {
      row.button.textContent = nextLabel[value];
      row.button.setAttribute("aria-label", `${nextLabel[value]}: ${row.name}`);
    }
  }
}

// ---------- start ----------

send("/api/state").then(showState).catch(showError);

// Loaded separately: if 3D is unavailable, the chat and buttons still work.
try {
  const { createHouse } = await import("./house3d.js");
  house3d = createHouse(document.querySelector("#house"), document.querySelector("#tooltip"), toggle);
  if (state) house3d.update(state);
} catch (error) {
  console.error(error);
  const note = document.createElement("p");
  note.className = "failed";
  note.textContent = "The 3D house could not load. It needs an internet connection and a browser with WebGL. The chat and the device buttons still work.";
  document.querySelector("#house").replaceChildren(note);
  document.querySelector("#hint").hidden = true;
}
