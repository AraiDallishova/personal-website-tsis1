/* Arai Dalishova — site behaviour.
   Language switching, mobile menu, active-section highlight, reveal-on-scroll,
   copy-email with feedback, portrait fallback. No external requests, no innerHTML. */
(function () {
  "use strict";

  var SUPPORTED = ["kk", "ru", "en"];
  var STORAGE_KEY = "site-lang";
  var dict = window.I18N || {};
  var root = document.documentElement;
  var currentLang = "kk";

  root.classList.add("js");

  /* ---------- storage (may be blocked: private mode, strict settings) ---------- */
  function readStored() {
    try { return window.localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }
  function store(lang) {
    try { window.localStorage.setItem(STORAGE_KEY, lang); } catch (e) { /* ignore */ }
  }

  function t(key) {
    var pack = dict[currentLang] || {};
    if (Object.prototype.hasOwnProperty.call(pack, key)) return pack[key];
    var fallback = dict.kk || {};
    return Object.prototype.hasOwnProperty.call(fallback, key) ? fallback[key] : null;
  }

  function pickInitialLang() {
    var fromUrl = new URLSearchParams(window.location.search).get("lang");
    if (fromUrl && SUPPORTED.indexOf(fromUrl) !== -1) return fromUrl;
    var saved = readStored();
    if (saved && SUPPORTED.indexOf(saved) !== -1) return saved;
    var nav = (navigator.language || "").toLowerCase();
    if (nav.indexOf("ru") === 0) return "ru";
    if (nav.indexOf("en") === 0) return "en";
    return "kk";
  }

  /* ---------- apply a language to every tagged node ---------- */
  function applyLanguage(lang, persist) {
    if (SUPPORTED.indexOf(lang) === -1 || !dict[lang]) return;
    currentLang = lang;
    root.setAttribute("lang", lang);

    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      var value = t(el.getAttribute("data-i18n"));
      if (value !== null) el.textContent = value;
    });

    document.querySelectorAll("[data-i18n-attr]").forEach(function (el) {
      el.getAttribute("data-i18n-attr").split(";").forEach(function (pair) {
        var parts = pair.split(":");
        if (parts.length !== 2) return;
        var value = t(parts[1].trim());
        if (value !== null) el.setAttribute(parts[0].trim(), value);
      });
    });

    document.querySelectorAll(".lang-switch button").forEach(function (btn) {
      btn.setAttribute("aria-pressed", String(btn.getAttribute("data-lang") === lang));
    });

    syncMenuLabel();
    if (persist) store(lang);
  }

  /* ---------- mobile menu ---------- */
  var toggle = document.querySelector(".menu-toggle");
  var nav = document.getElementById("main-nav");

  function isMenuOpen() { return toggle && toggle.getAttribute("aria-expanded") === "true"; }
  function syncMenuLabel() {
    if (!toggle) return;
    var label = t(isMenuOpen() ? "nav.close" : "nav.menu");
    if (label) toggle.setAttribute("aria-label", label);
  }
  function setMenu(open) {
    if (!toggle || !nav) return;
    toggle.setAttribute("aria-expanded", String(open));
    nav.classList.toggle("is-open", open);
    syncMenuLabel();
  }

  if (toggle && nav) {
    toggle.addEventListener("click", function () { setMenu(!isMenuOpen()); });
    nav.addEventListener("click", function (e) {
      if (e.target.closest("a")) setMenu(false);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && isMenuOpen()) { setMenu(false); toggle.focus(); }
    });
    document.addEventListener("click", function (e) {
      if (isMenuOpen() && !nav.contains(e.target) && !toggle.contains(e.target)) setMenu(false);
    });
  }

  /* ---------- language buttons ---------- */
  document.querySelectorAll(".lang-switch button").forEach(function (btn) {
    btn.addEventListener("click", function () { applyLanguage(btn.getAttribute("data-lang"), true); });
  });

  /* ---------- header shadow + active nav link ---------- */
  var header = document.querySelector(".site-header");
  function onScroll() { if (header) header.classList.toggle("is-scrolled", window.scrollY > 8); }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ---------- section switcher: one section at a time ---------- */
  var sections = Array.prototype.slice.call(document.querySelectorAll("main > section[id]"));
  var ids = sections.map(function (s) { return s.id; });
  var navLinks = Array.prototype.slice.call(document.querySelectorAll(".main-nav a[href^='#']"));
  var currentId = null;

  function showSection(id, moveFocus) {
    if (ids.indexOf(id) === -1) id = ids[0];
    var changed = id !== currentId;
    currentId = id;
    sections.forEach(function (s) {
      var on = s.id === id;
      s.hidden = !on;
      s.classList.toggle("is-current", on);
    });
    navLinks.forEach(function (a) {
      var on = a.getAttribute("href") === "#" + id;
      a.classList.toggle("is-active", on);
      if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    if (!changed) return;
    var current = document.getElementById(id);
    current.querySelectorAll(".reveal").forEach(function (el, i) {
      el.classList.remove("is-visible");
      el.style.transitionDelay = Math.min(i * 70, 560) + "ms";
      window.requestAnimationFrame(function () { window.requestAnimationFrame(function () { el.classList.add("is-visible"); }); });
    });
    window.scrollTo({ top: 0, behavior: "instant" });
    if (moveFocus) {
      var heading = current.querySelector("h2") || current.querySelector(".hero-title");
      if (heading) { heading.setAttribute("tabindex", "-1"); heading.focus({ preventScroll: true }); }
    }
  }

  var topicLinks = Array.prototype.slice.call(document.querySelectorAll(".topics a"));
  var flashTimer;

  function goToTopic(target) {
    var section = target.closest("main > section[id]");
    if (!section) return false;
    showSection(section.id, false);
    topicLinks.forEach(function (a) {
      var on = a.getAttribute("href") === "#" + target.id;
      a.classList.toggle("is-active", on);
      if (on) { a.setAttribute("aria-current", "location"); a.scrollIntoView({ block: "nearest", inline: "center" }); }
      else a.removeAttribute("aria-current");
    });
    target.classList.add("is-visible");
    window.requestAnimationFrame(function () {
      target.scrollIntoView({ block: "start" });
      target.setAttribute("tabindex", "-1");
      target.focus({ preventScroll: true });
      target.classList.remove("is-flash");
      void target.offsetWidth;
      target.classList.add("is-flash");
      window.clearTimeout(flashTimer);
      flashTimer = window.setTimeout(function () { target.classList.remove("is-flash"); }, 1600);
    });
    return true;
  }

  function route(hash, initial) {
    if (ids.indexOf(hash) !== -1) {
      topicLinks.forEach(function (a) { a.classList.remove("is-active"); a.removeAttribute("aria-current"); });
      showSection(hash, !initial);
      return;
    }
    var target = hash && document.getElementById(hash);
    if (target && goToTopic(target)) return;
    if (initial) showSection(ids[0], false);
  }

  if (sections.length) {
    root.classList.add("pages");
    route(window.location.hash.slice(1), true);
    window.addEventListener("hashchange", function () { route(window.location.hash.slice(1), false); });
    topicLinks.forEach(function (a) {
      a.addEventListener("click", function (e) {
        if (a.getAttribute("href") === window.location.hash) { e.preventDefault(); route(window.location.hash.slice(1), false); }
      });
    });
  }

  /* ---------- reveal on scroll ---------- */
  var revealEls = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add("is-visible"); io.unobserve(entry.target); }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    revealEls.forEach(function (el) { io.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add("is-visible"); });
  }

  /* ---------- copy e-mail ---------- */
  var copyBtn = document.getElementById("copy-email");
  var status = document.getElementById("copy-status");
  function showStatus(key, isError) {
    if (!status) return;
    status.textContent = t(key) || "";
    status.classList.toggle("is-error", !!isError);
    window.clearTimeout(showStatus.timer);
    showStatus.timer = window.setTimeout(function () { status.textContent = ""; }, 4000);
  }
  function legacyCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }
  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      var text = copyBtn.getAttribute("data-copy") || "";
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(
          function () { showStatus("ct.copied", false); },
          function () { var ok = legacyCopy(text); showStatus(ok ? "ct.copied" : "ct.copyFail", !ok); }
        );
      } else {
        var ok = legacyCopy(text);
        showStatus(ok ? "ct.copied" : "ct.copyFail", !ok);
      }
    });
  }

  /* ---------- portrait fallback (if photo fails to load) ---------- */
  var photo = document.querySelector(".portrait-frame img");
  function photoFailed() {
    var frame = photo.closest(".portrait-frame");
    photo.remove();
    if (frame) frame.classList.add("is-fallback");
    var ph = frame && frame.querySelector(".portrait-placeholder");
    if (ph) ph.hidden = false;
  }
  if (photo) {
    if (photo.complete && photo.naturalWidth === 0) photoFailed();
    else photo.addEventListener("error", photoFailed);
  }

  /* ---------- init ---------- */
  applyLanguage(pickInitialLang(), false);
  window.SiteI18n = { apply: applyLanguage, current: function () { return currentLang; }, t: t };
})();
