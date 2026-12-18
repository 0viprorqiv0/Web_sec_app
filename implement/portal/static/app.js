const $ = (selector) => document.querySelector(selector);
const all = (selector) => [...document.querySelectorAll(selector)];
document.addEventListener("click", (event) => {
  const trigger = event.target.closest("[data-open]");
  if (trigger) document.getElementById(trigger.dataset.open).showModal();
  if (event.target.closest("[data-close]"))
    event.target.closest("dialog").close();
  for (const menu of all("header details[open]")) {
    if (!menu.contains(event.target) || trigger) menu.open = false;
  }
});
$("#toggle")?.addEventListener("click", (event) => {
  event.target.setAttribute("aria-expanded", $("nav").classList.toggle("open"));
});
$("#reveal")?.addEventListener("change", (event) => {
  $("input[name=password]").type = event.target.checked ? "text" : "password";
});
$("#switch")?.addEventListener("click", (event) => {
  event.target.textContent = $(".week").parentElement.classList.toggle("list")
    ? "Lịch tuần"
    : "Danh sách";
});
$("#print")?.addEventListener("click", () => window.print());
for (const block of all(".block")) {
  block.style.top = block.dataset.start - 420 + "px";
  block.style.height = block.dataset.end - block.dataset.start + "px";
}
$("#copy")?.addEventListener("click", async (event) => {
  try {
    await navigator.clipboard.writeText($("code").textContent);
    event.target.textContent = "Đã sao chép";
  } catch {
    event.target.textContent = "Hãy sao chép thủ công";
  }
});
document.addEventListener("submit", (event) => {
  if (event.submitter) event.submitter.disabled = true;
});
window.addEventListener("pageshow", () => {
  all("form button:disabled").forEach((button) => (button.disabled = false));
});
function setupFilters() {
  if (!$(".filters")) return;
  const search = $("input[type=search]");
  const controls = all("[data-key]");
  const [from, to] = all("input[type=date]");
  const rows = all("[data-row]");
  const normalize = (s) =>
    s
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replaceAll("đ", "d");
  for (const row of rows) {
    if (row.tagName === "TR") {
      const heads = row.closest("table").querySelectorAll("th");
      [...row.cells].forEach(
        (cell, i) => (cell.dataset.label = heads[i].textContent),
      );
    }
  }
  const labels = rows.map((row) => normalize(row.innerText));
  const empty = document.createElement("p");
  empty.className = "notice";
  empty.textContent = "Không có kết quả phù hợp.";
  $(".filters").after(empty);
  for (const control of controls) {
    const values = new Set(rows.map((row) => row.dataset[control.dataset.key]));
    for (const value of [...values].sort()) {
      if (value) control.add(new Option(value, value));
    }
  }
  function filter() {
    const needle = normalize(search.value.trim());
    rows.forEach((row, i) => {
      row.hidden =
        !labels[i].includes(needle) ||
        controls.some(
          (input) =>
            input.value && input.value !== row.dataset[input.dataset.key],
        ) ||
        Boolean(
          (from?.value && row.dataset.date < from.value) ||
          (to?.value && row.dataset.date > to.value),
        );
    });
    empty.hidden = !rows.length || rows.some((row) => !row.hidden);
  }
  search.value = new URLSearchParams(location.search).get("q") || "";
  $(".filters").addEventListener("input", filter);
  $("[data-clear]").onclick = () => {
    all(".filters input,.filters select").forEach((el) => (el.value = ""));
    filter();
  };
  filter();
  $("[data-export]")?.addEventListener("click", () => {
    const escape = (value) =>
      '"' +
      value
        .trim()
        .replace(/^[=+@-]/, "'$&")
        .replaceAll('"', '""') +
      '"';
    const fields = all("thead th").map((th) => th.innerText);
    const data = [
      fields,
      ...rows
        .filter((r) => !r.hidden)
        .map((r) => [...r.cells].map((c) => c.innerText)),
    ];
    const csv = data
      .map((row) =>
        row
          .filter((_, i) => !["Thao tác", "Chi tiết"].includes(fields[i]))
          .map(escape)
          .join(","),
      )
      .join("\r\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob(["\ufeff", csv], { type: "text/csv;charset=utf-8" }),
    );
    a.download = "web-sec.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
}
setupFilters();

const live = $("#live");
if (live) {
  let paused = false;
  const statusLine = $("#status");
  live.onclick = () => {
    paused = !paused;
    live.textContent = paused ? "Tiếp tục" : "Tạm dừng";
    statusLine.textContent = paused ? "Đã tạm dừng" : "Tự cập nhật mỗi 2 giây";
  };
  const busy = () =>
    paused ||
    document.hidden ||
    $("dialog[open]") ||
    $(".filters:focus-within");
  async function poll() {
    try {
      if (busy()) return;
      const response = await fetch("/admin/registrations/revision");
      if (response.redirected) return location.replace("/login");
      if (!response.ok) throw Error();
      const { revision } = await response.json();
      if (Number(live.dataset.revision) !== revision && !busy()) {
        const update = await fetch("/admin/registrations");
        if (!update.ok || update.redirected) throw Error();
        const doc = new DOMParser().parseFromString(
          await update.text(),
          "text/html",
        );
        if (busy()) return;
        const values = all(".filters input,.filters select").map(
          (el) => el.value,
        );
        $(".stats").replaceWith(doc.querySelector(".stats"));
        $(".flush").replaceWith(doc.querySelector(".flush"));
        live.dataset.revision = doc.querySelector("#live").dataset.revision;
        setupFilters();
        all(".filters input,.filters select").forEach(
          (el, i) => (el.value = values[i]),
        );
        $(".filters").dispatchEvent(new Event("input"));
      }
      if (!paused)
        statusLine.textContent =
          "Đã cập nhật lúc " + new Date().toLocaleTimeString("vi-VN");
    } catch {
      statusLine.textContent = "Đang kết nối lại…";
    } finally {
      setTimeout(poll, 2000);
    }
  }
  setTimeout(poll, 2000);
}
