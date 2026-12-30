// Runs before the page is drawn (not deferred), so the page appears directly in the chosen language: no shift, and
// only that language's screenshots are downloaded. No cookies: the choice is kept in this browser's localStorage.
(function () {
  var root = document.documentElement;
  function allowed(l) { return l === "fr" || l === "ar" || l === "en"; }   // only these three
  window.maktabiSetLang = function (l) {
    if (!allowed(l)) l = "fr";
    root.lang = l; root.dir = l === "ar" ? "rtl" : "ltr";   // Arabic is RTL; French and English are LTR
    try { localStorage.setItem("maktabi-lang", l); } catch (e) {}
  };
  var saved = null;
  try { saved = localStorage.getItem("maktabi-lang"); } catch (e) {}
  var nav = (navigator.language || "").toLowerCase();
  var fromNav = nav.indexOf("ar") === 0 ? "ar" : nav.indexOf("en") === 0 ? "en" : "fr";  // else French (Morocco default)
  var l = (saved && allowed(saved)) ? saved : fromNav;
  root.lang = l; root.dir = l === "ar" ? "rtl" : "ltr";
})();
