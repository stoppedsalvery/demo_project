(() => {
  const MIN_KO = /[\uAC00-\uD7A3]/;
  const MIN_EN = /[A-Za-z]/;
  let lastSaved = { ko: "", en: "" };
  let debounce = 0;

  function today() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  }

  function clock() {
    return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function sourceText() {
    const box = document.querySelector("textarea[aria-label='Source text']") || document.querySelector("textarea.er8xn");
    return (box?.value || "").trim();
  }

  function resultText() {
    const region = document.querySelector("[aria-label='Translation results'], [role='region']");
    const candidates = [
      document.querySelector("span[jsname='W297wb']"),
      document.querySelector("[data-result-index]"),
      region?.querySelector("[lang='en']"),
      ...document.querySelectorAll("[lang='en']"),
    ].filter(Boolean);
    for (const node of candidates) {
      const text = (node.innerText || node.textContent || "").trim();
      if (text && MIN_EN.test(text) && text !== sourceText()) return text;
    }
    return "";
  }

  function languages() {
    const tabs = [...document.querySelectorAll("[role='tab'][aria-selected='true']")].map((el) => (el.innerText || "").trim());
    const source = tabs[0] || "";
    const target = tabs[1] || tabs.find((t, i) => i > 0) || "";
    return { source, target };
  }

  function isKoEn() {
    const { source, target } = languages();
    const url = new URL(location.href);
    const sl = url.searchParams.get("sl") || "";
    const tl = url.searchParams.get("tl") || "";
    const sourceOk = sl === "ko" || /korean|한국어|한국어/i.test(source) || MIN_KO.test(sourceText());
    const targetOk = tl === "en" || /english|영어/i.test(target);
    return sourceOk && targetOk;
  }

  function save(ko, en) {
    if (!ko || !en || ko === lastSaved.ko && en === lastSaved.en) return;
    if (!MIN_KO.test(ko) || !MIN_EN.test(en)) return;
    lastSaved = { ko, en };
    const date = today();
    const entry = { t: clock(), ko, en };
    chrome.storage.local.get({ days: {} }, (data) => {
      const days = data.days || {};
      const list = days[date] || [];
      const last = list[list.length - 1];
      if (last && last.ko === ko && last.en === en) return;
      const stillTyping = last && Date.now() - (last.ms || 0) < 120000 && (ko.startsWith(last.ko) || last.ko.startsWith(ko));
      entry.ms = Date.now();
      if (stillTyping) list[list.length - 1] = entry;
      else list.push(entry);
      days[date] = list;
      chrome.storage.local.set({ days });
    });
  }

  function capture() {
    if (!isKoEn()) return;
    const ko = sourceText();
    const en = resultText();
    if (ko && en) save(ko, en);
  }

  function schedule() {
    clearTimeout(debounce);
    debounce = setTimeout(capture, 1500);
  }

  const observer = new MutationObserver(schedule);
  observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  document.addEventListener("input", schedule, true);
  window.addEventListener("hashchange", schedule);
  setInterval(capture, 2500);
  schedule();
})();
