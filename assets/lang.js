// Runs before the page is drawn (not deferred), so the page appears directly in the chosen language: no shift, and
// only that language's screenshots are downloaded. No cookies: the choice is kept in this browser's localStorage.
(function () {
  var root = document.documentElement;
  window.maktabiSetLang = function (l) {
    root.lang = l; root.dir = l === "ar" ? "rtl" : "ltr";
    try { localStorage.setItem("maktabi-lang", l); } catch (e) {}
  };
  var saved = null;
  try { saved = localStorage.getItem("maktabi-lang"); } catch (e) {}
  var l = saved || ((navigator.language || "").toLowerCase().indexOf("ar") === 0 ? "ar" : "fr");
  root.lang = l; root.dir = l === "ar" ? "rtl" : "ltr";
})();
