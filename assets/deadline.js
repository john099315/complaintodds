/* ComplaintOdds: the Texas claim deadline check.

   Every number this script uses comes from the page: the "dl-rules" block, which the site builder prints from
   odds/deadlines.py. That file records the section of Texas law behind each number (Insurance Code 542.055 to
   542.060, Government Code 311.014 and 662.003) and the choices the tool makes about holidays. The arithmetic
   below is written a second time there, in Python, and the tests hold the two against each other.

   Nothing entered on the page is sent anywhere. This script reads the dates, counts days and writes the result. */
(function (root) {
  "use strict";
  var DAY = 86400000, SUNDAY = 0, SATURDAY = 6;
  var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  var WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  var FIELDS = ["notice", "ack", "items", "more", "decision", "act", "paid"];

  /* ---- dates as whole day numbers, so that no clock or time zone can move one ---- */
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function dayNumber(y, m, d) { return Math.round(Date.UTC(y, m - 1, d) / DAY); }
  function parts(n) { var t = new Date(n * DAY); return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate() }; }
  function weekday(n) { return ((n % 7) + 11) % 7; }          /* day 0, January 1, 1970, was a Thursday */
  function parse(text) {
    var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(text || "");
    if (!m || +m[1] < 1000) return null;
    var n = dayNumber(+m[1], +m[2], +m[3]), p = parts(n);
    return p.y === +m[1] && p.m === +m[2] && p.d === +m[3] ? n : null;      /* February 30 is not a date */
  }
  function iso(n) { if (n == null) return null; var p = parts(n); return p.y + "-" + pad(p.m) + "-" + pad(p.d); }
  function shortDate(text) { var p = parts(parse(text)); return MONTHS[p.m - 1] + " " + p.d + ", " + p.y; }
  function longDate(text) { return WEEKDAYS[weekday(parse(text))] + ", " + shortDate(text); }

  /* ---- holidays. The statutes name the date itself, so a holiday on a weekend is not moved to a weekday. ---- */
  function holidayDate(year, h) {
    if (h.day) return dayNumber(year, h.month, h.day);
    var n;
    if (h.nth > 0) {
      var first = dayNumber(year, h.month, 1);
      n = first + ((h.weekday - weekday(first)) % 7 + 7) % 7 + 7 * (h.nth - 1);
    } else {                                                   /* the last such weekday of the month */
      var last = dayNumber(year, h.month + 1, 1) - 1;
      n = last - ((weekday(last) - h.weekday) % 7 + 7) % 7;
    }
    return n + (h.plus || 0);
  }
  function calendar(rules) {
    var years = {};
    function holidays(year, state) {
      var key = year + (state ? "s" : "");
      if (!years[key]) {
        var found = {};
        rules.national.concat(state ? rules.state : []).forEach(function (h) {
          var n = holidayDate(year, h);
          if (found[n] === undefined) found[n] = h.name;       /* a national holiday keeps its name */
        });
        years[key] = found;
      }
      return years[key];
    }
    function name(n, state) { return holidays(parts(n).y, state)[n]; }
    function isOff(n) { var w = weekday(n); return w === SUNDAY || w === SATURDAY || name(n, false) !== undefined; }
    /* The last day a rule allows, counted from `start`, with `extra` plain days added after a catastrophe. The
       first day is left out and the last is counted. A count in business days steps over Saturdays, Sundays and
       holidays. A deadline that lands on one of those moves to the next day that is none of them. State holidays
       are stepped over only when `state` is set, and are then listed. */
    function countDays(start, rule, extra, state) {
      var skipped = [];
      function off(n) {
        if (isOff(n)) return true;
        if (state && name(n, true) !== undefined) { skipped.push(n); return true; }
        return false;
      }
      var n = start;
      if (rule.kind === "business") {
        for (var left = rule.count; left > 0;) { n += 1; if (!off(n)) left -= 1; }
      } else {
        n = start + rule.count;
      }
      var raw = n + extra, due = raw;
      while (off(due)) due += 1;
      return { raw: raw, due: due, skipped: skipped };
    }
    function named(days) {
      var seen = {}, out = [];
      days.slice().sort(function (a, b) { return a - b; }).forEach(function (n) {
        if (!seen[n]) { seen[n] = 1; out.push({ date: iso(n), name: name(n, true) }); }
      });
      return out;
    }
    /* Why a day is not a working day: "Saturday", "Sunday" or the holiday's name. */
    function whyOff(n) { var w = weekday(n); return w === SUNDAY || w === SATURDAY ? WEEKDAYS[w] : name(n, false); }
    return { countDays: countDays, named: named, whyOff: whyOff };
  }

  /* How a date stands against a deadline. ok: on or before it. between: after it, but not after the latest of
     the other dates the page shows. late: after all of them. order: before the day the claim began, so one of
     the two dates was mistyped. With no date entered the same three are judged against today. */
  function status(entered, floor, due, latest, today) {
    if (entered != null && floor != null && entered < floor) return ["order", 0];
    var on = entered != null ? entered : today;
    var where = on <= due ? "ok" : on <= latest ? "between" : "late";
    return [entered != null ? where : "open_" + where, Math.abs(on - due)];
  }

  /* Every step of a Texas claim on the reader's own policy, set against the dates the reader entered.
     The same function as check() in odds/deadlines.py. */
  function compute(entry, todayText, rules) {
    var cal = calendar(rules), got = {}, today = parse(todayText);
    FIELDS.forEach(function (k) { got[k] = parse(entry[k]); });
    var notice = got.notice, items = got.items, more = got.more, decision = got.decision;
    var surplus = !!entry.surplus, extra = entry.catastrophe ? rules.catastrophe : 0;
    var problems = [], steps = [];
    if (notice != null && items != null && items < notice) problems.push("items_before_notice");
    if (more != null && items != null && more < items) { problems.push("more_before_items"); more = null; }

    function other(why, start, rule, state, also) {
      var c = cal.countDays(start, rule, extra, state);
      return { why: why, date: c.due, days: (also || []).concat(c.skipped) };
    }
    function step(key, start, origin, rule, entered, others, notes, forSurplus) {
      var c = cal.countDays(start, rule, extra, false), latest = c.due, alts = [];
      others.forEach(function (o) {
        if (o.date > c.due) alts.push({ why: o.why, date: iso(o.date), days: cal.named(o.days) });
        if (o.date > latest) latest = o.date;
      });
      var st = status(entered, notice, c.due, latest, today);
      return { key: key, ready: true, start: iso(start), origin: origin, count: rule.count, kind: rule.kind, extra: extra,
               surplus: !!forSurplus, raw: iso(c.raw), raw_why: c.raw === c.due ? null : cal.whyOff(c.raw), due: iso(c.due), alts: alts,
               latest: iso(latest), entered: iso(entered), status: st[0], days: st[1], notes: notes || [] };
    }
    function waiting(key, needs, notes) { return { key: key, ready: false, needs: needs, notes: notes || [] }; }

    /* 1. Acknowledge the claim: 542.055(a). */
    if (notice != null) {
      var ackRule, ackOthers;
      if (surplus) {
        ackRule = rules.ack.surplus;
        ackOthers = [other("state", notice, ackRule, true)];
      } else {
        ackRule = rules.ack;
        ackOthers = [other("state", notice, ackRule, true), other("department", notice, rules.ack.department, false),
                     other("department_state", notice, rules.ack.department, true)];
        if (ackOthers[2].date === ackOthers[1].date) ackOthers.pop();
      }
      steps.push(step("ack", notice, "notice", ackRule, got.ack, ackOthers, [], surplus));
    } else {
      steps.push(waiting("ack", "notice"));
    }

    /* 2. Accept or reject: 542.056(a), and the further 45 days of 542.056(d) when the insurer asked in time. */
    if (items != null) {
      var decide = function (state) {
        var c = cal.countDays(items, rules.decide, extra, state);
        if (more != null && more <= c.due) return { start: more, origin: "more", rule: rules.decide.more, first: c.due, skipped: c.skipped };
        return { start: items, origin: "items", rule: rules.decide, first: c.due, skipped: [] };
      };
      var main = decide(false), alt = decide(true);
      var notes = more != null ? [main.origin === "more" ? "more_in_time" : "more_late"] : [];
      /* Where a state holiday is all that puts the insurer's request inside the first period, it is named too. */
      var also = alt.origin !== main.origin ? alt.skipped : [];
      var s = step("decide", main.start, main.origin, main.rule, decision, [other("state", alt.start, alt.rule, true, also)], notes);
      s.first = iso(main.first);
      s.more = iso(more);
      steps.push(s);
    } else {
      steps.push(waiting("decide", "items"));
    }

    /* 3. Pay: 542.057. Only where the insurer said it would pay all or part of the claim. */
    if (entry.outcome === "reject") {
      steps.push(waiting("pay", null, ["rejected"]));
    } else if (decision != null) {
      var byAct = got.act != null && got.act >= decision;
      var payStart = byAct ? got.act : decision, payRule = surplus ? rules.pay.surplus : rules.pay;
      steps.push(step("pay", payStart, byAct ? "act" : "decision", payRule, got.paid, [other("state", payStart, payRule, true)], [], surplus));
    } else {
      steps.push(waiting("pay", "decision"));
    }

    /* 4. The outside limit on delay in paying: 542.058(a). */
    if (items != null) {
      steps.push(step("limit", items, "items", rules.limit, got.paid, [other("state", items, rules.limit, true)],
                      entry.outcome === "reject" ? ["rejected"] : []));       /* the limit is about a claim the insurer owes */
    } else {
      steps.push(waiting("limit", "items"));
    }
    return { steps: steps, problems: problems };
  }

  /* ---- the words. Dates and counts only: what the law points to, and where the reader's date falls. ---- */
  var TITLE = { ack: "1. Acknowledge the claim", decide: "2. Accept or reject the claim", pay: "3. Pay the claim", limit: "4. The outside limit on delay" };
  var WHAT = {
    ack: "The insurer must say it has the claim, start looking into it and ask you for what it needs.",
    decide: "The insurer must accept or reject the claim in writing. A rejection must give the reasons.",
    pay: "Once the insurer says it will pay all or part of the claim, it must pay.",
    limit: "The law sets an outside limit on how long an insurer may take to pay a claim it owes."
  };
  var ORIGIN = {
    notice: "the insurer got notice of the claim",
    items: "the insurer had everything it asked for",
    more: "the insurer told you it needed more time",
    decision: "the insurer said it would pay",
    act: "the day you did what the payment depended on"
  };
  var NEEDS = {
    notice: "Enter the date the insurer got notice of the claim to see this step.",
    items: "Enter the date the insurer had everything it asked for to see this step.",
    decision: "Enter the date the insurer accepted the claim to see this step."
  };
  var DID = {
    ack: "The insurer may have been late in acknowledging the claim.",
    decide: "The insurer may have been late in accepting or rejecting the claim.",
    pay: "The insurer may have paid late.",
    limit: "The insurer may have gone past this limit."
  };
  var IF_NOT = {
    ack: "If the insurer has not acknowledged the claim, it may have missed this deadline.",
    decide: "If the insurer has not accepted or rejected the claim, it may have missed this deadline.",
    pay: "If the insurer has not paid, it may have missed this deadline.",
    limit: "If the insurer has not paid, it may have gone past this limit."
  };
  var PROBLEM = {
    items_before_notice: "The date the insurer had everything is before the date it got notice of the claim. Check your dates.",
    more_before_items: "The date the insurer said it needed more time is before the date it had everything. The tool left that date out. Check your dates."
  };
  var TAG = { ok: "On or before the date", between: "Depends on the count", late: "After the date", order: "Check your dates" };

  function plural(n, one, many) { return n + " " + (n === 1 ? one : many || one + "s"); }
  function span(count, kind) { return kind === "business" ? plural(count, "business day") : plural(count, "day"); }
  /* "Emancipation Day in Texas (June 19, 2025)". Two state holidays have no name but their date. */
  function holidayList(days) {
    var names = days.map(function (d) {
      return /^December \d+$/.test(d.name) ? shortDate(d.date) : d.name + " (" + shortDate(d.date) + ")";
    });
    return names.length < 2 ? names.join("") : names.slice(0, -1).join("; ") + " and " + names[names.length - 1];
  }
  function capital(text) { return text.charAt(0).toUpperCase() + text.slice(1); }

  /* One step as plain sentences: { key, title, tag, state, what, rule, date, lines, verdict }. */
  function sentences(s, rules) {
    var out = { key: s.key, title: TITLE[s.key], what: WHAT[s.key], lines: [] };
    if (!s.ready) {
      out.state = "wait";
      out.tag = s.notes.indexOf("rejected") >= 0 ? "Does not apply" : "Needs a date";
      out.verdict = s.notes.indexOf("rejected") >= 0
        ? "You said the insurer rejected the claim, so there is no payment step to check. The law says a rejection must be in writing and must give the reasons."
        : NEEDS[s.needs];
      return out;
    }
    out.rule = span(s.count, s.kind) + " after " + ORIGIN[s.origin] + (s.origin === "act" ? ", " : " on ") + shortDate(s.start) + "."
      + (s.surplus ? " This is the limit for a surplus lines insurer." : "")
      + (s.extra ? " Then " + plural(s.extra, "more day") + " for the catastrophe." : "");
    out.date = longDate(s.due);
    if (s.raw_why) {
      var weekend = s.raw_why === "Saturday" || s.raw_why === "Sunday";
      out.lines.push("The count ends on " + longDate(s.raw) + (weekend ? "" : ", which is " + s.raw_why)
        + ", so the date moves to the next working day.");
    }
    if (s.notes.indexOf("more_in_time") >= 0) {
      out.lines.push("The insurer gave its reasons for needing more time on or before " + shortDate(s.first) + ", the last day for that, so the " + span(rules.decide.more.count, rules.decide.more.kind) + " are counted from its notice.");
    }
    if (s.notes.indexOf("more_late") >= 0) {
      out.lines.push("You entered that the insurer said it needed more time on " + shortDate(s.more) + ". That is after " + shortDate(s.first) + ", the last day for that notice, so the " + span(rules.decide.more.count, rules.decide.more.kind) + " are not added here.");
    }
    s.alts.forEach(function (a) {
      var many = a.days.length > 1;
      if (a.why === "state") {
        out.lines.push(capital(holidayList(a.days)) + (many ? " are Texas state holidays" : " is a Texas state holiday") + " in this count. The tool did not skip "
          + (many ? "them" : "it") + ". If " + (many ? "they count as holidays" : "it counts as a holiday") + " for this deadline, the date is " + longDate(a.date) + ".");
      } else if (a.why === "department") {
        out.lines.push("The Texas Department of Insurance's consumer pages describe this step as " + span(rules.ack.department.count, rules.ack.department.kind)
          + ", not " + span(rules.ack.count, rules.ack.kind) + ". Counted that way, the date is " + longDate(a.date) + ".");
      } else {
        out.lines.push("If the state holiday in that count is skipped too, the department's count gives " + longDate(a.date) + ". The holiday: " + holidayList(a.days) + ".");
      }
    });
    var entered = s.entered ? shortDate(s.entered) : null, open = s.status.indexOf("open_") === 0;
    var later = !s.alts.length ? "" : s.alts.length === 1 ? "the later date above" : "the later dates above";
    out.state = open ? "open" : s.status;
    out.tag = open ? "No date entered" : TAG[s.status];
    if (open && s.notes.indexOf("rejected") >= 0) {
      out.verdict = "You entered no payment date, and you said the insurer rejected the claim. This limit matters only for a claim the insurer owes. This page cannot tell you whether it does.";
    } else if (s.status === "order") {
      out.verdict = "You entered " + entered + ". That is before the day the insurer got notice of the claim. Check your dates.";
    } else if (s.status === "ok") {
      out.verdict = "You entered " + entered + ". That is on or before " + shortDate(s.due) + ".";
    } else if (s.status === "between") {
      out.verdict = "You entered " + entered + ". That is after " + shortDate(s.due) + " and not after " + shortDate(s.latest)
        + ". Whether this step was late depends on which of the dates above applies.";
    } else if (s.status === "late") {
      out.verdict = "You entered " + entered + ". That is " + plural(s.days, "day") + " after " + shortDate(s.due)
        + (later ? ", and after " + later + " too" : "") + ". " + DID[s.key];
    } else if (s.status === "open_ok") {
      out.verdict = "You entered no date for this step. " + shortDate(s.due) + (s.days ? " is " + plural(s.days, "day") + " away." : " is today.");
    } else if (s.status === "open_between") {
      out.verdict = "You entered no date for this step. " + shortDate(s.due) + " has passed. " + shortDate(s.latest) + " has not.";
    } else {
      out.verdict = "You entered no date for this step. " + shortDate(s.due) + " passed " + plural(s.days, "day") + " ago"
        + (later ? ", and " + later + (s.alts.length === 1 ? " has" : " have") + " passed too" : "") + ". " + IF_NOT[s.key];
    }
    return out;
  }

  /* The reader's own dates as plain sentences, for the complaint summary builder: what was entered and nothing else.
     No time limit and no verdict goes with them. */
  function timeline(entry) {
    var said = {
      notice: "The insurer got notice of my claim on {d}.",
      ack: "It acknowledged the claim on {d}.",
      items: "It had everything it asked me for on {d}.",
      more: "It told me it needed more time on {d}.",
      decision: entry.outcome === "reject" ? "It rejected the claim on {d}." : "It agreed to pay all or part of the claim on {d}.",
      act: "On {d} I did what the insurer needed before it would pay.",
      paid: "It paid on {d}."
    };
    return FIELDS.filter(function (k) { return parse(entry[k]) != null; })
      .map(function (k) { return said[k].replace("{d}", shortDate(entry[k])); });
  }

  /* One sentence above the steps: where the reader's dates stand, taken from the same judgments as the steps below
     and worded with the same care. A step the reader gave a date for comes before one left blank, and among those
     the one furthest past its date is named. Returns { state, text } or null. */
  function headline(steps) {
    var ready = steps.filter(function (s) { return s.ready; }), name = function (s) { return TITLE[s.key].replace(/^\d+\.\s*/, ""); };
    if (!ready.length) return null;
    var of = function (status) { return ready.filter(function (s) { return s.status === status; }); };
    var worst = function (list) { return list.slice().sort(function (a, b) { return b.days - a.days; })[0]; };
    if (of("order").length) return { state: "order", text: "One of your dates comes before the day the insurer got notice of the claim. Check your dates." };
    var late = of("late"), open = of("open_late"), past = late.length + open.length;
    var more = past > 1 ? " " + (past === 2 ? "One more step is" : (past - 1) + " more steps are") + " past the date too. Each is set out below." : "";
    if (late.length) {                 /* a date the reader entered says more than a date left blank */
      var l = worst(late);
      return { state: "late", text: "By your dates, this step came " + plural(l.days, "day") + " after the date the law points to: " + name(l) + ". " + DID[l.key] + more };
    }
    if (open.length) {
      var o = worst(open);
      return { state: "late", text: "By your dates, the date the law points to passed " + plural(o.days, "day") + " ago for this step: " + name(o) + ". " + IF_NOT[o.key] + more };
    }
    var between = of("between").concat(of("open_between"));
    if (between.length) return { state: "between", text: "For this step the answer depends on how the days are counted: " + name(between[0]) + ". Both counts are set out below." };
    var coming = of("open_ok").sort(function (a, b) { return a.days - b.days; });
    if (coming.length) {
      return { state: "ok", text: "No date has passed. The next one is " + longDate(coming[0].due) + (coming[0].days ? ", " + plural(coming[0].days, "day") + " away" : ", today")
        + ": " + name(coming[0]) + "." };
    }
    return { state: "ok", text: "Each date you entered is on or before the date the law points to." };
  }

  /* The dates still to come, as a calendar file a phone or computer can open: one all-day entry for each step with no
     date entered whose date has not passed. Returns "" when there is none. `stamp` is the day the file is made. */
  function calendarFile(steps, stamp) {
    var coming = steps.filter(function (s) { return s.ready && s.status === "open_ok"; });
    if (!coming.length) return "";
    var plain = function (text) { return text.replace(/-/g, ""); };
    var safe = function (text) { return text.replace(/\\/g, "\\\\").replace(/([,;])/g, "\\$1").replace(/\n/g, "\\n"); };
    var fold = function (line) { var out = []; while (line.length > 73) { out.push(line.slice(0, 73)); line = " " + line.slice(73); } out.push(line); return out.join("\r\n"); };
    var lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ComplaintOdds//Texas claim deadline check//EN", "CALSCALE:GREGORIAN"];
    coming.forEach(function (s) {
      var title = TITLE[s.key].replace(/^\d+\.\s*/, "");
      lines.push("BEGIN:VEVENT", "UID:" + s.key + "-" + s.due + "@complaintodds.com", "DTSTAMP:" + plain(stamp) + "T000000Z",
        "DTSTART;VALUE=DATE:" + plain(s.due), "DTEND;VALUE=DATE:" + plain(iso(parse(s.due) + 1)),
        fold("SUMMARY:" + safe("Insurance claim date: " + title)),
        fold("DESCRIPTION:" + safe(WHAT[s.key] + " This date was worked out from the dates you entered in the ComplaintOdds Texas claim deadline check. It is general information, not legal advice.")),
        "TRANSP:TRANSPARENT", "END:VEVENT");
    });
    lines.push("END:VCALENDAR");
    return lines.join("\r\n") + "\r\n";
  }

  var api = { compute: compute, sentences: sentences, problemText: PROBLEM, longDate: longDate, shortDate: shortDate, timeline: timeline,
              headline: headline, calendarFile: calendarFile };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.ClaimDeadlines = api;

  /* ---- the page ---- */
  var doc = root.document;
  if (!doc || !doc.getElementById("dl-out") || !doc.getElementById("dl-rules")) return;
  var rules = JSON.parse(doc.getElementById("dl-rules").textContent), out = doc.getElementById("dl-out"), form = doc.getElementById("deadline");
  function el(tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function localToday() { var t = new Date(); return t.getFullYear() + "-" + pad(t.getMonth() + 1) + "-" + pad(t.getDate()); }
  function read() {
    var entry = { outcome: doc.getElementById("dl-outcome").value, surplus: doc.getElementById("dl-surplus").checked, catastrophe: doc.getElementById("dl-cat").checked };
    FIELDS.forEach(function (k) { entry[k] = doc.getElementById("dl-" + k).value; });
    return entry;
  }
  /* The way on to the complaint summary builder. The dates go there through this browser tab's own storage:
     they are not put in the address and are not sent anywhere. */
  var next = doc.getElementById("dl-next"), send = doc.getElementById("dl-send");
  if (send) send.addEventListener("click", function () {
    try { root.sessionStorage.setItem("co-claim-dates", JSON.stringify({ lines: timeline(read()) })); } catch (e) { /* storage is off: the builder opens blank */ }
    root.location.href = send.getAttribute("data-to");
  });
  /* The dates still to come, as a calendar file. It is made in the page and saved by the browser: nothing is sent. */
  var cal = doc.getElementById("dl-cal"), file = "";
  if (cal) cal.addEventListener("click", function () {
    if (!file) return;
    var link = el("a"), url = root.URL.createObjectURL(new root.Blob([file], { type: "text/calendar" }));
    link.href = url; link.download = "claim-dates.ics"; doc.body.appendChild(link); link.click(); doc.body.removeChild(link);
    root.setTimeout(function () { root.URL.revokeObjectURL(url); }, 2000);
  });
  function draw() {
    var entry = read(), any = FIELDS.some(function (k) { return parse(entry[k]) != null; });
    if (next) next.hidden = !any;
    out.textContent = "";
    if (!any) { file = ""; if (cal) cal.hidden = true; out.appendChild(el("p", "note", "Enter the date the insurer got notice of your claim to begin.")); return; }
    var result = compute(entry, localToday(), rules), top = headline(result.steps);
    if (top && !result.problems.length) out.appendChild(el("p", "dl-top " + top.state, top.text));
    file = calendarFile(result.steps, localToday());
    if (cal) cal.hidden = !file;
    result.problems.forEach(function (p) { out.appendChild(el("p", "dl-problem", PROBLEM[p])); });
    result.steps.forEach(function (s) {
      var t = sentences(s, rules), box = el("div", "dl-step " + t.state), head = el("div", "dl-head");
      head.appendChild(el("h3", null, t.title));
      head.appendChild(el("span", "dl-tag", t.tag));
      box.appendChild(head);
      box.appendChild(el("p", "dl-what", t.what));
      if (t.date) {
        var date = el("p", "dl-date", "The law points to ");
        date.appendChild(el("b", null, t.date));
        box.appendChild(date);
        box.appendChild(el("p", "dl-rule", t.rule));
      }
      t.lines.forEach(function (line) { box.appendChild(el("p", "dl-line", line)); });
      box.appendChild(el("p", "dl-verdict", t.verdict));
      out.appendChild(box);
    });
  }
  form.addEventListener("input", draw);
  form.addEventListener("change", draw);
  doc.getElementById("dl-clear").addEventListener("click", function () {
    FIELDS.forEach(function (k) { doc.getElementById("dl-" + k).value = ""; });
    doc.getElementById("dl-outcome").value = "pay";
    doc.getElementById("dl-surplus").checked = false;
    doc.getElementById("dl-cat").checked = false;
    draw();
  });
  draw();
})(typeof window !== "undefined" ? window : this);
