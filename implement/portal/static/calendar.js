// Work with calendar days in Vietnam, independently of the browser's time zone.
(() => {
  const day = 86400000;
  const today = () => Math.floor((Date.now() + 7 * 3600000) / day);
  const monday = n => n - ((new Date(n * day).getUTCDay() + 6) % 7);
  const iso = n => new Date(n * day).toISOString().slice(0, 10);
  const format = n => iso(n).split("-").reverse().join("/");
  const picker = document.getElementById("pick");
  let start;

  function show(selected) {
    start = monday(selected);
    picker.value = iso(selected);
    document.getElementById("period").textContent =
      format(start) + " – " + format(start + 5);
    document.querySelectorAll("time[data-day]").forEach(el => {
      const n = start + Number(el.dataset.day) - 2;
      el.dateTime = iso(n);
      el.textContent = el.closest(".weekday") ? format(n).slice(0, 5) : format(n);
    });
    document.querySelectorAll("[data-column]").forEach(el => {
      const active = start + Number(el.dataset.column) - 2 === today();
      el.classList.toggle("today", active);
      if (active) el.setAttribute("aria-current", "date");
      else el.removeAttribute("aria-current");
    });
  }
  document.getElementById("previous").onclick = () => show(start - 7);
  document.getElementById("next").onclick = () => show(start + 7);
  document.getElementById("current").onclick = () => show(today());
  picker.onchange = () => {
    const value = picker.valueAsNumber;
    show(Number.isFinite(value) ? value / day : today());
  };
  show(today());
})();
