/* Sabika - live figures, tables, calculators, language switch.
   Prices come straight from the Daleelak feed in the visitor's browser.
   No proxy, no storage on our side, no API of ours. */
(function () {
  "use strict";
  var FEED = "https://getdaleelak.com/api/v1/feed.json";
  var TTL = 5 * 60 * 1000;
  var REFRESH_MS = 60 * 1000;
  var LANG = localStorage.getItem("sabika-lang") || "ar";
  var SNAP = window.SABIKA_SNAPSHOT || null;
  var state = { data: null, live: false, asOf: null, fileRows: {}, checkedAt: null, failed: false };

  // Feed strings reach the DOM through innerHTML in the tables, so they are
  // escaped here rather than trusted.
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  // A request that hangs must not leave the page on placeholders, and one blip
  // should not drop us onto the snapshot. Timeout, then a single retry.
  function fetchJSON(url, opts) {
    opts = opts || {};
    var timeout = opts.timeout || 8000, tries = opts.tries || 2, delay = opts.delay || 400;
    function attempt(n) {
      return new Promise(function (resolve, reject) {
        var ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
        var settled = false;
        function retryOrFail(err) {
          if (n < tries) { setTimeout(function () { attempt(n + 1).then(resolve, reject); }, delay); }
          else reject(err);
        }
        var timer = setTimeout(function () {
          if (settled) return;
          settled = true;
          if (ctrl) ctrl.abort();
          retryOrFail(new Error("timeout"));
        }, timeout);
        fetch(url, { cache: opts.cache || "no-store", signal: ctrl ? ctrl.signal : undefined })
          .then(function (r) { if (!r.ok) throw new Error("http " + r.status); return r.json(); })
          .then(function (d) { if (settled) return; settled = true; clearTimeout(timer); resolve(d); })
          .catch(function (e) { if (settled) return; settled = true; clearTimeout(timer); retryOrFail(e); });
      });
    }
    return attempt(1);
  }

  function nf(v, d) {
    if (v === null || v === undefined || isNaN(v)) return "—";
    return new Intl.NumberFormat("en-EG", { minimumFractionDigits: d, maximumFractionDigits: d }).format(v);
  }
  function pct(v, d) {
    if (v === null || v === undefined || isNaN(v)) return "—";
    var s = new Intl.NumberFormat("en-EG", { minimumFractionDigits: d, maximumFractionDigits: d }).format(v * 100);
    return (v > 0 ? "+" : "") + s + "%";
  }
  function assetsOf(payload) {
    // The live feed sends assets as an array; the baked snapshot stores them
    // keyed by slug. Both shapes have to work: the snapshot is the only path
    // that survives a feed outage.
    var out = {}, list = (payload && payload.assets) || null;
    if (!list) return out;
    if (Array.isArray(list)) {
      list.forEach(function (a) { if (a && a.slug) out[a.slug] = a; });
    } else {
      Object.keys(list).forEach(function (k) {
        var a = list[k];
        if (a && typeof a === "object") { if (!a.slug) a.slug = k; out[a.slug] = a; }
      });
    }
    return out;
  }
  function hasAssets(payload) {
    var list = payload && payload.assets;
    if (!list) return false;
    return Array.isArray(list) ? list.length > 0 : Object.keys(list).length > 0;
  }

  function derive(payload) {
    var a = assetsOf(payload), g21 = a["gold-21k"] || {}, usd = a["us-dollar"] || {};
    var sellers21 = g21.sellers || [], banks = usd.sellers || [];
    function minSell(list) { return list.length ? Math.min.apply(null, list.map(function (s) { return s.sell; })) : null; }
    function maxBuy(list) { return list.length ? Math.max.apply(null, list.map(function (s) { return s.buy; })) : null; }
    var ask21 = minSell(sellers21), bid21 = maxBuy(sellers21);
    var lowAsk = minSell(banks), highBid = maxBuy(banks);
    var highAsk = banks.length ? Math.max.apply(null, banks.map(function (s) { return s.sell; })) : null;
    var world = (g21.global && g21.global.value) || null;
    return {
      g21: ask21, g21bid: bid21, world21: world,
      premium: (ask21 && world) ? (ask21 / world - 1) : null,
      g24: (a["gold-24k"] && a["gold-24k"].sellers && minSell(a["gold-24k"].sellers)) || null,
      g18: (a["gold-18k"] && a["gold-18k"].sellers && minSell(a["gold-18k"].sellers)) || null,
      gpound: (a["gold-pound"] && a["gold-pound"].sellers && minSell(a["gold-pound"].sellers)) || (a["gold-pound"] && a["gold-pound"].global && a["gold-pound"].global.value) || null,
      usd: (usd.benchmark && usd.benchmark.sell) || (usd.global && usd.global.value) || null,
      usdSell: usd.benchmark ? usd.benchmark.buy : null,
      usdBench: usd.benchmark ? usd.benchmark.sell : null,
      lowAsk: lowAsk, highBid: highBid, highAsk: highAsk,
      bankGap: (lowAsk && highBid) ? highBid - lowAsk : null,
      bankCount: banks.length,
      sellerAsk: ask21, sellerBid: bid21,
      sellerGap: (ask21 && bid21) ? ask21 - bid21 : null,
      sellerCount: sellers21.length,
      banks: banks, sellers21: sellers21,
      asOf: (g21.asOf || usd.asOf || payload.generatedAt || "").slice(0, 10),
      observedAt: g21.observedAt || g21.asOf || payload.generatedAt || "",
      fresh: (g21.freshness && g21.freshness.state) || "",
      staleFlag: !!(g21.freshness && g21.freshness.stale)
    };
  }
  var V = null;

  function setText(key, txt) {
    document.querySelectorAll('[data-live="' + key + '"]').forEach(function (el) { el.textContent = txt; });
  }
  function render() {
    V = derive(state.data);
    setText("g21", nf(V.g21, 2));
    setText("g24", nf(V.g24, 2));
    setText("g18", nf(V.g18, 2));
    setText("gpound", nf(V.gpound, 0));
    setText("world21", nf(V.world21, 2));
    setText("premium", (V.premium === null || !isFinite(V.premium)) ? "—" : nf(V.premium * 100, 1) + "%");
    (function () {
      var pr = V.premium, ar = document.documentElement.lang !== "en";
      if (pr === null || !isFinite(pr)) { setText("premium-plain", ar ? "مش متاح دلوقتي" : "not available right now"); return; }
      var mag = Math.abs(pr), extra = Math.round(3000 * mag), p = nf(mag * 100, 1) + "%";
      setText("premium-plain", ar
        ? (pr >= 0
            ? "الدهب في مصر أغلى بـ " + p + " من سعره في العالم. يعني كل 3,000 جنيه بتحطيها في دهب، فيها حوالي " + nf(extra, 0) + " جنيه زيادة على سعر المعدن."
            : "الدهب في مصر أرخص بـ " + p + " من سعره في العالم. يعني كل 3,000 جنيه بتحطيها في دهب، بتوفري حوالي " + nf(extra, 0) + " جنيه عن سعر المعدن.")
        : (pr >= 0
            ? "Gold in Egypt is " + p + " dearer than the world price. On every 3,000 EGP of gold, about " + nf(extra, 0) + " EGP goes on top of the metal price."
            : "Gold in Egypt is " + p + " cheaper than the world price. On every 3,000 EGP of gold, you save about " + nf(extra, 0) + " EGP against the metal price."));
    })();
    setText("usd", nf(V.usd, 2));
    setText("usdSell", nf(V.usdSell, 2));
    setText("usdBench", nf(V.usdBench, 2));
    renderHook();
    setText("lowAsk", nf(V.lowAsk, 2));
    setText("highBid", nf(V.highBid, 2));
    setText("bankGap", nf(V.bankGap, 2));
    setText("bankCount", nf(V.bankCount, 0));
    setText("sellerAsk", nf(V.sellerAsk, 2));
    setText("sellerBid", nf(V.sellerBid, 2));
    setText("sellerGap", nf(V.sellerGap, 2));
    setText("sellerCount", nf(V.sellerCount, 0));
    setText("asOf", V.asOf);
    renderFreshness();
    document.querySelectorAll("[data-stale]").forEach(function (el) {
      el.classList.toggle("stale", !state.live);
    });
    renderTables();
    calcAll();
  }

  // Freshness is a property of the data, not of the request. A 200 response
  // that carries a stale or empty payload is not live, and a baked snapshot is
  // never live.
  function freshnessState() {
    if (!state.live) return "saved";
    // The numbers on screen are the last live ones, but the page could not
    // reach the feed: say so instead of letting the clock imply a good check.
    if (state.failed) return "stale";
    if (!V || V.staleFlag || V.fresh === "stale") return "stale";
    return "live";
  }

  function pad2(n) { return (n < 10 ? "0" : "") + n; }
  function hhmm(t) {
    var d = t ? new Date(t) : null;
    if (!d || isNaN(d.getTime())) return "";
    return pad2(d.getHours()) + ":" + pad2(d.getMinutes());
  }

  function renderFreshness() {
    var kind = freshnessState(), when = (V && (V.observedAt || V.asOf)) || "";
    var stamp = when ? String(when).replace("T", " ").slice(0, 16) : "";
    var label = kind === "live"
      ? (LANG === "ar" ? "بيانات مباشرة" : "live data")
      : kind === "stale"
        ? (state.failed
          ? (LANG === "ar" ? "مش قادرين نحدّث دلوقتي" : "cannot refresh right now")
          : (LANG === "ar" ? "بيانات قديمة عند المصدر" : "stale at source"))
        : (LANG === "ar" ? "نسخة محفوظة" : "saved copy");
    var text = stamp ? label + " · " + stamp : label;
    var badge = document.getElementById("fresh-badge");
    if (badge) {
      badge.textContent = text;
      badge.className = "freshtag " + (kind === "live" ? "is-live" : kind === "stale" ? "is-stale" : "is-saved");
      badge.setAttribute("title", text);
    }
    // The source stamp only moves when the feed itself moves, which can be an
    // hour apart. The check time is what shows the page is still watching.
    var checked = state.checkedAt
      ? (state.failed ? (LANG === "ar" ? "آخر فحص ناجح " : "last good check ") : (LANG === "ar" ? "اتفحصت " : "checked ")) + hhmm(state.checkedAt)
      : "";
    setText("source", checked ? text + " · " + checked : text);
    document.documentElement.setAttribute("data-freshness", kind);
  }

  function renderHook() { try { extraCalc(); } catch (e) {} }

  function renderTables() {
    var banks = (V.banks || []).slice().sort(function (a, b) { return a.sell - b.sell; });
    var bt = document.getElementById("bank-rows");
    if (bt) {
      bt.innerHTML = banks.map(function (b, i) {
        var name = esc((LANG === "ar" && b.sellerAr) ? b.sellerAr : b.seller);
        return "<tr><td>" + (i + 1) + "</td><td>" + name + "</td><td class='num'>" + nf(b.buy, 2) +
               "</td><td class='num'>" + nf(b.sell, 2) + "</td><td class='num'>" + nf(b.sell - b.buy, 2) + "</td></tr>";
      }).join("");
    }
    var st = document.getElementById("seller-rows");
    if (st) {
      st.innerHTML = (V.sellers21 || []).slice().sort(function (a, b) { return a.sell - b.sell; }).map(function (s) {
        var name = esc((LANG === "ar" && s.sellerAr) ? s.sellerAr : s.seller);
        return "<tr><td>" + name + "</td><td class='num'>" + nf(s.buy, 2) + "</td><td class='num'>" + nf(s.sell, 2) +
               "</td><td class='num'>" + nf(s.sell - s.buy, 2) + "</td></tr>";
      }).join("");
    }
  }

  function val(id) { var el = document.getElementById(id); return el ? parseFloat(el.value) : NaN; }
  function put(id, txt) { var el = document.getElementById(id); if (el) el.textContent = txt; }
  var NO_PRICE_AR = "السعر مش متاح دلوقتي", NO_PRICE_EN = "no price right now";
  function noPrice() { return LANG === "ar" ? NO_PRICE_AR : NO_PRICE_EN; }

  function calcAll() {
    if (!V) {
      ["c-cost", "c-sell", "c-metal", "c-charge", "c-pergram", "c-pct", "c-best", "c-worst", "c-diff"].forEach(function (id) { put(id, noPrice()); });
      return;
    }
    var ask = V.sellerAsk || V.g21, bid = V.sellerBid || V.g21bid;
    // gold calculator
    var g = val("c-grams"), k = val("c-karat") || 21;
    if (!isNaN(g) && ask) {
      var gCost = g * ask * k / 21, gBack = g * (bid || ask) * k / 21;
      put("c-cost", nf(gCost, 0));
      put("c-sell", nf(gBack, 0));
      put("c-sentence", LANG === "ar"
        ? "لو اشتريتي " + nf(g, g % 1 ? 1 : 0) + " جرام عيار " + k + " النهاردة، هتدفعي حوالي " + nf(gCost, 0) + " جنيه، ولو بعتيهم على طول هتقبضي حوالي " + nf(gBack, 0) + " جنيه."
        : "If you buy " + nf(g, g % 1 ? 1 : 0) + " grams of " + k + "K today you pay about " + nf(gCost, 0) + " EGP, and selling them straight away gets you about " + nf(gBack, 0) + " EGP.");
    }
    // making charge checker
    var q = val("c-quote"), mg = val("c-mgrams"), mk = val("c-mkarat") || 21;
    if (!isNaN(q) && !isNaN(mg) && ask) {
      var metal = mg * ask * mk / 21, charge = q - metal;
      put("c-metal", nf(metal, 0));
      put("c-charge", nf(charge, 0));
      put("c-pergram", nf(charge / mg, 2));
      put("c-pct", metal ? pct(charge / metal, 1) : "—");
      put("c-verdict", mcVerdict(metal ? charge / metal : null));
      var share = metal ? Math.abs(charge / metal) : null, shareTxt = share === null ? "—" : nf(share * 100, 1) + "%";
      put("c-mc-sentence", LANG === "ar"
        ? (charge >= 0
            ? "المحل طالب " + nf(q, 0) + " جنيه، والمعدن اللي في القطعة قيمته " + nf(metal, 0) + " جنيه، يعني المصنعية " + nf(charge, 0) + " جنيه، حوالي " + shareTxt + " من تمن المعدن."
            : "المحل طالب " + nf(q, 0) + " جنيه، والمعدن اللي في القطعة قيمته " + nf(metal, 0) + " جنيه، يعني السعر أقل من تمن المعدن بـ " + nf(-charge, 0) + " جنيه. ده مش طبيعي، راجعي الوزن والعيار.")
        : (charge >= 0
            ? "The shop wants " + nf(q, 0) + " EGP and the metal inside is worth " + nf(metal, 0) + " EGP, so the making charge is " + nf(charge, 0) + " EGP, about " + shareTxt + " of the metal price."
            : "The shop wants " + nf(q, 0) + " EGP while the metal inside is worth " + nf(metal, 0) + " EGP, which is " + nf(-charge, 0) + " EGP below the metal value. That is unusual: check the weight and karat."));
    }
    extraCalc();
    // dollar calculator
    var d = val("c-dollars");
    if (!isNaN(d) && V.lowAsk && V.highAsk) {
      // both legs are the price you pay to buy dollars, so the comparison is like for like
      put("c-best", nf(d * V.lowAsk, 0));
      put("c-worst", nf(d * V.highAsk, 0));
      put("c-diff", nf(d * (V.highAsk - V.lowAsk), 0));
    }
  }


  var HIST = window.SABIKA_HISTORY || [];

  function dailyMap() {
    var m0 = {}, fr = state.fileRows || {};
    for (var k in fr) { if (fr[k] != null) m0[k] = fr[k]; }
    var list = (state.data && state.data.assets) || [], a = null;
    for (var i = 0; i < list.length; i++) { if (list[i].slug === "gold-21k") { a = list[i]; break; } }
    var m = m0;
    ((a && a.series) || []).forEach(function (r) { if (r && r.date) m[r.date] = (r.sellLo != null ? r.sellLo : r.bench); });
    return m;
  }

  function priceFor(dateStr, k) {
    if (!dateStr) return null;
    var dm = dailyMap(), v = dm[dateStr];
    if (v != null) return { p: v * k / 21, res: "daily", d: dateStr };
    var row = null;
    for (var i = 0; i < HIST.length; i++) { if (HIST[i].d <= dateStr) row = HIST[i]; else break; }
    if (!row) return null;
    return { p: row.g21 * k / 21, res: "month", d: row.d };
  }

  function mcVerdict(p) {
    var t;
    if (p == null || isNaN(p)) t = ["\u2014", "\u2014"];
    else if (p < 0.005) t = ["\u0645\u0634 \u0645\u062d\u0633\u0648\u0628\u0629", "not included"];
    else if (p < 0.04) t = ["\u0645\u0646\u062e\u0641\u0636\u0629", "low"];
    else if (p <= 0.07) t = ["\u0645\u0639\u062a\u0627\u062f\u0629", "typical"];
    else if (p <= 0.10) t = ["\u0623\u0639\u0644\u0649 \u0645\u0646 \u0627\u0644\u0645\u0639\u062a\u0627\u062f", "above typical"];
    else t = ["\u0645\u0631\u062a\u0641\u0639\u0629", "high"];
    return LANG === "ar" ? t[0] : t[1];
  }

  function moveVerdict(p) {
    if (p == null || isNaN(p)) return "\u2014";
    if (p > 0.005) return LANG === "ar" ? "\u063a\u0644\u064a" : "up";
    if (p < -0.005) return LANG === "ar" ? "\u0631\u062e\u0635" : "down";
    return LANG === "ar" ? "\u062b\u0627\u0628\u062a \u062a\u0642\u0631\u064a\u0628\u064b\u0627" : "flat";
  }

  function rangeCompare() {
    var f = document.getElementById("r-from"), t = document.getElementById("r-to");
    if (!f || !t) return;
    var a = priceFor(f.value, 21), b = priceFor(t.value, 21);
    if (!a || !b) { put("r-pct", "\u2014"); put("r-abs", "\u2014"); put("r-verdict", "\u2014"); return; }
    var abs = b.p - a.p, pc = a.p ? abs / a.p : null;
    put("r-pct", pct(pc, 1));
    put("r-abs", nf(abs, 0));
    put("r-verdict", moveVerdict(pc));
    var res = document.getElementById("r-res");
    if (res) {
      var how = (a.res === "daily" && b.res === "daily")
        ? (LANG === "ar" ? "\u062f\u0642\u0629 \u064a\u0648\u0645\u064a\u0629 \u0645\u0646 \u0633\u0644\u0633\u0644\u0629 \u062f\u0644\u064a\u0644\u0643." : "daily resolution from the Daleelak series.")
        : (LANG === "ar" ? "\u0646\u0647\u0627\u064a\u0629 \u0634\u0647\u0631: " + a.d + " \u0625\u0644\u0649 " + b.d : "month-end closes: " + a.d + " to " + b.d);
      res.setAttribute("data-ar", how); res.setAttribute("data-en", how);
      res.textContent = how;
    }
  }

  function buySell() {
    var bd = document.getElementById("sb-buy-date"), sd = document.getElementById("sb-sell-date");
    if (!bd || !sd) return;
    var k = val("sb-karat") || 21, g = val("sb-grams");
    var a = priceFor(bd.value, k), b = priceFor(sd.value, k);
    var bpi = document.getElementById("sb-buy-price"), spi = document.getElementById("sb-sell-price");
    if (a && !bpi.dataset.dirty) bpi.value = Math.round(a.p);
    if (b && !spi.dataset.dirty) spi.value = Math.round(b.p);
    var bp = val("sb-buy-price"), sp = val("sb-sell-price");
    if (!a || !b || isNaN(bp) || isNaN(sp) || !g) return;
    var metalBuy = a.p * g, paid = bp * g, mc = (bp - a.p) * g, mcp = a.p ? (bp - a.p) / a.p : null;
    var metalSell = b.p * g, got = sp * g, profit = (sp - bp) * g, pp = bp ? (sp / bp - 1) : null;
    put("sb-metal-buy", nf(metalBuy, 0));
    put("sb-paid", nf(paid, 0));
    put("sb-mc", nf(mc, 0));
    put("sb-mcpct", pct(mcp, 1));
    put("sb-metal-sell", nf(metalSell, 0));
    put("sb-got", nf(got, 0));
    put("sb-profit", (profit > 0 ? "+" : "") + nf(profit, 0));
    put("sb-profitpct", pct(pp, 1));
    put("sb-verdict", mcVerdict(mcp));
    put("sb-sentence", LANG === "ar"
      ? "لو اشتريتي " + nf(g, g % 1 ? 1 : 0) + " جرام بـ " + nf(bp, 0) + " جنيه في الجرام وبعتيها بـ " + nf(sp, 0) + " جنيه، " + (profit >= 0 ? "كسبتي " : "خسرتي ") + nf(Math.abs(profit), 0) + " جنيه، يعني " + nf(Math.abs(pp) * 100, 1) + "% من اللي دفعتيها."
      : "If you bought " + nf(g, g % 1 ? 1 : 0) + " grams at " + nf(bp, 0) + " EGP per gram and sold at " + nf(sp, 0) + ", you " + (profit >= 0 ? "made " : "lost ") + nf(Math.abs(profit), 0) + " EGP, about " + nf(Math.abs(pp) * 100, 1) + "% of what you paid.");
  }

  function dailyWindow() {
    var list = (state.data && state.data.assets) || [], a = null;
    for (var i = 0; i < list.length; i++) { if (list[i].slug === "gold-21k") { a = list[i]; break; } }
    var s = (a && a.series) || [];
    if (s.length < 2) return;
    var f = s[0], l = s[s.length - 1], p0 = f.sellLo, p1 = l.sellLo;
    if (p0 == null || p1 == null) return;
    put("d-from", f.date); put("d-to", l.date);
    put("d-pct", pct(p1 / p0 - 1, 1));
    put("d-abs", nf(p1 - p0, 0));
  }

  function fxRate() { return (V && V.usd) || null; }

  function amountCalc() {
    var amt = val("am-amount"), curEl = document.getElementById("am-cur");
    if (!amt || isNaN(amt)) return;
    var cur = curEl ? curEl.value : "EGP";
    var k = val("am-karat") || 21;
    var mcEl = document.getElementById("am-mc");
    var mc = mcEl ? parseFloat(mcEl.value) : 0;
    var fx = fxRate();
    var egp = cur === "USD" ? (fx ? amt * fx : NaN) : amt;
    if (isNaN(egp)) return;
    var p = priceFor(null, k);
    var base = (V && V.g21) ? V.g21 * k / 21 : null;
    if (!base) return;
    var ppu = base * (1 + mc);
    var grams = egp / ppu;
    put("am-grams", nf(grams, 2));
    put("am-ppu", nf(ppu, 0));
    put("am-fx", cur === "USD" ? nf(fx, 2) : "\u2014");
    put("am-i1", nf(Math.floor(grams), 0));
    put("am-i5", nf(Math.floor(grams / 5), 0));
    put("am-i10", nf(Math.floor(grams / 10), 0));
    put("am-ip", nf(Math.floor(grams / 8), 0));
  }

  function bullionCalc() {
    var gEl = document.getElementById("bl-g");
    if (!gEl) return;
    var g = parseFloat(gEl.value), k = val("bl-k") || 24;
    var mcEl = document.getElementById("bl-mc");
    var mc = mcEl ? parseFloat(mcEl.value) : 0;
    if (!V || !V.g21) return;
    var ppu = V.g21 * k / 21;
    var metal = ppu * g, total = metal * (1 + mc);
    put("bl-metal", nf(metal, 0));
    put("bl-total", nf(total, 0));
    put("bl-ppu", nf(ppu, 0));
  }

  function rangeAmount() {
    var amtEl = document.getElementById("r-amount");
    if (!amtEl) return;
    var amt = parseFloat(amtEl.value);
    var f = document.getElementById("r-from"), t = document.getElementById("r-to");
    if (!f || !t || !amt) { put("r-amt-start", "\u2014"); put("r-amt-end", "\u2014"); put("r-amt-gain", "\u2014"); return; }
    var a = priceFor(f.value, 21), b = priceFor(t.value, 21);
    if (!a || !b || !a.p) { put("r-amt-start", "\u2014"); put("r-amt-end", "\u2014"); put("r-amt-gain", "\u2014"); return; }
    var end = amt * (b.p / a.p), gain = end - amt;
    put("r-amt-start", nf(amt, 0));
    put("r-amt-end", nf(end, 0));
    put("r-amt-gain", (gain > 0 ? "+" : "") + nf(gain, 0) + " (" + pct(gain / amt, 1) + ")");
    put("r-sentence", LANG === "ar"
      ? "لو حطيتي " + nf(amt, 0) + " جنيه في دهب يوم " + f.value + " وبعتيها يوم " + t.value + "، " + (gain >= 0 ? "كسبتي " : "خسرتي ") + nf(Math.abs(gain), 0) + " جنيه، يعني " + nf(Math.abs(gain / amt) * 100, 1) + "% من الفلوس اللي حطيتيها."
      : "If you put " + nf(amt, 0) + " EGP into gold on " + f.value + " and sold on " + t.value + ", you " + (gain >= 0 ? "made " : "lost ") + nf(Math.abs(gain), 0) + " EGP, about " + nf(Math.abs(gain / amt) * 100, 1) + "% of what you put in.");
  }


  function loadNews() {
    var card = document.getElementById("news-card"), list = document.getElementById("news-list");
    if (!card || !list) return;
    fetch("/data/news.json", { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("news " + r.status); return r.json(); })
      .then(function (d) {
        var items = (d && d.items) || [];
        if (!items.length) { card.style.display = "none"; return; }
        list.innerHTML = items.map(function (it) {
          var a = document.createElement("a");
          a.href = it.link; a.target = "_blank"; a.rel = "noopener nofollow";
          a.style.cssText = "color:var(--gold);font-size:13.5px;line-height:1.7;text-decoration:none";
          a.textContent = it.title;
          var w = document.createElement("div");
          w.style.cssText = "display:flex;gap:10px;align-items:baseline;justify-content:space-between;border-bottom:1px solid rgba(255,255,255,.06);padding-bottom:8px";
          var dt = document.createElement("span");
          dt.style.cssText = "color:#9a9a9a;font-size:11.5px;white-space:nowrap";
          dt.textContent = it.source || "";
          w.appendChild(a); w.appendChild(dt);
          return w.outerHTML;
        }).join("");
        card.style.display = "";
      })
      .catch(function () { card.style.display = "none"; });
  }

  function extraCalc() { rangeCompare(); buySell(); dailyWindow(); amountCalc(); bullionCalc(); rangeAmount(); }

  function isDark() { return document.documentElement.getAttribute("data-theme") === "dark"; }

  function paintThemeBtn() {
    var btn = document.getElementById("theme-btn");
    if (!btn) return;
    var ar = document.documentElement.lang !== "en", dark = isDark();
    btn.setAttribute("aria-pressed", dark ? "true" : "false");
    btn.textContent = dark ? (ar ? "نهاري" : "Light") : (ar ? "ليلي" : "Dark");
    btn.setAttribute("data-ar", dark ? "نهاري" : "ليلي");
    btn.setAttribute("data-en", dark ? "Light" : "Dark");
    btn.setAttribute("aria-label", ar
      ? (dark ? "رجّع الوضع النهاري" : "شغّل الوضع الليلي")
      : (dark ? "Switch to light mode" : "Switch to dark mode"));
  }

  function applyTheme(dark) {
    var root = document.documentElement;
    if (dark) root.setAttribute("data-theme", "dark"); else root.removeAttribute("data-theme");
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", dark ? "#0A0B0D" : "#F6F2E9");
    try { localStorage.setItem("sabika-theme", dark ? "dark" : "light"); } catch (e) {}
    paintThemeBtn();
  }

  function bindTheme() {
    var btn = document.getElementById("theme-btn");
    paintThemeBtn();
    if (!btn || btn.dataset.bound) return;
    btn.dataset.bound = "1";
    btn.addEventListener("click", function () { applyTheme(!isDark()); });
  }

  function applyLang(lang) {
    LANG = lang;
    localStorage.setItem("sabika-lang", lang);
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-ar]").forEach(function (el) {
      var t = el.getAttribute("data-" + lang);
      if (t !== null) el.textContent = t;
    });
    document.querySelectorAll("[data-ar-html]").forEach(function (el) {
      var t = el.getAttribute("data-" + lang + "-html");
      if (t !== null) el.innerHTML = t;
    });
    document.querySelectorAll(".lang button").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.dataset.lang === lang));
    });
    paintThemeBtn();
    document.querySelectorAll("[dir]").forEach(function (el) {
      if (el.classList.contains("ar") || el.hasAttribute("data-ar")) el.dir = lang === "ar" ? "rtl" : "ltr";
    });
    if (state.data) render();
  }

  function loadDaily(done) {
    fetch("/data/daily.csv", { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("daily " + r.status); return r.text(); })
      .then(function (txt) {
        var lines = txt.trim().split(/\r?\n/), head = lines.shift().split(",");
        var di = head.indexOf("date"), si = head.indexOf("g21_sell"), out = {};
        lines.forEach(function (ln) {
          var c = ln.split(",");
          var d = c[di], v = parseFloat(c[si]);
          if (d && !isNaN(v)) out[d] = v;
        });
        state.fileRows = out;
      })
      .catch(function () { state.fileRows = {}; })
      .then(done);
  }

  // Every load asks the feed for its current numbers. A cached copy is only
  // used to paint something instantly while that request is in flight; it never
  // replaces the request, so a reload can never freeze the page on old numbers.
  var seq = 0;
  function load(force) {
    var mine = ++seq;
    if (!state.data && !force) {
      var cached = null;
      try { cached = JSON.parse(sessionStorage.getItem("sabika-feed") || "null"); } catch (e) {}
      if (cached && cached.t && Date.now() - cached.t < TTL && hasAssets(cached.d)) {
        state.data = cached.d; state.live = true; render();
      }
    }
    // Revalidating lets the feed answer 304 when nothing moved, so a one minute
    // tick costs a header round trip, not another copy of the payload.
    fetchJSON(FEED, { timeout: 8000, tries: 2, cache: "no-cache" })
      .then(function (d) {
        if (mine !== seq) return;
        if (!hasAssets(d)) throw new Error("feed payload has no assets");
        state.data = d; state.live = true; state.failed = false; state.checkedAt = Date.now();
        try { sessionStorage.setItem("sabika-feed", JSON.stringify({ t: Date.now(), d: d })); } catch (e) {}
        render();
      })
      .catch(function () {
        if (mine !== seq) return;
        // A failed refresh keeps the live numbers already on screen. Only a page
        // with nothing live at all falls back to the saved copy.
        if (state.live && state.data) { state.failed = true; renderFreshness(); return; }
        if (SNAP) { state.data = SNAP; state.live = false; render(); }
        else { document.documentElement.setAttribute("data-freshness", "none"); }
      });
  }

  // Keeps the numbers moving while the page is open, and stops the moment it is
  // not being looked at: a hidden tab makes no requests at all.
  var ticker = null;
  function startTicker() {
    if (ticker) return;
    ticker = setInterval(function () {
      if (!document.hidden) load(true);
    }, REFRESH_MS);
  }
  function stopTicker() {
    if (ticker) { clearInterval(ticker); ticker = null; }
  }

  document.addEventListener("DOMContentLoaded", function () {
    applyLang(LANG);
    bindTheme();
    document.querySelectorAll(".lang button").forEach(function (b) {
      b.addEventListener("click", function () { applyLang(b.dataset.lang); });
    });
    ["sb-buy-price", "sb-sell-price"].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.addEventListener("input", function () { el.dataset.dirty = "1"; });
    });
    document.querySelectorAll(".calc input,.calc select").forEach(function (el) {
      el.addEventListener("input", calcAll);
      el.addEventListener("change", calcAll);
    });
    ["r-from", "r-to", "r-amount", "sb-buy-date", "sb-sell-date", "sb-karat", "am-amount", "am-cur", "am-karat", "am-mc", "bl-g", "bl-k", "bl-mc"].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) { el.addEventListener("change", extraCalc); el.addEventListener("input", extraCalc); }
    });
    extraCalc();
    loadNews();
    // The feed must not wait behind the daily file: a slow CSV used to leave the
    // whole page on placeholders.
    loadDaily(function () { extraCalc(); });
    load();
    startTicker();
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) { stopTicker(); }
      else { load(true); startTicker(); }
    });
    window.addEventListener("online", function () { load(true); });
  });
})();
