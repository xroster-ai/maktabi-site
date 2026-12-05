// Language (French / Arabic) and the download button that matches the visitor's computer. No cookies, no tracking.
(function () {
  var root = document.documentElement;
  function setLang(l) {
    root.lang = l; root.dir = l === "ar" ? "rtl" : "ltr";
    try { localStorage.setItem("maktabi-lang", l); } catch (e) {}
  }
  var saved = null;
  try { saved = localStorage.getItem("maktabi-lang"); } catch (e) {}
  setLang(saved || ((navigator.language || "").toLowerCase().indexOf("ar") === 0 ? "ar" : "fr"));
  document.querySelectorAll("[data-lang-toggle]").forEach(function (b) {
    b.addEventListener("click", function () { setLang(root.lang === "ar" ? "fr" : "ar"); });
  });
  var ua = navigator.userAgent || "";
  var mine = /Windows/.test(ua) ? "win" : /Macintosh|Mac OS X/.test(ua) ? "mac" : "";
  if (mine) {
    var b = document.querySelector('[data-dl="' + mine + '"]');
    if (b) { b.classList.add("is-yours"); b.parentNode.insertBefore(b, b.parentNode.firstChild); }
  }
})();
