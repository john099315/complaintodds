/* The complaint writer. It turns a person's answers into a short complaint summary they can copy, edit or print.
   Everything happens in the page. Nothing typed here is sent anywhere, and this page loads no visit counter and
   no advertising. A draft is kept on the device only if the person asks for that, and only until they clear it.

   The wording is in ComplaintWriter so it can be tested without a page. */
(function (root) {
  "use strict";
  var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  function day(text) {
    var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(text || "");
    if (!m) return null;
    var t = Date.UTC(+m[1], +m[2] - 1, +m[3]), d = new Date(t);
    return d.getUTCFullYear() === +m[1] && d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3] ? t : null;
  }
  /* "2026-03-05" -> "March 5, 2026". Anything else -> "". */
  function longDate(text) {
    var t = day(text);
    if (t == null) return "";
    var d = new Date(t);
    return MONTHS[d.getUTCMonth()] + " " + d.getUTCDate() + ", " + d.getUTCFullYear();
  }
  /* Whole days from one date to a later one, or null if either is not a date. */
  function daysBetween(from, to) {
    var a = day(from), b = day(to);
    return a == null || b == null ? null : Math.round((b - a) / 86400000);
  }
  /* A typed amount in cents, or null when it is not plainly a number of dollars. */
  function cents(text) {
    var m = /^\$?\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?\s*(?:dollars|usd)?$/i.exec(String(text == null ? "" : text).trim());
    if (!m) return null;
    return parseInt(m[1].replace(/,/g, ""), 10) * 100 + (m[2] ? parseInt((m[2] + "0").slice(0, 2), 10) : 0);
  }
  function dollars(c) {
    var whole = String(Math.floor(c / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, ","), rest = c % 100;
    return "$" + whole + (rest ? "." + (rest < 10 ? "0" : "") + rest : "");
  }
  /* "4500" -> "$4,500"; "$4500.5" -> "$4,500.50"; "about four thousand" stays as typed. */
  function money(text) {
    var c = cents(text);
    return c == null ? String(text == null ? "" : text).trim() : dollars(c);
  }
  var ROLE = {
    third: "I am not this company's customer. It insures the other driver, and my claim is against that policy.",
    family: "I am filing for a family member, who is the claimant.",
    own: "I am this company's policyholder."
  };
  /* The summary. `f` holds the answers; dates are "yyyy-mm-dd". `today` is the day it is written. */
  function buildSummary(f, today) {
    var co = f.insurer || "[insurance company]", L = [], any = false;
    L.push("COMPLAINT SUMMARY", "");
    L.push("Insurance company: " + co);
    L.push("Claim number: " + (f.claim || "[claim number]"));
    if (longDate(f.dol)) L.push("Date of loss or service: " + longDate(f.dol));
    if (longDate(f.reported)) L.push("Date I reported the claim: " + longDate(f.reported));       /* always, whatever went wrong */
    if (f.about) L.push("What the claim is about: " + f.about);
    L.push(ROLE[f.role] || ROLE.own);
    L.push("", "WHAT HAPPENED");
    if (f.delay) {
      any = true;
      var n = daysBetween(f.reported, today);
      L.push("As of " + longDate(today) + (n != null && n > 0 ? ", " + n + (n === 1 ? " day" : " days") + " after I reported the claim," : "")
        + " the company has not resolved it.");
    }
    if (f.noresp) { any = true; L.push("The company has not returned my calls or messages."); }
    if (f.low) {
      any = true;
      var offer = cents(f.offer), mine = cents(f.mine);
      L.push("The company's offer is lower than my documented loss." + (f.offer ? " Its offer: " + money(f.offer) + "." : "")
        + (f.mine ? " My documented amount: " + money(f.mine) + "." : "")
        + (offer != null && mine != null && mine > offer ? " The difference is " + dollars(mine - offer) + "." : ""));
    }
    if (f.deny) { any = true; L.push("The company denied the claim. I disagree with the reason it gave."); }
    if (f.details) L.push(f.details);
    if (!any && !f.details) L.push("[Say what went wrong, with dates.]");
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
  }
  var GENERAL = [
    "The claim number and the company's full name, from the adjuster's letter or the first page of your policy.",
    "The dates: when you reported the claim, each time you asked for an answer, and what you were told.",
    "Copies of the letters, emails, estimates or receipts that show what happened."
  ];
  /* What to have ready, from the problems ticked. `T` maps a problem to [its name, the points for it]. */
  function checklist(f, T) {
    var picks = [], out = [], seen = {}, number = false;
    if (f.delay) picks.push("claim-delay");
    if (f.noresp) picks.push("claim-handling");
    if (f.low) picks.push("lowball-offer");
    if (f.deny) picks.push("claim-denied");
    if (f.topic && picks.indexOf(f.topic) < 0) picks.push(f.topic);
    picks.forEach(function (t) {
      ((T[t] || [])[1] || []).forEach(function (tip) {
        var first = tip.lastIndexOf("The claim number and", 0) === 0;      /* each list opens with the claim number: once is enough */
        if (seen[tip] || (first && number)) return;
        seen[tip] = 1; number = number || first; out.push(tip);
      });
    });
    if (!out.length) out = GENERAL.slice();
    if (f.role === "third") out.push("The name of the person the company insures, and that person's policy or claim number if you have it.");
    return out.slice(0, 9);
  }
  /* The answers an address carries after its "#" (or, in older links, after "?"): c company, s state, p problem, r who is filing. */
  function fromAddress(hash, search) {
    var out = {};
    [search, hash].forEach(function (part) {
      String(part || "").replace(/^[#?]/, "").split("&").forEach(function (pair) {
        var i = pair.indexOf("="), k = i < 0 ? pair : pair.slice(0, i), v = i < 0 ? "" : pair.slice(i + 1);
        if (!/^[cspr]$/.test(k)) return;
        try { out[k] = decodeURIComponent(v.replace(/\+/g, " ")).slice(0, 120); } catch (e) { /* a broken escape: leave that answer out */ }
      });
    });
    return out;
  }
  var TICK = { "claim-delay": "lb-p-delay", "claim-denied": "lb-p-deny", "lowball-offer": "lb-p-low" };
  /* The gaps the summary marks with square brackets, and what to call each one. */
  var BLANKS = [["[insurance company]", "the insurance company"], ["[claim number]", "the claim number"],
                ["[Say what went wrong, with dates.]", "what went wrong"], ["[Say what would resolve this.]", "what you want the company to do"],
                ["[your name]", "your name"]];
  function blanks(text) {
    return BLANKS.filter(function (b) { return String(text).indexOf(b[0]) >= 0; }).map(function (b) { return b[1]; });
  }
  root.ComplaintWriter = { longDate: longDate, daysBetween: daysBetween, money: money, cents: cents, buildSummary: buildSummary,
                           checklist: checklist, fromAddress: fromAddress, blanks: blanks, TICK: TICK };

  /* ---- the page ---- */
  var doc = root.document;
  if (!doc || !doc.getElementById("lb-out")) return;
  var $ = function (id) { return doc.getElementById(id); };
  function el(tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function json(id, otherwise) { try { return JSON.parse($(id).textContent); } catch (e) { return otherwise; } }
  var STATES = json("lb-states", []), DEPTS = json("lb-depts", {}), TOPICS = json("lb-topics", {});
  var FIELDS = ["lb-state", "lb-insurer", "lb-claim", "lb-role", "lb-dol", "lb-reported", "lb-p-delay", "lb-p-noresp", "lb-p-low", "lb-p-deny",
                "lb-offer", "lb-mine", "lb-details", "lb-ask", "lb-name", "lb-contact"];
  var KEY = "co-draft", lbState = $("lb-state"), out = $("lb-out"), keep = $("lb-keep"), topic = "", edited = false;
  STATES.forEach(function (s) { var o = el("option", null, s); o.value = s; lbState.appendChild(o); });
  lbState.value = "Texas";
  function get(id) { var e = $(id); return e.type === "checkbox" ? e.checked : e.value; }
  function set(id, v) { var e = $(id); if (e.type === "checkbox") e.checked = !!v; else e.value = v == null ? "" : String(v); }
  function stored() { try { return JSON.parse(root.localStorage.getItem(KEY) || "null"); } catch (e) { return null; } }
  function forget() { try { root.localStorage.removeItem(KEY); } catch (e) { /* storage is off: nothing was kept */ } }
  function save() {
    if (!keep.checked) return;
    var d = { v: 1, fields: {}, topic: topic, edited: edited, text: edited ? out.value : "" };
    FIELDS.forEach(function (id) { d.fields[id] = get(id); });
    try { root.localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { keep.checked = false; say("This browser would not keep the draft."); }
  }
  function open(d) {
    FIELDS.forEach(function (id) { if (d.fields && id in d.fields) set(id, d.fields[id]); });
    if (STATES.indexOf(lbState.value) < 0) lbState.value = "Texas";
    topic = typeof d.topic === "string" && TOPICS[d.topic] ? d.topic : "";
    edited = !!d.edited && typeof d.text === "string";
    if (edited) out.value = d.text;
    keep.checked = true;
  }
  function say(text) { $("lb-status").textContent = ""; root.setTimeout(function () { $("lb-status").textContent = text; }, 30); }
  function answers() {
    return { state: lbState.value, insurer: get("lb-insurer").trim(), claim: get("lb-claim").trim(), role: get("lb-role"), dol: get("lb-dol"),
             reported: get("lb-reported"), delay: get("lb-p-delay"), noresp: get("lb-p-noresp"), low: get("lb-p-low"), deny: get("lb-p-deny"),
             offer: get("lb-offer").trim(), mine: get("lb-mine").trim(), details: get("lb-details").trim(), ask: get("lb-ask").trim(),
             name: get("lb-name").trim(), contact: get("lb-contact").trim(), topic: topic,
             about: topic && !TICK[topic] && TOPICS[topic] ? TOPICS[topic][0] : "" };
  }
  function today() { var t = new Date(); return t.getFullYear() + "-" + (t.getMonth() < 9 ? "0" : "") + (t.getMonth() + 1) + "-" + (t.getDate() < 10 ? "0" : "") + t.getDate(); }
  function whereToFile() {
    var s = lbState.value, w = $("lb-where"); w.textContent = "";
    var link = function (href, text) { var a = el("a", null, text); a.href = href; return a; };
    if (s === "Texas") w.append("Where to file in Texas: ", link("https://www.tdi.texas.gov/tips/ways-we-can-help.html", "the Texas Department of Insurance complaint page"), ".");
    else if (s === "Connecticut") w.append("Where to file in Connecticut: email the Insurance Department's Consumer Affairs Division at insurance@ct.gov or call 800-203-3447. Its site is ", link("https://portal.ct.gov/cid", "portal.ct.gov/cid"), ".");
    else if (DEPTS[s]) w.append("Where to file in " + DEPTS[s][3] + ": ", link(DEPTS[s][1], "the " + DEPTS[s][0]), ". ", link(DEPTS[s][2], "Its phone lines and what it publishes"), ".");
    else w.append("Where to file in " + s + ": find your insurance department on ", link("https://content.naic.org/consumer/how-to-file-complaint", "the NAIC's complaint page"), ".");
  }
  function draw() {
    var f = answers();
    if (!edited) out.value = buildSummary(f, today());
    $("lb-edited").hidden = !edited;
    var left = blanks(out.value);
    $("lb-blanks").textContent = left.length ? "Still to fill in: " + left.join(", ") + "." : "";
    [].forEach.call(doc.querySelectorAll(".when-low"), function (box) { box.hidden = !f.low; });           /* the two amounts, only for a low offer */
    [].forEach.call(doc.querySelectorAll("section[data-state]"), function (sec) { sec.hidden = sec.getAttribute("data-state") !== f.state; });
    $("lb-count").textContent = out.value.length.toLocaleString("en-US") + " characters. You can change the wording in the box before you copy it.";
    var have = $("lb-have"); have.textContent = "";
    checklist(f, TOPICS).forEach(function (tip) { have.appendChild(el("li", null, tip)); });
    whereToFile();
  }
  /* What the address and the claim deadline check hand over. A draft kept on this device comes back first, unless the
     address names another insurer: then the page starts fresh and offers the draft. */
  var asked = fromAddress(root.location.hash, root.location.search), draft = stored(), offered = false, opened = false;
  if (draft && draft.fields && (!asked.c || asked.c === draft.fields["lb-insurer"])) { open(draft); opened = true; }
  else {
    if (draft && draft.fields) offered = true;
    if (asked.c) set("lb-insurer", asked.c);
    if (asked.s && STATES.indexOf(asked.s) >= 0) lbState.value = asked.s;
    if (asked.r && ROLE[asked.r]) set("lb-role", asked.r);
    if (asked.p && TOPICS[asked.p]) { topic = asked.p; if (TICK[topic]) set(TICK[topic], true); }
  }
  try {      /* dates handed over by the claim deadline check: read once from this tab's own storage, then removed */
    var kept = JSON.parse(root.sessionStorage.getItem("co-claim-dates") || "null");
    root.sessionStorage.removeItem("co-claim-dates");
    if (kept && Array.isArray(kept.lines) && !get("lb-details")) {
      set("lb-details", kept.lines.filter(function (x) { return typeof x === "string"; }).slice(0, 8).join(" ").slice(0, 900));
    }
  } catch (e) { /* storage is off or empty: start blank */ }
  if (offered) {
    var note = $("lb-found"); note.hidden = false;
    $("lb-found-what").textContent = draft.fields["lb-insurer"] ? "about " + String(draft.fields["lb-insurer"]).slice(0, 80) : "";
    $("lb-found-open").addEventListener("click", function () { open(draft); note.hidden = true; draw(); });
    $("lb-found-drop").addEventListener("click", function () { forget(); note.hidden = true; say("The saved draft was deleted."); });
  }
  var form = $("builder");
  function changed(ev) {
    if (ev.target === out) { edited = true; }
    if (ev.target === keep) {
      if (keep.checked) say("Draft kept on this device.");
      else { forget(); say("Nothing is kept on this device now."); }
    }
    draw(); save();
  }
  form.addEventListener("input", changed);
  form.addEventListener("change", changed);
  $("lb-rebuild").addEventListener("click", function () { edited = false; draw(); save(); say("Summary rebuilt from your answers."); });
  $("lb-clear").addEventListener("click", function () {
    FIELDS.forEach(function (id) { set(id, id === "lb-state" ? "Texas" : id === "lb-role" ? "own" : ""); });
    topic = ""; edited = false; keep.checked = false; forget(); draw(); say("Everything was cleared.");
  });
  var copyBtn = $("lb-copy");
  copyBtn.addEventListener("click", function () {
    var done = function (ok) {
      copyBtn.textContent = ok ? "Copied" : "Select the text and copy it";
      var left = blanks(out.value);
      say(ok ? "Summary copied." + (left.length ? " Still blank in it: " + left.join(", ") + "." : "")
             : "Copying did not work. Select the text in the box and copy it.");
      root.setTimeout(function () { copyBtn.textContent = "Copy summary"; }, 2600);
    };
    var fallback = function () { out.focus(); out.select(); done(false); };
    try { root.navigator.clipboard.writeText(out.value).then(function () { done(true); }, fallback); } catch (e) { fallback(); }
  });
  /* Printing: a textarea prints only what shows in its box, so the summary is copied onto a plain sheet first. */
  function sheet() { $("lb-paper").textContent = out.value; }
  root.addEventListener("beforeprint", sheet);
  $("lb-print").addEventListener("click", function () { sheet(); root.print(); });
  draw();
  if (opened) say("Your saved draft was opened.");
})(typeof window !== "undefined" ? window : globalThis);
