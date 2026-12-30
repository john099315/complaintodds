/* The complaint writer. It turns a person's answers into a short complaint summary they can copy, edit or print.
   Everything happens in the page. Nothing typed here is sent anywhere, and this page loads no visit counter and
   no advertising. A draft is kept on the device only if the person asks for that, and only until they clear it.

   The wording is in ComplaintWriter so it can be tested without a page. */
(function (root) {
  "use strict";
  var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  var MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  function day(text) {
    var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(text || "");
    if (!m) return null;
    var t = Date.UTC(+m[1], +m[2] - 1, +m[3]), d = new Date(t);
    return d.getUTCFullYear() === +m[1] && d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3] ? t : null;
  }
  /* The summary's own words, in each language it can be written in. The page's labels are in the page; these are the
     sentences the summary is made of, the gaps it marks with square brackets, and the general points of the checklist. */
  var WORDS = {
    en: {
      date: function (d) { return MONTHS[d.getUTCMonth()] + " " + d.getUTCDate() + ", " + d.getUTCFullYear(); },
      head: "COMPLAINT SUMMARY", insurer: "Insurance company: ", claim: "Claim number: ", dol: "Date of loss or service: ",
      reported: "Date I reported the claim: ", about: "What the claim is about: ",
      role: {
        third: "I am not this company's customer. It insures the other driver, and my claim is against that policy.",
        family: "I am filing for a family member, who is the claimant.",
        own: "I am this company's policyholder."
      },
      happened: "WHAT HAPPENED",
      delay: function (date, n) {
        return "As of " + date + (n != null && n > 0 ? ", " + n + (n === 1 ? " day" : " days") + " after I reported the claim," : "") + " the company has not resolved it.";
      },
      noresp: "The company has not returned my calls or messages.",
      low: "The company's offer is lower than my documented loss.", offer: " Its offer: ", mine: " My documented amount: ", diff: " The difference is ",
      deny: "The company denied the claim. I disagree with the reason it gave.",
      asking: "WHAT I AM ASKING FOR",
      want: { decision: "A written decision on my claim and a date for payment.",
              offer: "A written explanation of how the offer was calculated, and a corrected offer.",
              denial: "A written explanation of the denial that quotes the policy language the company relied on." },
      close: function (co, state) {
        return "I ask the Department to send this complaint to " + co + ", require a written response, and review whether the claim was handled according to " + state + " insurance law and the policy.";
      },
      blank: { insurer: "[insurance company]", claim: "[claim number]", wrong: "[Say what went wrong, with dates.]", ask: "[Say what would resolve this.]", name: "[your name]" },
      names: { insurer: "the insurance company", claim: "the claim number", wrong: "what went wrong", ask: "what you want the company to do", name: "your name" },
      general: [
        "The claim number and the company's full name, from the adjuster's letter or the first page of your policy.",
        "The dates: when you reported the claim, each time you asked for an answer, and what you were told.",
        "Copies of the letters, emails, estimates or receipts that show what happened."
      ],
      third: "The name of the person the company insures, and that person's policy or claim number if you have it.",
      first: "The claim number and"
    },
    es: {
      date: function (d) { return d.getUTCDate() + " de " + MESES[d.getUTCMonth()] + " de " + d.getUTCFullYear(); },
      head: "RESUMEN DE LA QUEJA", insurer: "Compañía de seguros: ", claim: "Número de reclamación: ", dol: "Fecha de la pérdida o del servicio: ",
      reported: "Fecha en que reporté la reclamación: ", about: "De qué trata la reclamación: ",
      role: {
        third: "No soy cliente de esta compañía. Asegura al otro conductor, y mi reclamación es contra esa póliza.",
        family: "Presento esta queja en nombre de un familiar, que es quien hizo la reclamación.",
        own: "Tengo una póliza con esta compañía."
      },
      happened: "QUÉ PASÓ",
      delay: function (date, n) {
        return "Al " + date + (n != null && n > 0 ? ", " + n + (n === 1 ? " día" : " días") + " después de que reporté la reclamación," : "") + " la compañía no la ha resuelto.";
      },
      noresp: "La compañía no ha respondido a mis llamadas ni a mis mensajes.",
      low: "La oferta de la compañía es menor que mi pérdida documentada.", offer: " Su oferta: ", mine: " Mi cantidad documentada: ", diff: " La diferencia es de ",
      deny: "La compañía negó la reclamación. No estoy de acuerdo con la razón que dio.",
      asking: "QUÉ PIDO",
      want: { decision: "Una decisión por escrito sobre mi reclamación y una fecha de pago.",
              offer: "Una explicación por escrito de cómo se calculó la oferta, y una oferta corregida.",
              denial: "Una explicación por escrito de la negación, que cite el texto de la póliza en que se basó la compañía." },
      close: function (co, state) {
        return "Pido al Departamento que envíe esta queja a " + co + ", que exija una respuesta por escrito y que revise si la reclamación se manejó conforme a la ley de seguros de " + state + " y a la póliza.";
      },
      blank: { insurer: "[compañía de seguros]", claim: "[número de reclamación]", wrong: "[Diga qué salió mal, con fechas.]", ask: "[Diga qué resolvería esto.]", name: "[su nombre]" },
      names: { insurer: "la compañía de seguros", claim: "el número de reclamación", wrong: "qué salió mal", ask: "qué quiere que haga la compañía", name: "su nombre" },
      general: [
        "El número de reclamación y el nombre completo de la compañía, que están en la carta del ajustador o en la primera página de su póliza.",
        "Las fechas: cuándo reportó la reclamación, cada vez que pidió una respuesta y qué le dijeron.",
        "Copias de las cartas, los correos, los presupuestos o los recibos que muestran lo que pasó."
      ],
      third: "El nombre de la persona a quien asegura la compañía, y su número de póliza o de reclamación si usted lo tiene.",
      first: "El número de reclamación y"
    }
  };
  function words(lang) { return WORDS[lang] || WORDS.en; }
  /* "2026-03-05" -> "March 5, 2026", or "5 de marzo de 2026" in Spanish. Anything else -> "". */
  function longDate(text, lang) {
    var t = day(text);
    return t == null ? "" : words(lang).date(new Date(t));
  }
  /* Whole days from one date to a later one, or null if either is not a date. */
  function daysBetween(from, to) {
    var a = day(from), b = day(to);
    return a == null || b == null ? null : Math.round((b - a) / 86400000);
  }
  /* A typed amount in cents, or null when it is not plainly a number of dollars. */
  function cents(text) {
    var m = /^\$?\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?\s*(?:dollars|usd|d[oó]lares)?$/i.exec(String(text == null ? "" : text).trim());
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
  var ROLE = WORDS.en.role;
  /* The summary. `f` holds the answers; dates are "yyyy-mm-dd". `today` is the day it is written. `lang` is the
     language of its fixed sentences, "en" unless "es" is asked for. What the person typed is never translated. */
  function buildSummary(f, today, lang) {
    var W = words(lang), co = f.insurer || W.blank.insurer, L = [], any = false;
    L.push(W.head, "");
    L.push(W.insurer + co);
    L.push(W.claim + (f.claim || W.blank.claim));
    if (longDate(f.dol, lang)) L.push(W.dol + longDate(f.dol, lang));
    if (longDate(f.reported, lang)) L.push(W.reported + longDate(f.reported, lang));       /* always, whatever went wrong */
    if (f.about) L.push(W.about + f.about);
    L.push(W.role[f.role] || W.role.own);
    L.push("", W.happened);
    if (f.delay) { any = true; L.push(W.delay(longDate(today, lang), daysBetween(f.reported, today))); }
    if (f.noresp) { any = true; L.push(W.noresp); }
    if (f.low) {
      any = true;
      var offer = cents(f.offer), mine = cents(f.mine);
      L.push(W.low + (f.offer ? W.offer + money(f.offer) + "." : "") + (f.mine ? W.mine + money(f.mine) + "." : "")
        + (offer != null && mine != null && mine > offer ? W.diff + dollars(mine - offer) + "." : ""));
    }
    if (f.deny) { any = true; L.push(W.deny); }
    if (f.details) L.push(f.details);
    if (!any && !f.details) L.push(W.blank.wrong);
    L.push("", W.asking);
    if (f.ask) L.push(f.ask);
    else {
      var a = [];
      if (f.delay || f.noresp) a.push(W.want.decision);
      if (f.low) a.push(W.want.offer);
      if (f.deny) a.push(W.want.denial);
      if (!a.length) a.push(W.blank.ask);
      a.forEach(function (x) { L.push(x); });
    }
    L.push("", W.close(co, f.state), "");
    L.push(f.name || W.blank.name);
    if (f.contact) L.push(f.contact);
    return L.join("\n");
  }
  /* What to have ready, from the problems ticked. `T` maps a problem to [its name, the points for it], in the
     page's language; `lang` picks the general points. */
  function checklist(f, T, lang) {
    var W = words(lang), picks = [], out = [], seen = {}, number = false;
    if (f.delay) picks.push("claim-delay");
    if (f.noresp) picks.push("claim-handling");
    if (f.low) picks.push("lowball-offer");
    if (f.deny) picks.push("claim-denied");
    if (f.topic && picks.indexOf(f.topic) < 0) picks.push(f.topic);
    picks.forEach(function (t) {
      ((T[t] || [])[1] || []).forEach(function (tip) {
        var first = tip.lastIndexOf(W.first, 0) === 0;      /* each list opens with the claim number: once is enough */
        if (seen[tip] || (first && number)) return;
        seen[tip] = 1; number = number || first; out.push(tip);
      });
    });
    if (!out.length) out = W.general.slice();
    if (f.role === "third") out.push(W.third);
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
  /* The gaps the summary marks with square brackets, whichever language it is in, named in the reader's language. */
  function blanks(text, lang) {
    var names = words(lang).names;
    return ["insurer", "claim", "wrong", "ask", "name"].filter(function (k) {
      return Object.keys(WORDS).some(function (l) { return String(text).indexOf(WORDS[l].blank[k]) >= 0; });
    }).map(function (k) { return names[k]; });
  }
  root.ComplaintWriter = { longDate: longDate, daysBetween: daysBetween, money: money, cents: cents, buildSummary: buildSummary,
                           checklist: checklist, fromAddress: fromAddress, blanks: blanks, TICK: TICK, LANGUAGES: Object.keys(WORDS) };

  /* ---- the page ---- */
  var doc = root.document;
  if (!doc || !doc.getElementById("lb-out")) return;
  var $ = function (id) { return doc.getElementById(id); };
  function el(tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function json(id, otherwise) { try { return JSON.parse($(id).textContent); } catch (e) { return otherwise; } }
  function link(href, text) { var a = el("a", null, text); a.href = href; return a; }
  /* What the page itself says while it works, in the page's language. */
  var SAYS = {
    en: {
      locale: "en-US", keepFail: "This browser would not keep the draft.", kept: "Draft kept on this device.",
      notKept: "Nothing is kept on this device now.", dropped: "The saved draft was deleted.", rebuilt: "Summary rebuilt from your answers.",
      cleared: "Everything was cleared.", copy: "Copy summary", copied: "Copied", copyFail: "Select the text and copy it",
      copiedSay: "Summary copied.", stillBlank: " Still blank in it: ", copyFailSay: "Copying did not work. Select the text in the box and copy it.",
      opened: "Your saved draft was opened.", toFill: "Still to fill in: ", chars: " characters. You can change the wording in the box before you copy it.",
      about: "about ",
      where: function (s, dept) {
        if (s === "Texas") return ["Where to file in Texas: ", link("https://www.tdi.texas.gov/tips/ways-we-can-help.html", "the Texas Department of Insurance complaint page"), "."];
        if (s === "Connecticut") return ["Where to file in Connecticut: email the Insurance Department's Consumer Affairs Division at insurance@ct.gov or call 800-203-3447. Its site is ", link("https://portal.ct.gov/cid", "portal.ct.gov/cid"), "."];
        if (dept) return ["Where to file in " + dept[3] + ": ", link(dept[1], "the " + dept[0]), ". ", link(dept[2], "Its phone lines and what it publishes"), "."];
        return ["Where to file in " + s + ": find your insurance department on ", link("https://content.naic.org/consumer/how-to-file-complaint", "the NAIC's complaint page"), "."];
      }
    },
    es: {
      locale: "es-US", keepFail: "Este navegador no pudo guardar el borrador.", kept: "Borrador guardado en este dispositivo.",
      notKept: "Ya no hay nada guardado en este dispositivo.", dropped: "Se borró el borrador guardado.", rebuilt: "El resumen se rehízo con sus respuestas.",
      cleared: "Se borró todo.", copy: "Copiar el resumen", copied: "Copiado", copyFail: "Seleccione el texto y cópielo",
      copiedSay: "Resumen copiado.", stillBlank: " Todavía le falta: ", copyFailSay: "No se pudo copiar. Seleccione el texto del recuadro y cópielo.",
      opened: "Se abrió su borrador guardado.", toFill: "Falta llenar: ", chars: " caracteres. Puede cambiar el texto en el recuadro antes de copiarlo.",
      about: "sobre ",
      where: function (s, dept) {
        if (s === "Texas") return ["Dónde presentarla en Texas: ", link("https://www.tdi.texas.gov/CONSUMER/get-help-with-an-insurance-complaint-sp.html", "la página de quejas del Departamento de Seguros de Texas, en español"), "."];
        if (s === "Connecticut") return ["Dónde presentarla en Connecticut: escriba a la División de Asuntos del Consumidor del Departamento de Seguros, insurance@ct.gov, o llame al 800-203-3447. Su sitio, en inglés, es ", link("https://portal.ct.gov/cid", "portal.ct.gov/cid"), "."];
        if (dept) return ["Dónde presentarla en " + s + ": ", link(dept[1], dept[0]), " (página en inglés). ", link(dept[2], "Sus teléfonos y lo que publica"), "."];
        return ["Dónde presentarla en " + s + ": busque su departamento de seguros en ", link("https://content.naic.org/consumer/how-to-file-complaint", "la página de quejas de la NAIC"), " (en inglés)."];
      }
    }
  };
  var PAGE = doc.documentElement.lang === "es" ? "es" : "en", U = SAYS[PAGE];
  var STATES = json("lb-states", []), DEPTS = json("lb-depts", {}), TOPICS = json("lb-topics", {});
  var lbLang = $("lb-lang");      /* only the Spanish page offers the summary in a second language */
  var FIELDS = ["lb-state", "lb-insurer", "lb-claim", "lb-role", "lb-dol", "lb-reported", "lb-p-delay", "lb-p-noresp", "lb-p-low", "lb-p-deny",
                "lb-offer", "lb-mine", "lb-details", "lb-ask", "lb-name", "lb-contact"].concat(lbLang ? ["lb-lang"] : []);
  var KEY = "co-draft", lbState = $("lb-state"), out = $("lb-out"), keep = $("lb-keep"), topic = "", edited = false;
  STATES.forEach(function (s) { var o = el("option", null, s); o.value = s; lbState.appendChild(o); });
  lbState.value = "Texas";
  function sumLang() { return lbLang && WORDS[lbLang.value] ? lbLang.value : PAGE; }
  function get(id) { var e = $(id); return e.type === "checkbox" ? e.checked : e.value; }
  function set(id, v) { var e = $(id); if (e.type === "checkbox") e.checked = !!v; else e.value = v == null ? "" : String(v); }
  function stored() { try { return JSON.parse(root.localStorage.getItem(KEY) || "null"); } catch (e) { return null; } }
  function forget() { try { root.localStorage.removeItem(KEY); } catch (e) { /* storage is off: nothing was kept */ } }
  function save() {
    if (!keep.checked) return;
    var d = { v: 1, fields: {}, topic: topic, edited: edited, text: edited ? out.value : "" };
    FIELDS.forEach(function (id) { d.fields[id] = get(id); });
    try { root.localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { keep.checked = false; say(U.keepFail); }
  }
  function open(d) {
    FIELDS.forEach(function (id) { if (d.fields && id in d.fields) set(id, d.fields[id]); });
    if (STATES.indexOf(lbState.value) < 0) lbState.value = "Texas";
    if (lbLang && !WORDS[lbLang.value]) lbLang.value = PAGE;
    topic = typeof d.topic === "string" && TOPICS[d.topic] ? d.topic : "";
    edited = !!d.edited && typeof d.text === "string";
    if (edited) out.value = d.text;
    keep.checked = true;
  }
  function say(text) { $("lb-status").textContent = ""; root.setTimeout(function () { $("lb-status").textContent = text; }, 30); }
  /* A problem's name in the summary's language. The Spanish page carries each name in Spanish and, third, in English. */
  function topicName(t) { var row = TOPICS[t] || []; return sumLang() === "en" ? (row[2] || row[0]) : row[0]; }
  function answers() {
    return { state: lbState.value, insurer: get("lb-insurer").trim(), claim: get("lb-claim").trim(), role: get("lb-role"), dol: get("lb-dol"),
             reported: get("lb-reported"), delay: get("lb-p-delay"), noresp: get("lb-p-noresp"), low: get("lb-p-low"), deny: get("lb-p-deny"),
             offer: get("lb-offer").trim(), mine: get("lb-mine").trim(), details: get("lb-details").trim(), ask: get("lb-ask").trim(),
             name: get("lb-name").trim(), contact: get("lb-contact").trim(), topic: topic,
             about: topic && !TICK[topic] && TOPICS[topic] ? topicName(topic) : "" };
  }
  function today() { var t = new Date(); return t.getFullYear() + "-" + (t.getMonth() < 9 ? "0" : "") + (t.getMonth() + 1) + "-" + (t.getDate() < 10 ? "0" : "") + t.getDate(); }
  function whereToFile() {
    var w = $("lb-where"); w.textContent = "";
    U.where(lbState.value, DEPTS[lbState.value]).forEach(function (x) { w.append(x); });
  }
  function draw() {
    var f = answers(), lang = sumLang();
    if (!edited) out.value = buildSummary(f, today(), lang);
    out.setAttribute("lang", lang);
    $("lb-edited").hidden = !edited;
    var left = blanks(out.value, PAGE);
    $("lb-blanks").textContent = left.length ? U.toFill + left.join(", ") + "." : "";
    [].forEach.call(doc.querySelectorAll(".when-low"), function (box) { box.hidden = !f.low; });           /* the two amounts, only for a low offer */
    [].forEach.call(doc.querySelectorAll("section[data-state]"), function (sec) { sec.hidden = sec.getAttribute("data-state") !== f.state; });
    $("lb-count").textContent = out.value.length.toLocaleString(U.locale) + U.chars;
    var have = $("lb-have"); have.textContent = "";
    checklist(f, TOPICS, PAGE).forEach(function (tip) { have.appendChild(el("li", null, tip)); });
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
  /* The link to this page in the other language keeps the answers the address carries. They stay after the "#". */
  [].forEach.call(doc.querySelectorAll("a[data-carry]"), function (a) {
    if (root.location.hash.length > 1) a.setAttribute("href", a.getAttribute("href").split("#")[0] + root.location.hash);
  });
  try {      /* dates handed over by the claim deadline check: read once from this tab's own storage, then removed */
    var kept = JSON.parse(root.sessionStorage.getItem("co-claim-dates") || "null");
    root.sessionStorage.removeItem("co-claim-dates");
    if (kept && Array.isArray(kept.lines) && !get("lb-details")) {
      set("lb-details", kept.lines.filter(function (x) { return typeof x === "string"; }).slice(0, 8).join(" ").slice(0, 900));
    }
  } catch (e) { /* storage is off or empty: start blank */ }
  if (offered) {
    var note = $("lb-found"); note.hidden = false;
    $("lb-found-what").textContent = draft.fields["lb-insurer"] ? U.about + String(draft.fields["lb-insurer"]).slice(0, 80) : "";
    $("lb-found-open").addEventListener("click", function () { open(draft); note.hidden = true; draw(); });
    $("lb-found-drop").addEventListener("click", function () { forget(); note.hidden = true; say(U.dropped); });
  }
  var form = $("builder");
  function changed(ev) {
    if (ev.target === out) { edited = true; }
    if (ev.target === keep) {
      if (keep.checked) say(U.kept);
      else { forget(); say(U.notKept); }
    }
    draw(); save();
  }
  form.addEventListener("input", changed);
  form.addEventListener("change", changed);
  $("lb-rebuild").addEventListener("click", function () { edited = false; draw(); save(); say(U.rebuilt); });
  $("lb-clear").addEventListener("click", function () {
    FIELDS.forEach(function (id) { set(id, id === "lb-state" ? "Texas" : id === "lb-role" ? "own" : id === "lb-lang" ? PAGE : ""); });
    topic = ""; edited = false; keep.checked = false; forget(); draw(); say(U.cleared);
  });
  var copyBtn = $("lb-copy");
  copyBtn.addEventListener("click", function () {
    var done = function (ok) {
      copyBtn.textContent = ok ? U.copied : U.copyFail;
      var left = blanks(out.value, PAGE);
      say(ok ? U.copiedSay + (left.length ? U.stillBlank + left.join(", ") + "." : "") : U.copyFailSay);
      root.setTimeout(function () { copyBtn.textContent = U.copy; }, 2600);
    };
    var fallback = function () { out.focus(); out.select(); done(false); };
    try { root.navigator.clipboard.writeText(out.value).then(function () { done(true); }, fallback); } catch (e) { fallback(); }
  });
  /* Printing: a textarea prints only what shows in its box, so the summary is copied onto a plain sheet first. */
  function sheet() { $("lb-paper").textContent = out.value; }
  root.addEventListener("beforeprint", sheet);
  $("lb-print").addEventListener("click", function () { sheet(); root.print(); });
  draw();
  if (opened) say(U.opened);
})(typeof window !== "undefined" ? window : globalThis);
