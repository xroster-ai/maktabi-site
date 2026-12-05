// Language (FR / AR), frosted header on scroll, the download matching the visitor's computer. No cookies, no tracking.
(function () {
  var root = document.documentElement;
  function setLang(l) {
    root.lang = l; root.dir = l === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-lang]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.lang === l)); });
    try { localStorage.setItem("maktabi-lang", l); } catch (e) {}
  }
  var saved = null;
  try { saved = localStorage.getItem("maktabi-lang"); } catch (e) {}
  setLang(saved || ((navigator.language || "").toLowerCase().indexOf("ar") === 0 ? "ar" : "fr"));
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
})();
