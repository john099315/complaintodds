/* "Complaints like yours" on an insurer's page. Two questions: what happened, and who filed (or which coverage).
   The page carries the counts for this company and for every insurer of the line, by each answer and by the two
   together. This script picks the matching counts and shows the shares. Nothing is fetched and nothing is sent:
   the answers stay in the page, and go on to the complaint writer after the "#" of its address, which no server sees.

   The company's figure for the complaints that match is the largest thing on the page. Every insurer together,
   and the company's figure for all its complaints, sit under it as context.

   The picking is in ComplaintsLike.pick() and the wording in ComplaintsLike.view(), so both can be tested without a page. */
(function (root) {
  "use strict";
  function fmt(n) { return Number(n).toLocaleString("en-US"); }
  function p0(x) { return Math.floor(x + 0.5) + "%"; }
  function count(n) { return fmt(n) + (n === 1 ? " complaint" : " complaints"); }
  /* What a small sample means, in the plainest true terms: how far one complaint moves the share. "" when not small. */
  function few(D, n) { return n < D.small ? "Small sample: each complaint moves this figure by about " + Math.floor(100 / n + 0.5) + " points." : ""; }

  /* What to show for one pair of answers. `topic` and `seg` are "" for no answer.
     Returns { title, lead, phrase, own: side, all: side, ownWider, allWider, overall, parts: [[label, share]] or null,
     partsOf: "own" or "all" }, where a side is { n, enough, share, count }. A side with fewer than D.min complaints
     gets no share. ownWider and allWider are the same problem without the second answer, given only when both
     answers were chosen, the pair has too few complaints, and the problem alone has enough. overall is the company's
     leading share for all its complaints, given once an answer is chosen, so the chosen figure has its context. */
  function pick(D, topic, seg) {
    var lead = (topic && D.lead[topic]) || D.prim, at = 1 + D.keys.indexOf(lead);
    function side(name, group) {
      var c = (D[name][group] || {})[topic] || null, n = c ? c[0] : 0;
      return { n: n, enough: n >= D.min, count: c ? c[at] : 0, share: n ? c[at] / n * 100 : 0, cell: c };
    }
    var own = side("own", seg), all = side("all", seg);
    /* Both answers given and too few complaints match: the same problem from everyone who filed, where that is enough. */
    var ownWider = topic && seg && !own.enough ? side("own", "") : null, allWider = topic && seg && !all.enough ? side("all", "") : null;
    if (ownWider && !ownWider.enough) ownWider = null;
    if (allWider && !allWider.enough) allWider = null;
    var label = "", i;
    for (i = 0; i < D.topics.length; i += 1) if (D.topics[i][0] === topic) label = D.topics[i][1];
    var title = label ? label : "Every complaint against this company";
    if (seg) title += " · " + seg;
    var parts = null, from = own.enough ? own : all.enough ? all : null;
    if (from && lead === D.prim && D.parts.length) {
      parts = D.parts.map(function (k) { return [D.labels[k], from.cell[1 + D.keys.indexOf(k)] / from.n * 100]; });
    }
    var whole = (D.own[""] || {})[""] || null, wn = whole ? whole[0] : 0, wat = 1 + D.keys.indexOf(D.prim);
    var overall = topic || seg ? { n: wn, enough: wn >= D.min, count: whole ? whole[wat] : 0, share: wn ? whole[wat] / wn * 100 : 0 } : null;
    return { title: title, lead: lead, phrase: lead === D.prim ? D.phrase : (D.phrases[lead] || D.phrase),
             own: own, all: all, ownWider: ownWider, allWider: allWider, overall: overall, parts: parts, partsOf: from === own ? "own" : "all" };
  }

  /* What the card says for one pair of answers, in words, so it can be tested without a page:
     { title, why, big, said, few, bar: { share, label, tip, ref } or null, rows: [{ name, share, text }], parts }.
     `big` is the company's own share: for these answers, or, when too few complaints match both, for the problem
     alone. With neither, there is no large figure, and `why` says so. The rows under it are context: every insurer
     for the same kind of complaint, and this company's figure for all its complaints. */
  function view(D, topic, seg) {
    var v = pick(D, topic, seg), chosen = topic || seg, like = chosen ? " like this" : "";
    var everyone = "All " + D.adj + " insurers in " + D.state, any = D.any.charAt(0).toLowerCase() + D.any.slice(1);
    var main = v.own.enough ? v.own : v.ownWider, wider = !!main && main !== v.own;
    var out = { title: v.title, why: "", big: main ? p0(main.share) : "", said: "", few: "", bar: null, rows: [], parts: "" };
    if (!v.own.enough) {
      out.why = (v.own.n ? "Only " + count(v.own.n) + like + " named this company. That is too few for a percentage."
                         : "No complaints" + like + " named this company in these records.")
        + (wider ? " The figure here is for the same problem from " + any + "." : "");
    }
    if (main) {
      out.said = "of the " + fmt(main.n) + " complaints" + (wider ? " about this" : like) + " against this company " + v.phrase + ".";
      out.few = few(D, main.n);
      out.bar = { share: main.share, label: "This company: " + p0(main.share), tip: fmt(main.count) + " of " + fmt(main.n) + " complaints",
                  ref: wider ? (v.allWider ? v.allWider.share : null) : (v.all.enough ? v.all.share : null) };
    }
    function row(name, side, text) {
      var small = side.enough ? few(D, side.n) : "";
      out.rows.push({ name: name, share: side.enough ? p0(side.share) : "", text: text + (small ? " " + small : "") });
    }
    row(everyone, v.all,
      v.all.enough ? "of " + fmt(v.all.n) + " complaints" + like + (main && !wider ? "." : " " + v.phrase + ".")
        : v.all.n ? "Only " + count(v.all.n) + like + " in the state's records. That is too few for a percentage."
        : "No complaints" + like + " in the state's records.");
    if (v.allWider) row(everyone + ", " + any, v.allWider, "of " + fmt(v.allWider.n) + " complaints about this" + (main ? "." : " " + v.phrase + "."));
    if (v.overall && v.overall.enough) {
      row("This company, every complaint", v.overall, "of " + fmt(v.overall.n) + " complaints" + (v.lead === D.prim ? "." : " " + D.phrase + "."));
    }
    if (v.parts) {
      out.parts = (v.partsOf === "own" ? "This company: " : everyone + ": ")
        + v.parts.map(function (x) { return x[0].toLowerCase() + " " + p0(x[1]); }).join(", ") + ". Some complaints had both.";
    }
    return out;
  }

  /* The complaint writer's address with the answers added after the company and the state. */
  function writerAddress(base, D, topic, seg) {
    var out = base.replace(/&(?:p|r)=[^&]*/g, ""), role = "", i;
    for (i = 0; i < D.segs.length; i += 1) if (D.segs[i][0] === seg) role = D.segs[i][2];
    if (topic) out += "&p=" + encodeURIComponent(topic);
    if (role) out += "&r=" + encodeURIComponent(role);
    return out;
  }

  root.ComplaintsLike = { pick: pick, view: view, writerAddress: writerAddress };

  /* ---- the page ---- */
  var doc = root.document, dataEl = doc && doc.getElementById("like-data");
  if (!dataEl) return;
  var D = JSON.parse(dataEl.textContent), what = doc.getElementById("like-what"), who = doc.getElementById("like-who"),
      out = doc.getElementById("like-out"), links = [doc.getElementById("act-write")];
  var bases = links.map(function (a) { return a ? a.getAttribute("href") : ""; });
  var counted = false;
  function el(tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function meter(value, label, tip, ref) {
    var m = el("span", "meter"), t = el("span", "track"), f = el("span", "fill");
    m.tabIndex = 0; m.setAttribute("role", "img"); m.setAttribute("aria-label", label); m.dataset.tip = tip;
    f.style.width = Math.max(0, Math.min(100, value)) + "%"; t.appendChild(f);
    if (ref != null) { var r = el("span", "ref"); r.style.left = ref + "%"; t.appendChild(r); }
    m.appendChild(t); return m;
  }
  function draw() {
    var topic = what.value, seg = who ? who.value : "", v = view(D, topic, seg);
    out.textContent = "";
    out.appendChild(el("h3", null, v.title)).id = "like-title";
    if (v.why) out.appendChild(el("p", "like-why", v.why));
    if (v.big) {
      var top = el("div", "like-top" + (v.few ? " few" : "")), fig = el("p", "fig like-big", v.big.slice(0, -1)), box = el("div", "like-main");
      fig.appendChild(el("small", null, "%"));                     /* the sign smaller than the figure, as on the home page */
      box.appendChild(el("p", "like-said", v.said));
      box.appendChild(meter(v.bar.share, v.bar.label, v.bar.tip, v.bar.ref));
      if (v.few) box.appendChild(el("p", "like-few", v.few));
      top.appendChild(fig); top.appendChild(box); out.appendChild(top);
    }
    var list = el("ul", "like-ctx");
    v.rows.forEach(function (r) {
      var li = el("li");
      li.appendChild(el("span", "like-name", r.name));
      if (r.share) li.appendChild(el("b", null, r.share));
      li.appendChild(el("span", "like-of", r.text));
      list.appendChild(li);
    });
    out.appendChild(list);
    if (v.parts) out.appendChild(el("p", "like-parts", v.parts));
    links.forEach(function (a, i) { if (a) a.setAttribute("href", writerAddress(bases[i], D, topic, seg)); });
  }
  function changed() {
    draw();
    if (!counted && typeof root.coCount === "function") { counted = true; root.coCount("like_yours"); }   /* that it was used, never what was picked */
  }
  what.disabled = false; what.addEventListener("change", changed);
  if (who) { who.disabled = false; who.addEventListener("change", changed); }
  root.addEventListener("pageshow", function () { draw(); });      /* a page restored by Back keeps its selects: show what they say */
})(typeof window !== "undefined" ? window : globalThis);
