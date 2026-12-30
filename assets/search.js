/* The home page's insurer search. It matches what a person types against every insurer with a page: the name on
   the policy, the name people know it by, the spellings the state uses, and the insurers that sell through several
   companies. It forgives a slip of the keyboard and a missing space, and it also finds a state by name.
   Everything it searches arrived with the page. What is typed is not sent anywhere and is not counted.

   The matching is in InsurerSearch so it can be tested without a page. */
(function (root) {
  "use strict";
  /* Words that say nothing about which insurer is meant. */
  var STOP = { insurance: 1, company: 1, co: 1, inc: 1, incorporated: 1, corporation: 1, corp: 1, the: 1, of: 1, a: 1, and: 1, ins: 1, llc: 1 };
  /* Short forms people type. Each is turned into words that are in an insurer's name or its familiar name. */
  var ALIASES = [
    [/\bbcbs(?:tx)?\b/g, "blue cross blue shield"], [/\bblue ?cross\b/g, "blue cross"],
    [/\buhc\b/g, "unitedhealthcare"], [/\bunited health ?care\b/g, "unitedhealthcare"], [/\bunited health\b/g, "unitedhealthcare"],
    [/\btriple a\b/g, "aaa"], [/\bthe general\b/g, "permanent general"], [/\bmet life\b/g, "metlife"]
  ];
  function norm(text) {
    return String(text == null ? "" : text).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/&/g, " and ").replace(/['\u2019.]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  }
  function words(text) { return norm(text).split(" ").filter(function (w) { return w && !STOP[w]; }); }
  function query(text) {
    var s = norm(text);
    ALIASES.forEach(function (a) { s = s.replace(a[0], a[1]); });
    var w = s.split(" ").filter(function (x) { return x && !STOP[x]; });
    return { w: w, j: w.join("") };
  }
  /* How many single slips (a wrong letter, a missing one, an extra one, two swapped) turn `a` into `b`. Stops
     counting past `max` and returns max + 1. */
  function slips(a, b, max) {
    var n = a.length, m = b.length, i, j;
    if (Math.abs(n - m) > max) return max + 1;
    var prev2 = null, prev = [], cur;
    for (j = 0; j <= m; j += 1) prev[j] = j;
    for (i = 1; i <= n; i += 1) {
      cur = [i];
      var low = cur[0];
      for (j = 1; j <= m; j += 1) {
        var cost = a.charCodeAt(i - 1) === b.charCodeAt(j - 1) ? 0 : 1;
        var v = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
        if (prev2 && i > 1 && j > 1 && a.charCodeAt(i - 1) === b.charCodeAt(j - 2) && a.charCodeAt(i - 2) === b.charCodeAt(j - 1)) v = Math.min(v, prev2[j - 2] + 1);
        cur[j] = v;
        if (v < low) low = v;
      }
      if (low > max) return max + 1;
      prev2 = prev; prev = cur;
    }
    return prev[m];
  }
  /* How well one typed word fits one word of a name: 3 the same, 2.5 its beginning, 1.5 the same but for a slip
     or two, 1.2 its beginning but for a slip, 0 no fit. Short words must fit exactly: a slip in "aaa" is another word. */
  function fit(q, w) {
    if (w === q) return 3;
    if (q.length >= 2 && w.lastIndexOf(q, 0) === 0) return 2.5;
    var allow = q.length >= 9 ? 2 : q.length >= 4 ? 1 : 0;
    if (!allow) return 0;
    if (slips(q, w, allow) <= allow) return 1.5;
    if (q.length >= 5 && w.length > q.length && slips(q, w.slice(0, q.length), 1) <= 1) return 1.2;
    return 0;
  }
  /* One thing the search can find. `names` are every name it goes by, the main one first; `place` is its state and
     line of insurance, which narrow a search but cannot carry one alone. */
  function entry(kind, names, place, rest) {
    var seen = {}, w = [], first = {};
    names.forEach(function (name) {
      var ws = words(name);
      if (ws.length) first[ws[0]] = 1;
      ws.forEach(function (x) { if (!seen[x]) { seen[x] = 1; w.push(x); } });
    });
    var e = { kind: kind, w: w, first: first, j: names.map(function (n) { return words(n).join(""); }), x: words(place || "") };
    Object.keys(rest).forEach(function (k) { e[k] = rest[k]; });
    return e;
  }
  /* How well an entry fits everything typed. Every typed word has to fit: a name word, or the state or line. A typed
     name with a missing or extra space ("statefarm", "all state") fits through the name with its spaces taken out. */
  function score(e, q) {
    var total = 0, named = 0, i, k, best, s;
    for (i = 0; i < q.w.length; i += 1) {
      best = 0;
      for (k = 0; k < e.w.length; k += 1) {
        s = fit(q.w[i], e.w[k]);
        if (s && i === 0 && e.first[e.w[k]]) s += 0.5;
        if (s > best) best = s;
      }
      if (best) named += 1;
      else for (k = 0; k < e.x.length; k += 1) if (e.x[k] === q.w[i] || (q.w[i].length >= 3 && e.x[k].lastIndexOf(q.w[i], 0) === 0)) best = 0.6;
      if (!best) { total = 0; named = 0; break; }
      total += best;
    }
    if (total && !named) total = 0;                       /* "texas auto" alone names no insurer */
    if (!total && q.j.length >= 4) {
      for (k = 0; k < e.j.length; k += 1) {
        var at = e.j[k].indexOf(q.j);
        if (at === 0) total = Math.max(total, 2.4 * q.w.length); else if (at > 0) total = Math.max(total, 1.4 * q.w.length);
      }
    }
    return total;
  }
  var ORDER = { family: 0, company: 1, state: 2 };
  /* The entries that fit, best first: by fit, then an insurer's companies together before any one of them, then by
     how many complaints stand behind the entry. Returns { top: the first `limit`, total }. */
  function find(index, text, limit) {
    var q = query(text), hits = [];
    if (!q.w.length || q.j.length < 2) return { top: [], total: 0 };
    index.forEach(function (e) { var s = score(e, q); if (s > 0) hits.push([s, e]); });
    hits.sort(function (a, b) { return b[0] - a[0] || ORDER[a[1].kind] - ORDER[b[1].kind] || (b[1].n || 0) - (a[1].n || 0) || (a[1].label < b[1].label ? -1 : 1); });
    return { top: hits.slice(0, limit || 8).map(function (h) { return h[1]; }), total: hits.length };
  }
  /* Everything the page's data lets a person find. `places` is [[state name, address]] for the states with a page. */
  function build(D, places) {
    var index = [];
    D.states.forEach(function (s) {
      (s.families || []).forEach(function (f) {
        index.push(entry("family", [f[0]], s.name, { label: f[0], n: f[3], state: s, count: f[2], path: s.slug + "/" + f[1] + "/" }));
      });
      s.lines.forEach(function (l) {
        l.companies.forEach(function (c) {
          index.push(entry("company", [c[0]].concat(c[5] ? [c[5]] : [], c[7] || []), s.name + " " + l.name,
            { label: c[5] ? c[0] + " (" + c[5] + ")" : c[0], n: c[2], state: s, line: l, co: c, path: s.slug + "/" + l.slug + "/" + c[1] + "/" }));
        });
      });
    });
    (places || []).forEach(function (p) { index.push(entry("state", [p[0]], "", { label: p[0], path: p[1], n: 0, state: { name: p[0] } })); });
    return index;
  }
  /* The companies an insurer sells through in one state, as the entries of the index, the most complained-about first.
     `family` is the insurer's own entry. A company that has a page for two types of insurance is there twice. */
  function members(index, family) {
    var slug = family.path.split("/")[1];
    return index.filter(function (e) { return e.kind === "company" && e.state === family.state && e.co[8] && e.co[8][1] === slug; })
      .sort(function (a, b) { return b.n - a.n || (a.label < b.label ? -1 : 1); });
  }
  root.InsurerSearch = { norm: norm, words: words, query: query, slips: slips, fit: fit, score: score, find: find, build: build, members: members };

  /* ---- the page ---- */
  var doc = root.document, dataEl = doc && doc.getElementById("lookup-data"), box = doc && doc.getElementById("q");
  if (!dataEl || !box) return;
  var $ = function (id) { return doc.getElementById(id); };
  var D = JSON.parse(dataEl.textContent), list = $("q-list"), status = $("q-status"), result = $("result");
  function el(tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function fmt(n) { return Number(n).toLocaleString("en-US"); }
  function p0(x) { return Math.floor(x + 0.5) + "%"; }
  function usd(x) { return "$" + Math.floor(x + 0.5).toLocaleString("en-US"); }
  function count(name, params) { if (typeof root.coCount === "function") root.coCount(name, params); }
  function meter(value, label, tipText, ref) {
    var m = el("span", "meter"), t = el("span", "track"), f = el("span", "fill");
    m.tabIndex = 0; m.setAttribute("role", "img"); m.setAttribute("aria-label", label); m.dataset.tip = tipText;
    f.style.width = Math.max(0, Math.min(100, value)) + "%"; t.appendChild(f);
    if (ref != null) { var r = el("span", "ref"); r.style.left = ref + "%"; t.appendChild(r); }
    m.appendChild(t); return m;
  }
  var index = null, shown = [], active = -1, missed = false;
  function ready() {
    if (index) return index;
    var places = [].map.call(doc.querySelectorAll("#go-state option"), function (o) { return [o.textContent, o.value]; })
      .filter(function (p) { return p[1]; });
    index = build(D, places);
    return index;
  }
  function close() { list.hidden = true; box.setAttribute("aria-expanded", "false"); box.removeAttribute("aria-activedescendant"); active = -1; }
  function mark(i) {
    active = i;
    [].forEach.call(list.children, function (li, k) { li.setAttribute("aria-selected", k === i ? "true" : "false"); });
    if (i >= 0 && list.children[i]) { box.setAttribute("aria-activedescendant", list.children[i].id); list.children[i].scrollIntoView({ block: "nearest" }); }
    else box.removeAttribute("aria-activedescendant");
  }
  function under(e) {
    if (e.kind === "family") return "All " + e.count + " " + e.label + " companies together · " + e.state.name + " · " + fmt(e.n) + " complaints";
    if (e.kind === "state") return "Where to file, the phone line and what the state publishes";
    return "One company · " + e.state.name + " · " + e.line.name + " · " + fmt(e.n) + " complaints";
  }
  function search() {
    var text = box.value, found = find(ready(), text, 8);
    shown = found.top; list.textContent = "";
    if (norm(text).length < 2) { close(); status.textContent = ""; return; }
    if (!shown.length) { close(); status.textContent = "No insurer by that name."; nothing(text); return; }
    shown.forEach(function (e, i) {
      var li = el("li"); li.id = "q-o-" + i; li.setAttribute("role", "option"); li.setAttribute("aria-selected", "false");
      li.appendChild(el("span", "q-name", e.label)); li.appendChild(el("span", "q-under", under(e)));
      li.addEventListener("mousedown", function (ev) { ev.preventDefault(); });      /* keep the box in focus until the click lands */
      li.addEventListener("click", function () { choose(i); });
      list.appendChild(li);
    });
    /* an insurer and several of its companies in one list: say how to tell which one is yours */
    if (shown.some(function (e) { return e.kind === "family"; }) && shown.filter(function (e) { return e.kind === "company"; }).length > 1) {
      var tell = el("li", "q-note", "Several companies use this name. " + D.exact + " Not sure? Choose the line that says all companies together.");
      tell.setAttribute("role", "presentation"); list.appendChild(tell);
    }
    list.hidden = false; box.setAttribute("aria-expanded", "true"); mark(-1);
    status.textContent = found.total === 1 ? "1 match." : (found.total > 8 ? "The first 8 of " + found.total + " matches. Type more to narrow them." : found.total + " matches.");
    if (result.dataset.kind === "none") { result.hidden = true; result.dataset.kind = ""; }
  }
  function go(path) { if (!D.preview) root.location.href = path; }
  function choose(i) {
    var e = shown[i]; if (!e) return;
    close();
    status.textContent = "";
    if (e.kind === "company") { box.value = e.label; show(e); count("lookup", { state: e.state.name, line: e.line.name }); }
    else if (e.kind === "family") { box.value = e.label; family(e); count("lookup", { state: e.state.name, line: e.kind }); }
    else { count("lookup", { state: e.state.name, line: e.kind }); go(e.path); }
  }
  function button(text, href, solid) { var a = el("a", "btn" + (solid ? " solid" : ""), text); a.href = href; return a; }
  function writer(name, state) { return "file-a-complaint/#c=" + encodeURIComponent(name).replace(/%20/g, "+") + (state ? "&s=" + encodeURIComponent(state).replace(/%20/g, "+") : ""); }
  /* One insurer's figures, in the card under the box. */
  function show(e) {
    var s = e.state, l = e.line, c = e.co, n = c[2], prim = s.metrics[0][0], v = c[3][prim] / n * 100;
    result.hidden = false; result.dataset.kind = "company";
    $("r-kicker").textContent = s.name + " · " + l.name + " · complaints closed " + s.from + " to " + s.to;
    $("r-name").textContent = e.label;
    var lead = $("r-lead"); lead.textContent = "";
    lead.append(fmt(n) + " complaints named this company" + (c[5] ? ", whose policies are sold as " + c[5] : "") + ". ", el("b", null, p0(v)),
      " " + s.phrase + ". For all " + l.adj + " insurers in " + s.name + " the figure is " + p0(l.avg[prim]) + "."
      + (c[4] ? " Where money came back, the typical recovery was " + usd(c[4]) + "." : "")
      + (n < D.small ? " Small sample: each complaint moves this figure by about " + Math.floor(100 / n + 0.5) + " points." : ""));
    /* which insurer the company belongs to, and how to be sure it is the right one */
    var fam = $("r-fam"); fam.textContent = "";
    if (c[8]) {
      var all = el("a", null, "See all " + c[8][2] + " " + c[8][0] + " companies together"); all.href = s.slug + "/" + c[8][1] + "/";
      fam.append("One of " + c[8][2] + " " + c[8][0] + " companies in " + s.name + ". ", D.preview ? "" : all, D.preview ? "" : ". ");
    }
    fam.append(D.exact);
    var meters = $("r-meters"); meters.textContent = "";
    s.metrics.forEach(function (m) {
      var val = c[3][m[0]] / n * 100, r = el("div", "mrow");
      r.appendChild(el("div", "mname", m[1]));
      var b = el("div"); b.appendChild(meter(val, m[1] + ": " + p0(val), fmt(c[3][m[0]]) + " of " + fmt(n) + " complaints · " + s.name + " average " + p0(l.avg[m[0]]), l.avg[m[0]]));
      r.appendChild(b); r.appendChild(el("div", "mval", p0(val))); meters.appendChild(r);
    });
    var note = $("r-note"); note.textContent = "";
    note.append(el("span", "key"), "Dashed line: all " + l.adj + " insurers in " + s.name + ".");
    /* by problem: the three a person most often comes with, where this company has enough complaints for a share */
    var probs = $("r-probs"); probs.textContent = "";
    var rows = (l.probs || []).map(function (p, i) { return [p, (c[6] || [])[i]]; }).filter(function (x) { return x[1]; });
    if (rows.length) {
      probs.appendChild(el("p", "r-by", "It depends on the problem:"));
      var ul = el("ul", "r-list");
      rows.forEach(function (x) {
        var li = el("li"); li.append(el("b", null, p0(x[1][1] / x[1][0] * 100)), " of " + fmt(x[1][0]) + " complaints about " + x[0][2]); ul.appendChild(li);
      });
      probs.appendChild(ul);
    }
    var more = $("r-more"); more.textContent = "";
    if (!D.preview) {
      more.appendChild(button("See complaints like yours", e.path + "#like", true));
      more.appendChild(button("Write my complaint summary", writer(c[0], s.name), false));
    }
  }
  /* An insurer that sells through several companies: which companies those are in this state, each with its count
     and leading share, so a person can pick the one their policy names, or open all of them together. */
  function family(e) {
    var s = e.state, prim = s.metrics[0][0], cos = members(ready(), e);
    result.hidden = false; result.dataset.kind = "family";
    $("r-kicker").textContent = s.name + " · complaints closed " + s.from + " to " + s.to;
    $("r-name").textContent = e.label + " in " + s.name;
    $("r-lead").textContent = e.label + " sells insurance in " + s.name + " through " + e.count + " companies, and the state files each complaint under the company that wrote the policy. " + D.exact;
    $("r-meters").textContent = ""; $("r-note").textContent = ""; $("r-fam").textContent = "";
    var probs = $("r-probs"); probs.textContent = "";
    probs.appendChild(el("p", "r-by", "The " + e.label + " companies in " + s.name + " with a page here. Choose yours:"));
    var ul = el("ul", "r-list r-cos");
    cos.slice(0, 8).forEach(function (x) {
      var li = el("li"), b = el("button", "linkish", x.co[0]);
      b.type = "button";
      b.addEventListener("click", function () { box.value = x.label; show(x); });
      li.append(b, el("span", "r-of", x.line.name + " · " + fmt(x.n) + " complaints · " + p0(x.co[3][prim] / x.n * 100)));
      ul.appendChild(li);
    });
    probs.appendChild(ul);
    var named = {}, own = 0;
    cos.forEach(function (x) { if (!named[x.co[0]]) { named[x.co[0]] = 1; own += 1; } });
    var rest = e.count - own;      /* companies of this insurer with too few complaints for a page of their own */
    probs.appendChild(el("p", "note", (cos.length > 8 ? "The " + (cos.length - 8) + " smaller ones are on the page for all of them. " : "")
      + (rest > 0 ? "The other " + rest + (rest === 1 ? " has" : " have") + " too few complaints for a page of " + (rest === 1 ? "its" : "their")
         + " own. The page for all " + e.count + " counts every one. " : "")
      + "The percentage is the share of a company's complaints that " + s.phrase + "."));
    var more = $("r-more"); more.textContent = "";
    if (!D.preview) more.appendChild(button("See all " + e.count + " " + e.label + " companies together", e.path, true));
  }
  /* Nothing fits: say why that happens, and give the two things that work for any insurer. */
  function nothing(text) {
    result.hidden = false; result.dataset.kind = "none"; missed = true;
    $("r-kicker").textContent = "No match";
    $("r-name").textContent = "No insurer by that name has a page here";
    var lead = $("r-lead"); lead.textContent = D.none;
    $("r-meters").textContent = ""; $("r-note").textContent = ""; $("r-fam").textContent = "";
    var probs = $("r-probs"); probs.textContent = "";
    probs.appendChild(el("p", "r-by", "For all insurers, the share of complaints that:"));
    var ul = el("ul", "r-list");
    D.states.forEach(function (s) {
      var li = el("li"); li.append(el("b", null, s.name), ", " + s.phrase + ": ");
      s.lines.forEach(function (l, i) {
        var words = l.adj + " " + p0(l.avg[s.metrics[0][0]]), a = el("a", null, words); a.href = s.slug + "/" + l.slug + "/";
        li.append(i ? ", " : "", D.preview ? words : a);
      });
      li.append(".");
      ul.appendChild(li);
    });
    probs.appendChild(ul);
    if (D.states.length > 1) probs.appendChild(el("p", "note", D.apart));
    var more = $("r-more"); more.textContent = "";
    if (!D.preview) {
      more.appendChild(button("Write my complaint summary", writer(text.trim().slice(0, 120), ""), true));
      more.appendChild(button("Find my state", "#states", false));
    }
  }
  box.addEventListener("input", search);
  box.addEventListener("focus", function () { ready(); if (box.value && shown.length && result.hidden) search(); });
  box.addEventListener("keydown", function (ev) {
    if (ev.key === "ArrowDown") { ev.preventDefault(); if (list.hidden) search(); else mark(Math.min(active + 1, shown.length - 1)); }
    else if (ev.key === "ArrowUp") { ev.preventDefault(); if (!list.hidden) mark(Math.max(active - 1, 0)); }
    else if (ev.key === "Enter") { if (!list.hidden && shown.length) { ev.preventDefault(); choose(active < 0 ? 0 : active); } }
    else if (ev.key === "Escape") { if (!list.hidden) { ev.preventDefault(); close(); } }
  });
  box.addEventListener("blur", function () {
    close();
    if (missed) { missed = false; count("lookup_none"); }      /* that a search found nothing, never what was typed */
  });
  [].forEach.call(doc.querySelectorAll("button.try"), function (b) {
    b.addEventListener("click", function () { box.value = b.textContent; box.focus(); search(); });
  });
  box.disabled = false;
  var wait = $("q-wait"); if (wait) wait.hidden = true;
})(typeof window !== "undefined" ? window : globalThis);
