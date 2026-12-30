// ============================================================================================================
// OFFRE MAKTABI — the ONLY place where the price and the buy link are written. Change them here, nothing else.
//   buyUrl:  the Stripe Payment Link. Empty ""  => the button stays « Demander un devis » (e-mail).
//   price:   price of the licence with its included computers. null => « Prix communiqué sur demande ».
// The page opens the link in the same tab. No Stripe script and no cookie on maktabi.org.
// ============================================================================================================
var OFFER = {
  buyUrl: "https://buy.stripe.com/cNibJ3fp22r12WP5PX73G01",
  currency: "USD",            // shown after the amounts
  taxesIncluded: true,        // adds « taxes incluses (TTC) » next to the prices
  price: 660,                 // one-time, taxes included, for the computers included below
  includedComputers: 3,
  extraComputerPrice: 66,     // each additional computer, one-time, taxes included
  maxComputers: 20,           // most computers that can be bought on the payment page
  updateYears: 2              // updates included
};

// Language (FR / AR), frosted header on scroll, the download matching the visitor's computer, the offer, the gallery.
// No cookies, no tracking.
(function () {
  var root = document.documentElement;
  function setLang(l) {                       // the first choice is made by lang.js, before the page is drawn
    if (window.maktabiSetLang) window.maktabiSetLang(l); else { root.lang = l; root.dir = l === "ar" ? "rtl" : "ltr"; }
    document.querySelectorAll("[data-lang]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.lang === l)); });
  }
  setLang(root.lang === "ar" ? "ar" : root.lang === "en" ? "en" : "fr");
  document.querySelectorAll("[data-lang]").forEach(function (b) { b.addEventListener("click", function () { setLang(b.dataset.lang); }); });
  var header = document.querySelector(".site-header");
  function onScroll() { if (header) header.classList.toggle("scrolled", window.scrollY > 8); }
  window.addEventListener("scroll", onScroll, { passive: true }); onScroll();
  var ua = navigator.userAgent || "";
  var mine = /Windows/.test(ua) ? "win" : /Macintosh|Mac OS X/.test(ua) ? "mac" : "";
  if (mine) {
    var c = document.querySelector('[data-dl="' + mine + '"]');
    if (c) { c.classList.add("is-yours"); c.parentNode.insertBefore(c, c.parentNode.firstChild); }
  }

  // ---- Offer (from OFFER above). Without JavaScript the page shows « Prix communiqué sur demande » and an e-mail link.
  function q(sel) { return document.querySelector('[data-offer="' + sel + '"]'); }
  // amounts are isolated left-to-right (U+2066 … U+2069) so that « 792 USD » keeps its order inside Arabic text
  function amount(n) { return "\u2066" + String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "\u202f") + "\u00a0" + OFFER.currency + "\u2069"; }
  function ttc(n, lang) { return amount(n) + (OFFER.taxesIncluded ? (lang === "ar" ? " شاملة للضرائب" : lang === "en" ? " tax incl." : " TTC") : ""); }
  function both(el, fr, ar, en) {
    if (!el) return;
    el.textContent = "";
    var a = document.createElement("span"); a.className = "fr"; a.textContent = fr;
    var b = document.createElement("span"); b.className = "ar"; b.textContent = ar;
    el.appendChild(a); el.appendChild(b);
    if (en != null) { var c = document.createElement("span"); c.className = "en"; c.textContent = en; el.appendChild(c); }
  }
  if (typeof OFFER.price === "number") {
    var price = q("price");
    price.textContent = "";
    var num = document.createElement("bdi"); num.className = "num"; num.dir = "ltr"; num.textContent = amount(OFFER.price);
    price.appendChild(num);
    if (OFFER.taxesIncluded) {
      var t = document.createElement("span"); t.className = "price-tax";
      both(t, "taxes incluses (TTC)", "شاملة للضرائب", "taxes included");
      price.appendChild(t);
    }
    var n = OFFER.includedComputers;
    both(q("seats"), "Licence perpétuelle · " + n + " ordinateurs inclus · paiement unique",
         "ترخيص دائم · " + n + " حواسيب مشمولة · أداء مرة واحدة",
         "Perpetual licence · " + n + " computers included · one-time payment");
    if (OFFER.extraComputerPrice) {
      var ex = 5, total = OFFER.price + (ex - n) * OFFER.extraComputerPrice;
      both(q("extra"), "+\u00a0" + ttc(OFFER.extraComputerPrice, "fr") + " par ordinateur supplémentaire, jusqu'à " + OFFER.maxComputers +
           " ordinateurs. Exemple : " + ex + " ordinateurs = " + ttc(total, "fr") + ".",
           "+\u00a0" + ttc(OFFER.extraComputerPrice, "ar") + " عن كل حاسوب إضافي، إلى غاية " + OFFER.maxComputers +
           " حاسوباً. مثال: " + ex + " حواسيب = " + ttc(total, "ar") + ".",
           "+\u00a0" + ttc(OFFER.extraComputerPrice, "en") + " per additional computer, up to " + OFFER.maxComputers +
           " computers. Example: " + ex + " computers = " + ttc(total, "en"));   // ttc already ends with "incl." — no extra period
    }
  }
  if (OFFER.updateYears) {
    var y = OFFER.updateYears;
    var fr = q("updates-fr"), ar = q("updates-ar"), en = q("updates-en");
    if (fr) fr.textContent = "Mises à jour incluses pendant " + y + " ans";
    if (ar) ar.textContent = y === 2 ? "التحديثات مشمولة لمدة سنتين" : "التحديثات مشمولة لمدة " + y + " سنوات";
    if (en) en.textContent = "Updates included for " + y + (y === 1 ? " year" : " years");
  }
  var buy = q("buy");
  if (buy && /^https:\/\//.test(OFFER.buyUrl)) {
    buy.href = OFFER.buyUrl;
    buy.rel = "external noopener";
    var bf = q("buy-fr"), ba = q("buy-ar"), be = q("buy-en");
    if (bf) bf.textContent = "Acheter la licence";
    if (ba) ba.textContent = "شراء الترخيص";
    if (be) be.textContent = "Buy the licence";
    var note = q("note");
    if (note) note.hidden = false;
  }

  // ---- Gallery: previous / next buttons and the current screen in the list of names (the list works without JS).
  var track = document.querySelector("[data-gallery]");
  if (track) {
    var slides = [].slice.call(track.children);
    var tabs = [].slice.call(document.querySelectorAll(".g-tabs a"));
    var buttons = document.querySelector(".g-buttons");
    if (buttons) buttons.hidden = false;
    function current() {
      var r = track.getBoundingClientRect(), mid = r.left + r.width / 2, best = 0, d = Infinity;
      slides.forEach(function (s, i) { var b = s.getBoundingClientRect(), x = Math.abs(b.left + b.width / 2 - mid); if (x < d) { d = x; best = i; } });
      return best;
    }
    function go(i) {
      i = Math.max(0, Math.min(slides.length - 1, i));
      var s = slides[i], r = track.getBoundingClientRect(), b = s.getBoundingClientRect();
      track.scrollBy({ left: b.left - r.left, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    }
    function mark() {
      var i = current();
      tabs.forEach(function (t, k) { if (k === i) t.setAttribute("aria-current", "true"); else t.removeAttribute("aria-current"); });
    }
    document.querySelectorAll("[data-g]").forEach(function (b) {
      b.addEventListener("click", function () { go(current() + (b.dataset.g === "next" ? 1 : -1)); });
    });
    tabs.forEach(function (t, k) {
      t.addEventListener("click", function (e) { e.preventDefault(); go(k); track.focus({ preventScroll: true });
        var top = track.getBoundingClientRect().top; if (top < 0 || top > innerHeight * .6) track.scrollIntoView({ block: "center" }); });
    });
    var timer = null;
    track.addEventListener("scroll", function () { clearTimeout(timer); timer = setTimeout(mark, 80); }, { passive: true });
    mark();
  }
})();
