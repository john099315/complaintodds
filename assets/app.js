/* ComplaintOdds page behaviour: tooltips, sortable tables, the home lookup and the summary builder.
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

  /* ---- home lookup ---- */
  var dataEl = $("lookup-data");
  if (dataEl && $("f-state")) {
    var D = JSON.parse(dataEl.textContent), fState = $("f-state"), fLine = $("f-line"), fIns = $("f-insurer");
    var meter = function (value, label, tipText, ref) {
      var m = el("span", "meter"); m.tabIndex = 0; m.setAttribute("role", "img"); m.setAttribute("aria-label", label); m.dataset.tip = tipText;
      var t = el("span", "track"), f = el("span", "fill"); f.style.width = Math.max(0, Math.min(100, value)) + "%"; t.appendChild(f);
      if (ref != null) { var r = el("span", "ref"); r.style.left = ref + "%"; t.appendChild(r); }
      m.appendChild(t); return m;
    };
    var fill = function (sel, items, keep) {
      sel.textContent = "";
      items.forEach(function (it) { var o = el("option", null, it[1]); o.value = it[0]; sel.appendChild(o); });
      if (keep != null && items.some(function (it) { return it[0] === keep; })) sel.value = keep;
    };
    var state = function () { return D.states.filter(function (s) { return s.slug === fState.value; })[0] || D.states[0]; };
    var line = function () { var s = state(); return s.lines.filter(function (l) { return l.slug === fLine.value; })[0] || s.lines[0]; };
    var fillLines = function () { fill(fLine, state().lines.map(function (l) { return [l.slug, l.name]; }), fLine.value); };
    var fillCompanies = function () {
      var cs = line().companies, top = cs[0][1], items = [];
      cs.forEach(function (c) {
        items.push([c[1], c[5] ? c[0] + " (" + c[5] + ")" : c[0]]);
        if (c[5]) items.push([c[1], c[5] + ": " + c[0]]);      /* the name people know, then the legal name */
      });
      fill(fIns, items.sort(function (a, b) { return a[1].localeCompare(b[1]); }));
      fIns.value = top;
    };
    var render = function () {
      var s = state(), l = line(), c = l.companies.filter(function (x) { return x[1] === fIns.value; })[0] || l.companies[0];
      var n = c[2], prim = s.metrics[0][0], v = c[3][prim] / n * 100;
      $("r-kicker").textContent = s.name + " · " + l.name + " · complaints closed " + s.from + " to " + s.to;
      $("r-name").textContent = c[5] ? c[0] + " (" + c[5] + ")" : c[0];
      var lead = $("r-lead"); lead.textContent = "";
      lead.append(fmt(n) + " complaints named this company" + (c[5] ? ", whose policies are sold as " + c[5] : "") + ". ", el("b", null, p0(v)), " " + s.phrase + ". For all " + l.adj + " insurers in " + s.name + " the figure is " + p0(l.avg[prim]) + "."
        + (c[4] ? " Where money came back, the typical recovery was " + usd(c[4]) + "." : ""));
      var box = $("r-meters"); box.textContent = "";
      s.metrics.forEach(function (m) {
        var val = c[3][m[0]] / n * 100, r = el("div", "mrow");
        r.appendChild(el("div", "mname", m[1]));
        var b = el("div"); b.appendChild(meter(val, m[1] + ": " + p0(val), fmt(c[3][m[0]]) + " of " + fmt(n) + " complaints · " + s.name + " average " + p0(l.avg[m[0]]), l.avg[m[0]]));
        r.appendChild(b); r.appendChild(el("div", "mval", p0(val))); box.appendChild(r);
      });
      var note = $("r-note"); note.textContent = "";
      note.append(el("span", "key"), "Dashed line: all " + l.adj + " insurers in " + s.name + ".");
      var more = $("r-more"); more.textContent = "";
      if (!D.preview) { var a = el("a", null, "Full record for this company"); a.href = s.slug + "/" + l.slug + "/" + c[1] + "/"; more.appendChild(a); }
    };
    fill(fState, D.states.map(function (s) { return [s.slug, s.name]; }));
    fillLines(); fillCompanies(); render();
    fState.addEventListener("change", function () { fillLines(); fillCompanies(); render(); });
    fLine.addEventListener("change", function () { fillCompanies(); render(); });
    fIns.addEventListener("change", render);
  }

  /* ---- complaint summary builder ---- */
  if ($("lb-out")) {
    var STATES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"];
    var lbState = $("lb-state");
    STATES.forEach(function (s) { var o = el("option", null, s); o.value = s; lbState.appendChild(o); });
    lbState.value = "Texas";
    try {
      var q = new URLSearchParams(location.search);
      if (q.get("c")) $("lb-insurer").value = q.get("c").slice(0, 120);
      if (q.get("s") && STATES.indexOf(q.get("s")) >= 0) lbState.value = q.get("s");
    } catch (e) { /* no query string support: start blank */ }
    try {      /* dates handed over by the claim deadline check: read once from this tab's own storage, then removed */
      var kept = JSON.parse(sessionStorage.getItem("co-claim-dates") || "null");
      sessionStorage.removeItem("co-claim-dates");
      if (kept && Array.isArray(kept.lines) && !$("lb-details").value) {
        $("lb-details").value = kept.lines.filter(function (x) { return typeof x === "string"; }).slice(0, 8).join(" ").slice(0, 900);
      }
    } catch (e) { /* storage is off or empty: start blank */ }
    var val = function (id) { return $(id).value.trim(); };
    var longDate = function (s) {
      var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(s); if (!m) return "";
      return new Date(+m[1], +m[2] - 1, +m[3]).toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" });
    };
    var buildSummary = function (f, today) {
      var co = f.insurer || "[insurance company]", L = [];
      L.push("COMPLAINT SUMMARY", "");
      L.push("Insurance company: " + co);
      L.push("Claim number: " + (f.claim || "[claim number]"));
      if (f.dol) L.push("Date of loss or service: " + f.dol);
      L.push(f.role === "third" ? "I am not this company's customer. It insures the other driver, and my claim is against that policy." : f.role === "family" ? "I am filing for a family member, who is the claimant." : "I am this company's policyholder.");
      L.push("", "WHAT HAPPENED");
      var any = false;
      if (f.delay) { any = true; L.push((f.reported ? "I reported this claim on " + f.reported + ". " : "") + "As of " + today + " the company has not resolved it."); }
      if (f.noresp) { any = true; L.push("The company has not returned my calls or messages."); }
      if (f.low) { any = true; L.push("The company's offer is lower than my documented loss." + (f.offer ? " Its offer: " + f.offer + "." : "") + (f.mine ? " My documented amount: " + f.mine + "." : "")); }
      if (f.deny) { any = true; L.push("The company denied the claim. I disagree with the reason it gave."); }
      if (!any && f.reported) L.push("I reported this claim on " + f.reported + ".");
      if (f.details) L.push(f.details);
      if (!any && !f.details && !f.reported) L.push("[Say what went wrong, with dates.]");
      L.push("", "WHAT I AM ASKING FOR");
      if (f.ask) L.push(f.ask);
      else {
        var a = [];
        if (f.delay || f.noresp) a.push("A written decision on my claim and a date for payment.");
        if (f.low) a.push("A written explanation of how the offer was calculated, and a corrected offer.");
        if (f.deny) a.push("A written explanation of the denial that quotes the policy language the company relied on.");
        if (!a.length) a.push("[Say what would resolve this.]");
        a.forEach(function (x) { L.push(x); });
      }
      L.push("", "I ask the Department to send this complaint to " + co + ", require a written response, and review whether the claim was handled according to " + f.state + " insurance law and the policy.", "");
      L.push(f.name || "[your name]");
      if (f.contact) L.push(f.contact);
      return L.join("\n");
    };
    window.__buildSummary = buildSummary;
    // Each other state's department and complaint page, when the page carries the list.
    var DEPTS = {};
    try { DEPTS = JSON.parse($("lb-depts").textContent); } catch (e) { DEPTS = {}; }
    var whereToFile = function () {
      var s = lbState.value, w = $("lb-where"); w.textContent = "";
      var link = function (href, text) { var a = el("a", null, text); a.href = href; return a; };
      if (s === "Texas") w.append("Where to file in Texas: ", link("https://www.tdi.texas.gov/tips/ways-we-can-help.html", "the Texas Department of Insurance complaint page"), ".");
      else if (s === "Connecticut") w.append("Where to file in Connecticut: email the Insurance Department's Consumer Affairs Division at insurance@ct.gov or call 800-203-3447. Its site is ", link("https://portal.ct.gov/cid", "portal.ct.gov/cid"), ".");
      else if (DEPTS[s]) w.append("Where to file in " + DEPTS[s][3] + ": ", link(DEPTS[s][1], "the " + DEPTS[s][0]), ". ", link(DEPTS[s][2], "Its phone lines and what it publishes"), ".");
      else w.append("Where to file in " + s + ": find your insurance department on ", link("https://content.naic.org/consumer/how-to-file-complaint", "the NAIC's complaint page"), ".");
    };
    var drawSummary = function () {
      var today = new Date().toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" });
      $("lb-out").textContent = buildSummary({ state: lbState.value, insurer: val("lb-insurer"), claim: val("lb-claim"), role: $("lb-role").value, dol: longDate($("lb-dol").value), reported: longDate($("lb-reported").value), delay: $("lb-p-delay").checked, noresp: $("lb-p-noresp").checked, low: $("lb-p-low").checked, deny: $("lb-p-deny").checked, offer: val("lb-offer"), mine: val("lb-mine"), details: val("lb-details"), ask: val("lb-ask"), name: val("lb-name"), contact: val("lb-contact") }, today);
      whereToFile();
    };
    var form = $("builder");
    form.addEventListener("input", drawSummary);
    form.addEventListener("change", drawSummary);
    drawSummary();
    var copyBtn = $("lb-copy");
    copyBtn.addEventListener("click", function () {
      var text = $("lb-out").textContent;
      var done = function (ok) { copyBtn.textContent = ok ? "Copied" : "Select the text below and copy it"; setTimeout(function () { copyBtn.textContent = "Copy summary"; }, 2600); };
      var fallback = function () { var r = document.createRange(); r.selectNodeContents($("lb-out")); var s = getSelection(); s.removeAllRanges(); s.addRange(r); done(false); };
      try { navigator.clipboard.writeText(text).then(function () { done(true); }, fallback); } catch (e) { fallback(); }
    });
  }
})();
