function formatDay(date, list) {
  const lines = [`# ${date}`, ""];
  for (const item of list) {
    lines.push(`[${item.t}]`);
    lines.push(item.ko);
    lines.push(item.en);
    lines.push("");
  }
  return lines.join("\n").trim() + "\n";
}

async function load() {
  const { days = {} } = await chrome.storage.local.get("days");
  const dates = Object.keys(days).sort().reverse();
  const select = document.getElementById("day");
  const current = select.value;
  select.innerHTML = dates.length
    ? dates.map((d) => `<option value="${d}">${d}</option>`).join("")
    : `<option value="">No days yet</option>`;
  if (current && dates.includes(current)) select.value = current;
  else if (dates[0]) select.value = dates[0];
  render(days);
}

function render(days) {
  const date = document.getElementById("day").value;
  const list = (days[date] || []);
  document.getElementById("count").textContent = date ? `${list.length} note(s)` : "";
  document.getElementById("out").textContent = list.length ? formatDay(date, list) : "Nothing yet.";
}

function download(name, text) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}

document.getElementById("day").onchange = async () => {
  const { days = {} } = await chrome.storage.local.get("days");
  render(days);
};

document.getElementById("copy").onclick = async () => {
  const { days = {} } = await chrome.storage.local.get("days");
  const date = document.getElementById("day").value;
  const text = formatDay(date, days[date] || []);
  await navigator.clipboard.writeText(text);
  document.getElementById("copy").textContent = "Copied";
  setTimeout(() => { document.getElementById("copy").textContent = "Copy this day"; }, 1200);
};

document.getElementById("txt").onclick = async () => {
  const { days = {} } = await chrome.storage.local.get("days");
  const date = document.getElementById("day").value;
  download(`notes-${date}.txt`, formatDay(date, days[date] || []));
};

document.getElementById("json").onclick = async () => {
  const { days = {} } = await chrome.storage.local.get("days");
  const date = document.getElementById("day").value;
  download(`notes-${date}.json`, JSON.stringify(days[date] || [], null, 2));
};

document.getElementById("clear").onclick = async () => {
  const date = document.getElementById("day").value;
  if (!date || !confirm(`Clear all notes for ${date}?`)) return;
  const { days = {} } = await chrome.storage.local.get("days");
  delete days[date];
  await chrome.storage.local.set({ days });
  load();
};

load();
chrome.storage.onChanged.addListener(load);
