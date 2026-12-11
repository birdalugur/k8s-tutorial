/* Kubernetes Türkçe Rehber — istemci tarafı etkileşimler (statik, build gerektirmez) */
(function () {
  "use strict";
  var body = document.body;
  var ROOT = body.getAttribute("data-root") || "./";

  /* ---------- Tema (dark / light) ---------- */
  var themeBtn = document.getElementById("theme-toggle");
  function currentTheme() { return document.documentElement.getAttribute("data-theme") || "light"; }
  function setTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    try { localStorage.setItem("k8s-tr-theme", t); } catch (e) {}
    if (themeBtn) themeBtn.textContent = t === "dark" ? "☀️" : "🌙";
    var hl = document.getElementById("hljs-theme");
    if (hl) hl.href = t === "dark"
      ? "https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.9.0/styles/github-dark.min.css"
      : "https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.9.0/styles/github.min.css";
    renderMermaid();
  }
  if (themeBtn) themeBtn.addEventListener("click", function () { setTheme(currentTheme() === "dark" ? "light" : "dark"); });

  /* ---------- Sidebar ---------- */
  var sideBtn = document.getElementById("side-toggle");
  function isMobile() { return window.matchMedia("(max-width: 980px)").matches; }
  if (sideBtn) sideBtn.addEventListener("click", function () {
    if (isMobile()) body.classList.toggle("side-open");
    else {
      body.classList.toggle("side-closed");
      try { localStorage.setItem("k8s-tr-side", body.classList.contains("side-closed") ? "closed" : "open"); } catch (e) {}
    }
  });
  try { if (localStorage.getItem("k8s-tr-side") === "closed" && !isMobile()) body.classList.add("side-closed"); } catch (e) {}
  document.querySelectorAll(".nav-toggle").forEach(function (b) {
    b.addEventListener("click", function () { b.closest(".nav-ch").classList.toggle("open"); });
  });
  document.querySelectorAll(".nav-sub a, .nav-row a").forEach(function (a) {
    a.addEventListener("click", function () { if (isMobile()) body.classList.remove("side-open"); });
  });
  var cur = document.querySelector(".nav-ch.current");
  if (cur) { cur.classList.add("open"); setTimeout(function () { cur.scrollIntoView({ block: "center" }); }, 50); }

  /* ---------- Okuma ilerleme çubuğu + aktif bölüm ---------- */
  var bar = document.getElementById("progress");
  var backtop = document.getElementById("backtop");
  var heads = Array.prototype.slice.call(document.querySelectorAll("article h2[id]"));
  var subLinks = {};
  document.querySelectorAll(".nav-ch.current .nav-sub a").forEach(function (a) { subLinks[a.getAttribute("href").split("#")[1]] = a; });
  function onScroll() {
    var h = document.documentElement;
    var max = h.scrollHeight - h.clientHeight;
    var p = max > 0 ? (h.scrollTop / max) * 100 : 0;
    if (bar) bar.style.width = p + "%";
    if (backtop) backtop.style.display = h.scrollTop > 600 ? "inline-flex" : "none";
    var active = null;
    for (var i = 0; i < heads.length; i++) { if (heads[i].getBoundingClientRect().top < 120) active = heads[i].id; }
    Object.keys(subLinks).forEach(function (k) { subLinks[k].classList.toggle("active", k === active); });
  }
  window.addEventListener("scroll", onScroll, { passive: true }); onScroll();
  if (backtop) backtop.addEventListener("click", function () { window.scrollTo({ top: 0 }); });

  /* ---------- Kod blokları: highlight + kopyala ---------- */
  document.querySelectorAll("pre > code").forEach(function (code) {
    var pre = code.parentElement;
    if (pre.classList.contains("mermaid")) return;
    if (window.hljs) { try { window.hljs.highlightElement(code); } catch (e) {} }
    var m = (code.className || "").match(/language-([\w-]+)/);
    if (m) { var tag = document.createElement("span"); tag.className = "lang-tag"; tag.textContent = m[1]; pre.appendChild(tag); }
    var btn = document.createElement("button");
    btn.className = "copy-btn"; btn.type = "button"; btn.textContent = "Kopyala";
    btn.addEventListener("click", function () {
      var txt = code.innerText;
      var done = function () { btn.textContent = "Kopyalandı ✓"; btn.classList.add("ok"); setTimeout(function () { btn.textContent = "Kopyala"; btn.classList.remove("ok"); }, 1600); };
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(txt).then(done, fallback); else fallback();
      function fallback() { var ta = document.createElement("textarea"); ta.value = txt; document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); } catch (e) {} ta.remove(); done(); }
    });
    pre.appendChild(btn);
  });

  /* ---------- Mermaid ---------- */
  var mermaidBlocks = Array.prototype.slice.call(document.querySelectorAll("pre.mermaid"));
  mermaidBlocks.forEach(function (el) { el.setAttribute("data-src", el.textContent); });
  var mermaidSeq = 0;
  function renderMermaid() {
    if (!window.mermaid || !mermaidBlocks.length) return;
    var dark = currentTheme() === "dark";
    window.mermaid.initialize({ startOnLoad: false, securityLevel: "loose", theme: dark ? "dark" : "default", fontFamily: "Inter, Segoe UI, sans-serif", flowchart: { htmlLabels: true, curve: "basis" } });
    mermaidBlocks.forEach(function (el) {
      var id = "mmd-" + (mermaidSeq++);
      window.mermaid.render(id, el.getAttribute("data-src")).then(function (r) { el.innerHTML = r.svg; }).catch(function (err) {
        el.innerHTML = "<code>Mermaid diyagramı çizilemedi: " + String(err && err.message || err) + "</code>";
      });
    });
  }

  /* ---------- Lightbox (görsellere ve diyagramlara tıklayınca büyüt) ---------- */
  var lb = document.getElementById("lightbox");
  function openLB(node, cap) {
    var inner = lb.querySelector(".lb-inner"); inner.innerHTML = "";
    inner.appendChild(node); lb.querySelector(".lb-cap").textContent = cap || "";
    lb.classList.add("show");
  }
  if (lb) {
    lb.addEventListener("click", function () { lb.classList.remove("show"); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") lb.classList.remove("show"); });
    document.querySelectorAll("article figure img").forEach(function (img) {
      img.addEventListener("click", function () {
        var c = img.cloneNode(); var fc = img.closest("figure").querySelector("figcaption");
        openLB(c, fc ? fc.innerText : img.alt);
      });
    });
    mermaidBlocks.forEach(function (el) {
      el.addEventListener("click", function () {
        var svg = el.querySelector("svg"); if (!svg) return;
        var c = svg.cloneNode(true); c.style.maxWidth = "94vw"; c.style.width = "94vw"; c.style.height = "auto"; c.style.background = currentTheme() === "dark" ? "#0f172a" : "#fff";
        openLB(c, "Diyagram");
      });
    });
  }

  /* ---------- Arama (tüm bölümlerde istemci tarafı tam metin) ---------- */
  var input = document.getElementById("search"), box = document.getElementById("results");
  var IDX = window.SEARCH_INDEX || [];
  function norm(s) {
    return (s || "").toLocaleLowerCase("tr").replace(/ı/g, "i").replace(/ğ/g, "g").replace(/ü/g, "u").replace(/ş/g, "s").replace(/ö/g, "o").replace(/ç/g, "c").replace(/i̇/g, "i");
  }
  IDX.forEach(function (d) { d._t = norm(d.t); d._x = norm(d.x); });
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function snippet(text, ntext, terms) {
    var pos = -1; for (var i = 0; i < terms.length && pos < 0; i++) pos = ntext.indexOf(terms[i]);
    var start = Math.max(0, pos - 60), s = text.substr(start, 180);
    var out = esc(s);
    terms.forEach(function (t) {
      if (!t) return;
      var ns = norm(s), res = "", last = 0, idx;
      while ((idx = ns.indexOf(t, last)) >= 0) { res += esc(s.substring(last, idx)) + "<mark>" + esc(s.substr(idx, t.length)) + "</mark>"; last = idx + t.length; }
      if (last) { out = res + esc(s.substring(last)); }
    });
    return (start > 0 ? "…" : "") + out + "…";
  }
  var sel = -1;
  function doSearch() {
    var q = norm(input.value.trim());
    if (q.length < 2) { box.style.display = "none"; return; }
    var terms = q.split(/\s+/).filter(Boolean);
    var hits = [];
    IDX.forEach(function (d) {
      var score = 0;
      for (var i = 0; i < terms.length; i++) {
        var t = terms[i], inT = d._t.indexOf(t) >= 0, inX = d._x.indexOf(t) >= 0;
        if (!inT && !inX) return;
        score += (inT ? 10 : 0) + (inX ? 1 + Math.min(5, d._x.split(t).length - 1) : 0);
      }
      hits.push({ d: d, s: score });
    });
    hits.sort(function (a, b) { return b.s - a.s; });
    hits = hits.slice(0, 25);
    sel = -1;
    if (!hits.length) { box.innerHTML = '<a><span class="r-s">Sonuç bulunamadı.</span></a>'; box.style.display = "block"; return; }
    box.innerHTML = hits.map(function (h) {
      return '<a href="' + ROOT + h.d.u + '"><div class="r-c">' + esc(h.d.c) + '</div><div class="r-t">' + esc(h.d.t) + '</div><div class="r-s">' + snippet(h.d.x, h.d._x, terms) + "</div></a>";
    }).join("");
    box.style.display = "block";
  }
  if (input && box) {
    input.addEventListener("input", doSearch);
    input.addEventListener("focus", doSearch);
    input.addEventListener("keydown", function (e) {
      var items = box.querySelectorAll("a[href]");
      if (e.key === "ArrowDown") { sel = Math.min(items.length - 1, sel + 1); e.preventDefault(); }
      else if (e.key === "ArrowUp") { sel = Math.max(0, sel - 1); e.preventDefault(); }
      else if (e.key === "Enter") { if (items[sel < 0 ? 0 : sel]) location.href = items[sel < 0 ? 0 : sel].href; return; }
      else if (e.key === "Escape") { box.style.display = "none"; input.blur(); return; }
      items.forEach(function (a, i) { a.classList.toggle("active", i === sel); });
      if (items[sel]) items[sel].scrollIntoView({ block: "nearest" });
    });
    document.addEventListener("click", function (e) { if (!e.target.closest(".search-wrap")) box.style.display = "none"; });
    document.addEventListener("keydown", function (e) {
      if ((e.key === "/" || (e.key === "k" && (e.ctrlKey || e.metaKey))) && document.activeElement !== input) { e.preventDefault(); input.focus(); }
    });
  }

  setTheme(currentTheme());
})();
