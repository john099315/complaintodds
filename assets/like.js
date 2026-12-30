/* "Complaints like yours" on an insurer's page. Two questions: what happened, and who filed (or which coverage).
   The page carries the counts for this company and for every insurer of the line, by each answer and by the two
   together. This script picks the matching counts and shows the shares. Nothing is fetched and nothing is sent:
   the answers stay in the page, and go on to the complaint writer after the "#" of its address, which no server sees.

   The picking is in ComplaintsLike.pick() so it can be tested without a page. */
(function (root) {
  "use strict";
  function fmt(n) { return Number(n).toLocaleString("en-US"); }
  function p0(x) { return Math.floor(x + 0.5) + "%"; }

  /* What to show for one pair of answers. `topic` and `seg` are "" for no answer.
     Returns { title, lead, phrase, own: side, all: side, ownWider, allWider, parts: [[label, share]] or null,
     partsOf: "own" or "all" }, where a side is { n, enough, share, count }. A side with fewer than D.min complaints
     gets no share. ownWider and allWider are the same problem without the second answer, given only when both
     answers were chosen, the pair has too few complaints, and the problem alone has enough. */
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
    return { title: title, lead: lead, phrase: lead === D.prim ? D.phrase : (D.phrases[lead] || D.phrase),
             own: own, all: all, ownWider: ownWider, allWider: allWider, parts: parts, partsOf: from === own ? "own" : "all" };
  }

  /* The complaint writer's address with the answers added after the company and the state. */
  function writerAddress(base, D, topic, seg) {
    var out = base.replace(/&(?:p|r)=[^&]*/g, ""), role = "", i;
    for (i = 0; i < D.segs.length; i += 1) if (D.segs[i][0] === seg) role = D.segs[i][2];
    if (topic) out += "&p=" + encodeURIComponent(topic);
    if (role) out += "&r=" + encodeURIComponent(role);
    return out;
  }

  root.ComplaintsLike = { pick: pick, writerAddress: writerAddress };

  /* ---- the page ---- */
  var doc = root.document, dataEl = doc && doc.getElementById("like-data");
  if (!dataEl) return;
  var D = JSON.parse(dataEl.textContent), what = doc.getElementById("like-what"), who = doc.getElementById("like-who"),
      out = doc.getElementById("like-out"), links = [doc.getElementById("act-write")];
  var bases = links.map(function (a) { return a ? a.getAttribute("href") : ""; });
  var everyone = "All " + D.adj + " insurers in " + D.state, counted = false;
  function el(tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function meter(value, label, tip, ref) {
    var m = el("span", "meter"), t = el("span", "track"), f = el("span", "fill");
    m.tabIndex = 0; m.setAttribute("role", "img"); m.setAttribute("aria-label", label); m.dataset.tip = tip;
    f.style.width = Math.max(0, Math.min(100, value)) + "%"; t.appendChild(f);
    if (ref != null) { var r = el("span", "ref"); r.style.left = ref + "%"; t.appendChild(r); }
    m.appendChild(t); return m;
  }
  function row(name, side, said, ref) {
    var r = el("div", "like-row" + (side.enough ? "" : " few"));
    r.appendChild(el("div", "like-name", name));
    if (side.enough) {
      var box = el("div");
      box.appendChild(meter(side.share, name + ": " + p0(side.share), fmt(side.count) + " of " + fmt(side.n) + " complaints", ref));
      r.appendChild(box);
      r.appendChild(el("div", "like-val", p0(side.share)));
    }
    r.appendChild(el("div", "like-said", said + (side.enough && side.n < D.small
      ? " Small sample: each complaint moves this figure by about " + Math.floor(100 / side.n + 0.5) + " points." : "")));
    return r;
  }
  function draw() {
    var topic = what.value, seg = who ? who.value : "", v = pick(D, topic, seg), like = topic || seg ? " like this" : "";
    out.textContent = "";
    out.appendChild(el("h3", null, v.title)).id = "like-title";
    out.appendChild(row("This company", v.own,
      v.own.enough ? "of " + fmt(v.own.n) + " complaints" + like + " " + v.phrase + "."
        : v.own.n ? "Only " + fmt(v.own.n) + (v.own.n === 1 ? " complaint" : " complaints") + like + " named this company. That is too few for a percentage."
        : "No complaints" + like + " named this company in these records.",
      v.all.enough ? v.all.share : null));
    var any = D.any.charAt(0).toLowerCase() + D.any.slice(1);
    if (v.ownWider) {
      out.appendChild(row("This company, " + any, v.ownWider, "of " + fmt(v.ownWider.n) + " complaints about this " + v.phrase + ".",
        v.allWider ? v.allWider.share : null));
    }
    out.appendChild(row(everyone, v.all,
      v.all.enough ? "of " + fmt(v.all.n) + " complaints" + like + (v.own.enough ? "." : " " + v.phrase + ".")
        : v.all.n ? "Only " + fmt(v.all.n) + (v.all.n === 1 ? " complaint" : " complaints") + like + " in the state's records. That is too few for a percentage."
        : "No complaints" + like + " in the state's records.",
      null));
    if (v.allWider) {
      out.appendChild(row(everyone + ", " + any, v.allWider, "of " + fmt(v.allWider.n) + " complaints about this"
        + (v.own.enough || v.ownWider ? "." : " " + v.phrase + "."), null));
    }
    if (v.parts) {
      out.appendChild(el("p", "like-parts", (v.partsOf === "own" ? "This company: " : everyone + ": ")
        + v.parts.map(function (x) { return x[0].toLowerCase() + " " + p0(x[1]); }).join(", ") + ". Some complaints had both."));
    }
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
