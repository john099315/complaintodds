/* ComplaintOdds page behaviour: the list of a page's parts, the state menu, tooltips and sortable tables.
   Every number these scripts show is also printed in the page's tables. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  // A long page gets a folded list of its parts under its head. Each part gets an address, so a link can point at it.
  (function () {
    var head = document.querySelector("main > .head"), parts = document.querySelectorAll("main > .sec > h2");
    if (!head || parts.length < 5) return;
    var words = document.documentElement.lang === "es" ? "En esta página" : "On this page";
    var box = document.createElement("details"), sum = document.createElement("summary"), list = document.createElement("nav");
    box.className = "toc"; sum.textContent = words; list.setAttribute("aria-label", words);
    var used = {};
    Array.prototype.forEach.call(document.querySelectorAll("[id]"), function (n) { used[n.id] = 1; });
    Array.prototype.forEach.call(parts, function (h) {
      var sec = h.parentNode;
      if (!sec.id) {
        var base = h.textContent.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 60) || "part";
        var id = base, n = 2;
        while (used[id]) { id = base + "-" + n; n += 1; }
        used[id] = 1; sec.id = id;
      }
      var a = document.createElement("a"); a.href = "#" + sec.id; a.textContent = h.textContent; list.appendChild(a);
    });
    list.addEventListener("click", function () { box.open = false; });
    box.appendChild(sum); box.appendChild(list); head.appendChild(box);
    if (location.hash.length > 1) {
      var at = null;
      try { at = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) { at = null; }
      if (at) at.scrollIntoView();
    }
  })();
  // The menu of states. It is hidden until this script runs, then goes to the state the reader picks.
  Array.prototype.forEach.call(document.querySelectorAll("select.go"), function (s) {
    s.hidden = false;
    s.addEventListener("change", function () { if (s.value) { location.href = s.value; } });
    window.addEventListener("pageshow", function () { s.selectedIndex = 0; });
  });
  /* Counts that something was done on a page: a lookup, a link followed to a state's complaint form. It passes a
     name and, at most, a state and a kind of insurance. Nothing a visitor types is ever passed. A page without the
     visit counter (the complaint writer, the deadline check) has no gtag, and then this does nothing. */
  window.coCount = function (name, params) {
    try { if (typeof window.gtag === "function") window.gtag("event", name, params || {}); } catch (e) { /* counting never breaks a page */ }
  };
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function fmt(n) { return Number(n).toLocaleString("en-US"); }
  function p0(x) { return Math.floor(x + 0.5) + "%"; }
  function usd(x) { return "$" + Math.floor(x + 0.5).toLocaleString("en-US"); }

  /* ---- tooltip: hover and keyboard focus show the counts behind a bar ---- */
  var tip = $("tip");
  function showTip(text, x, y) {
    if (!tip) return;
    tip.textContent = text; tip.hidden = false;
    var w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.max(8, Math.min(innerWidth - w - 8, x - w / 2)) + "px";
    tip.style.top = (y - h - 12 < 8 ? y + 16 : y - h - 12) + "px";
  }
  function hideTip() { if (tip) tip.hidden = true; }
  document.addEventListener("pointermove", function (e) {
    var m = e.target.closest && e.target.closest("[data-tip]");
    if (m) showTip(m.dataset.tip, e.clientX, e.clientY); else hideTip();
  });
  document.addEventListener("focusin", function (e) {
    var m = e.target.closest && e.target.closest("[data-tip]");
    if (m) { var b = m.getBoundingClientRect(); showTip(m.dataset.tip, b.left + b.width / 2, b.top); }
  });
  document.addEventListener("focusout", hideTip);
  addEventListener("scroll", hideTip, { passive: true });

  /* ---- sortable tables: header buttons on wide screens, a select on phones ---- */
  [].forEach.call(document.querySelectorAll("table.sortable"), function (t, n) {
    var body = t.tBodies[0], heads = [].slice.call(t.tHead.rows[0].cells);
    var col = +(t.dataset.col || 1), dir = t.dataset.dir === "asc" ? 1 : -1;      /* how the rows arrive from the server */
    var box = el("div", "sortsel"), lab = el("label", null, "Sort by"), sel = el("select");
    sel.id = (t.id || "table" + n) + "-sort"; lab.htmlFor = sel.id;
    heads.forEach(function (th, i) {
      var b = th.querySelector("button"); if (!b) return;
      var o = el("option", null, b.textContent); o.value = i; sel.appendChild(o);
    });
    sel.value = col; box.appendChild(lab); box.appendChild(sel);
    var holder = t.parentNode; holder.parentNode.insertBefore(box, holder);
    function isText(i) { return heads[i].dataset.type === "text"; }
    function first(i) { return heads[i].dataset.type === "num" ? -1 : 1; }      /* names and ranks start from the top */
    function draw() {
      var rows = [].slice.call(body.rows);
      rows.sort(function (a, b) {
        var x = a.cells[col].dataset.v || "", y = b.cells[col].dataset.v || "";
        if (!isText(col) && (x === "" || y === "")) return (x === "") - (y === "");      /* a cell with no figure goes last */
        return (isText(col) ? x.localeCompare(y) : parseFloat(x) - parseFloat(y)) * dir;
      });
      rows.forEach(function (r) { body.appendChild(r); });
      heads.forEach(function (th, i) { if (i === col) th.setAttribute("aria-sort", dir < 0 ? "descending" : "ascending"); else th.removeAttribute("aria-sort"); });
    }
    function pick(i) { if (i === col) dir = -dir; else { col = i; dir = first(i); } sel.value = col; draw(); }
    t.tHead.addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) pick(heads.indexOf(b.closest("th"))); });
    sel.addEventListener("change", function () { col = +sel.value; dir = first(col); draw(); });
    heads[col].setAttribute("aria-sort", dir < 0 ? "descending" : "ascending");
  });
  /* ---- tables on a phone: the other figures of a row open on request, and a long list of problems starts short ---- */
  [].forEach.call(document.querySelectorAll("table"), function (t) {
    var body = t.tBodies[0];
    if (!body || !body.querySelector("td.x")) return;
    [].forEach.call(body.rows, function (r) {
      var cell = el("td", "fold"), b = el("button", null, "More figures");
      b.type = "button"; b.setAttribute("aria-expanded", "false");
      b.addEventListener("click", function () {
        var open = r.classList.toggle("open");
        b.setAttribute("aria-expanded", open ? "true" : "false"); b.textContent = open ? "Fewer figures" : "More figures";
      });
      cell.appendChild(b); r.appendChild(cell);
    });
    var cap = +(t.dataset.cap || 0);      /* a list that arrives largest first may ask to start with its top few */
    if (t.classList.contains("sortable") || body.rows.length <= (cap ? cap + 1 : 10)) return;      /* a ranking keeps every row: people look for one name */
    var box = el("p", "showall"), all = el("button", "btn", "Show all " + body.rows.length + " rows");
    all.type = "button";
    all.addEventListener("click", function () { t.classList.add("all"); box.hidden = true; });
    t.classList.add("capped"); if (cap) t.classList.add("cap" + cap); box.appendChild(all);
    var holder = t.parentNode; holder.parentNode.insertBefore(box, holder.nextSibling);
  });

  /* ---- counted: that a visitor went on to the complaint writer or the deadline check, never from where or with what ---- */
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a) return;
    var href = a.getAttribute("href") || "";
    if (/(^|\/)file-a-complaint\/(#|$)/.test(href)) window.coCount("open_writer");
    else if (/claim-deadline-check\/$/.test(href)) window.coCount("open_deadline_check");
  });
})();
