/* GreatKart storefront behaviour. Vanilla JS. Every page works without it; this only adds polish. */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var REDUCED = window.matchMedia && matchMedia("(prefers-reduced-motion:reduce)").matches;
  var root = document.documentElement;

  /* ---------- toast ---------- */
  var toastTimer;
  function toast(msg) {
    var t = $("#toast");
    if (!t) return;
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove("show"); }, 2600);
  }

  /* ---------- loader ---------- */
  function hideLoader() {
    var l = $("#loader");
    if (!l || l.classList.contains("done")) return;
    l.classList.add("done");
    setTimeout(function () { root.classList.remove("show-loader"); }, 700);
  }
  if (root.classList.contains("show-loader")) {
    var started = Date.now();
    var finish = function () { setTimeout(hideLoader, Math.max(0, 1000 - (Date.now() - started))); };
    if (document.readyState === "complete") finish(); else window.addEventListener("load", finish);
    setTimeout(hideLoader, 2500);
  }

  /* ---------- theme toggle (circle wipe where supported) ---------- */
  var themeBtn = $("#theme");
  function isDark() {
    var t = root.getAttribute("data-theme");
    return t ? t === "dark" : matchMedia("(prefers-color-scheme:dark)").matches;
  }
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = isDark() ? "light" : "dark";
      var apply = function () {
        root.setAttribute("data-theme", next);
        try { localStorage.setItem("gk-theme", next); } catch (e) {}
      };
      if (document.startViewTransition && !REDUCED) {
        var r = themeBtn.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
        var R = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
        var vt = document.startViewTransition(apply);
        vt.ready.then(function () {
          root.animate({ clipPath: ["circle(0 at " + x + "px " + y + "px)", "circle(" + R + "px at " + x + "px " + y + "px)"] },
            { duration: 650, easing: "cubic-bezier(.4,0,.2,1)", pseudoElement: "::view-transition-new(root)" });
        }).catch(function () {});
      } else apply();
    });
  }

  /* ---------- menu drawer ---------- */
  var drawer = $("#drawer"), burger = $("#burger");
  if (drawer && burger) {
    var openD = function (e) { if (e) e.preventDefault(); drawer.classList.add("open"); burger.setAttribute("aria-expanded", "true"); var c = $("#dclose"); if (c) c.focus(); };
    var closeD = function (e) { if (e) e.preventDefault(); drawer.classList.remove("open"); burger.setAttribute("aria-expanded", "false"); burger.focus(); if (location.hash === "#drawer") history.replaceState(null, "", location.pathname + location.search); };
    burger.addEventListener("click", openD);
    var dc = $("#dclose"); if (dc) dc.addEventListener("click", closeD);
    drawer.addEventListener("click", function (e) { if (e.target === drawer) closeD(); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && drawer.classList.contains("open")) closeD(); });
  }

  /* ---------- header on scroll, progress, back to top ---------- */
  var header = $("header.top"), prog = $("#prog"), topBtn = $("#top"), ring = $("#topring");
  function onScroll() {
    var max = document.documentElement.scrollHeight - innerHeight;
    if (header) header.classList.toggle("sm", scrollY > 40);
    if (prog) prog.style.width = (max > 0 ? Math.min(100, scrollY / max * 100) : 0) + "%";
    if (topBtn) {
      topBtn.classList.toggle("show", scrollY > 700);
      if (ring && max > 0) ring.style.strokeDashoffset = 1 - Math.min(1, scrollY / max);
    }
  }
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  if (topBtn) topBtn.addEventListener("click", function () { scrollTo({ top: 0, behavior: REDUCED ? "auto" : "smooth" }); });

  /* ---------- notices ---------- */
  $$(".notice button").forEach(function (b) { b.addEventListener("click", function () { b.closest(".notice").remove(); }); });
  $$(".notice.success").forEach(function (n) { setTimeout(function () { if (n.parentNode) n.remove(); }, 6000); });

  /* ---------- reveal on scroll ---------- */
  (function () {
    if (REDUCED || !("IntersectionObserver" in window)) return;
    var sel = ".sec-h,.page-h,.pd .gal,.cats .cat,.grid>.card-p,.grid>.panel,.line,.review,.seam,.bill.tot,.panel.sticky,.filters,.store section>*,.auth>*,.invoice>*,.pr,.mq";
    var els = $$(sel, $("#main")).filter(function (e) { return !e.closest(".hero") && !e.closest(".denim"); });
    if (!els.length) return;
    var counts = new Map();
    els.forEach(function (e) {
      var p = e.parentElement, n = counts.get(p) || 0;
      counts.set(p, n + 1);
      e.style.setProperty("--d", Math.min(n, 7));
      e.classList.add("rv");
    });
    root.classList.add("fx");
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (x) { if (x.isIntersecting) { x.target.classList.add("in"); io.unobserve(x.target); } });
    }, { threshold: .1, rootMargin: "0px 0px -4% 0px" });
    els.forEach(function (e) { io.observe(e); });
    setTimeout(function () { els.forEach(function (e) { e.classList.add("in"); }); }, 2600);
  })();

  /* ---------- image skeletons: shimmer until the picture arrives ---------- */
  $$(".im img,.sl-i img,.th3 img").forEach(function (img) {
    if (img.complete) return;
    var box = img.parentElement;
    box.classList.add("sk-wait");
    var done = function () { box.classList.remove("sk-wait"); };
    img.addEventListener("load", done);
    img.addEventListener("error", done);
  });

  /* ---------- hero: swinging tag, parallax, stitched frame ---------- */
  var tag = $("#tag");
  if (tag) tag.addEventListener("click", function () { tag.classList.remove("go"); void tag.offsetWidth; tag.classList.add("go"); });
  var denim = $("#denim");
  function buildStitch(animate) {
    var el = $("#stitch");
    if (!el || !denim) return;
    var w = denim.offsetWidth, h = denim.offsetHeight, i = 12, r = 14, dur = 4.2;
    if (!w || !h) return;
    el.setAttribute("viewBox", "0 0 " + w + " " + h);
    var path = "M" + (i + r) + " " + i + "H" + (w - i - r) + "A" + r + " " + r + " 0 0 1 " + (w - i) + " " + (i + r) + "V" + (h - i - r) + "A" + r + " " + r + " 0 0 1 " + (w - i - r) + " " + (h - i) + "H" + (i + r) + "A" + r + " " + r + " 0 0 1 " + i + " " + (h - i - r) + "V" + (i + r) + "A" + r + " " + r + " 0 0 1 " + (i + r) + " " + i + "Z";
    var sp = 'calcMode="spline" keyTimes="0;1" keySplines=".35 .1 .25 1"';
    var mk = function (id, from, to, begin) { return '<animate id="' + id + '" attributeName="stroke-dashoffset" from="' + from + '" to="' + to + '" dur="' + dur + 's" begin="' + begin + '" fill="freeze" ' + sp + '/>'; };
    el.innerHTML = '<defs><mask id="sm"><path d="' + path + '" pathLength="1" fill="none" stroke="#fff" stroke-width="8" stroke-dasharray="1 1" stroke-dashoffset="' + (animate ? 1 : 0) + '">' +
      (animate ? mk("sa", 1, 0, ".6s;sb.end+1.2s") + mk("sb", 0, -1, "sa.end+2.4s") : "") + '</path></mask></defs>' +
      '<path d="' + path + '" fill="none" stroke="#EE7B14" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="10 8" mask="url(#sm)"/>' +
      (animate ? '<g opacity="0"><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.03;.97;1" dur="' + dur + 's" begin="sa.begin;sb.begin"/><path d="M-20 0H14" stroke="#F4F1EA" stroke-width="2.6" stroke-linecap="round"/><path d="M14 0l5-.6" stroke="#fff" stroke-width="1.4"/><ellipse cx="-15" cy="0" rx="3.4" ry="1.1" fill="#14213F"/><animateMotion path="' + path + '" dur="' + dur + 's" begin="sa.begin;sb.begin" rotate="auto" keyPoints="0;1" ' + sp + '/></g>' : "");
    denim.classList.add("has-stitch");
  }
  if (denim) {
    buildStitch(!REDUCED);
    if (!REDUCED) {
      denim.addEventListener("pointermove", function (e) {
        var r = denim.getBoundingClientRect();
        denim.style.setProperty("--px", ((e.clientX - r.left) / r.width * 2 - 1).toFixed(2));
        denim.style.setProperty("--py", ((e.clientY - r.top) / r.height * 2 - 1).toFixed(2));
      });
      denim.addEventListener("pointerleave", function () { denim.style.setProperty("--px", 0); denim.style.setProperty("--py", 0); });
    }
    var rz; addEventListener("resize", function () { clearTimeout(rz); rz = setTimeout(function () { buildStitch(false); }, 150); });
  }
  var prs = $$(".pr");
  if (prs.length && "IntersectionObserver" in window) {
    var pio = new IntersectionObserver(function (es) { es.forEach(function (x) { if (x.isIntersecting) { x.target.classList.add("in"); pio.unobserve(x.target); } }); }, { threshold: .4 });
    prs.forEach(function (p) { pio.observe(p); });
  }

  /* ---------- wishlist hearts: AJAX with a normal post as fallback ---------- */
  function setBadge(sel, n) {
    $$(sel).forEach(function (b) {
      b.textContent = n; b.hidden = !n;
      if (n) { b.classList.remove("bump"); void b.offsetWidth; b.classList.add("bump"); }
    });
  }
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!f.matches || !f.matches("form[data-wish]") || !window.fetch) return;
    e.preventDefault();
    var btn = f.querySelector(".heart");
    fetch(f.action, { method: "POST", body: new FormData(f), credentials: "same-origin", headers: { "X-Requested-With": "XMLHttpRequest" } })
      .then(function (r) {
        return r.json().then(function (data) { return { status: r.status, data: data }; });
      })
      .then(function (res) {
        if (res.status === 401 && res.data.login_url) { location.href = res.data.login_url; return; }
        if (res.status !== 200) throw new Error("bad");
        var on = !!res.data.in_wishlist;
        $$('form[data-wish][action="' + f.getAttribute("action") + '"] .heart').forEach(function (b) {
          b.classList.toggle("on", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
          b.classList.remove("pop"); void b.offsetWidth; b.classList.add("pop");
        });
        setBadge("[data-wish-count]", res.data.count);
        toast(on ? "Saved to your wishlist" : "Removed from your wishlist");
        if (!on) {
          var grid = f.closest("[data-wish-grid]");
          if (grid) {
            var card = f.closest(".card-p");
            if (card) { card.style.transition = "opacity .3s"; card.style.opacity = "0"; setTimeout(function () { card.remove(); if (!$(".card-p", grid)) location.reload(); }, 300); }
          }
        }
      })
      .catch(function () { f.submit(); });
  });

  /* ---------- sort select and other auto-submit controls ---------- */
  $$("[data-autosubmit]").forEach(function (s) {
    s.addEventListener("change", function () { var fid = s.getAttribute("form"); var f = fid ? document.getElementById(fid) : s.form; if (f) f.submit(); });
  });

  /* ---------- confirm links, busy buttons ---------- */
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("[data-confirm]");
    if (a && !confirm(a.getAttribute("data-confirm"))) e.preventDefault();
  });
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (e.defaultPrevented || !f.matches || !f.matches("form[data-busy]")) return;
    var b = f.querySelector("button.pri,button[type=submit]");
    if (b) setTimeout(function () { b.classList.add("busy"); }, 0);
  });
  addEventListener("pageshow", function () { $$(".busy").forEach(function (b) { b.classList.remove("busy"); }); });

  /* ---------- register: password strength ---------- */
  var pwIn = $("#id_password"), pwBar = $("#pw");
  if (pwIn && pwBar) {
    pwIn.addEventListener("input", function () {
      var v = pwIn.value, s = Math.min(4, (v.length >= 8) + /[A-Z]/.test(v) + /\d/.test(v) + /\W/.test(v));
      pwBar.style.width = s * 25 + "%";
      pwBar.style.background = s < 2 ? "var(--bad)" : s < 4 ? "var(--thread)" : "var(--ok)";
    });
  }

  /* ---------- review photos: preview and limit ---------- */
  var rin = $("#review-photos"), rprev = $("#review-prev");
  if (rin && rprev) {
    rin.addEventListener("change", function () {
      rprev.innerHTML = "";
      var files = Array.prototype.slice.call(rin.files);
      if (files.length > 4) {
        toast("Only the first 4 photos will be used");
        var dt = new DataTransfer();
        files.slice(0, 4).forEach(function (f) { dt.items.add(f); });
        rin.files = dt.files; files = files.slice(0, 4);
      }
      files.forEach(function (f) {
        if (!/^image\//.test(f.type)) return;
        var img = document.createElement("img");
        img.alt = "Selected photo"; img.src = URL.createObjectURL(f);
        img.onload = function () { URL.revokeObjectURL(img.src); };
        rprev.appendChild(img);
      });
    });
  }

  /* ---------- product gallery: swipe slider + 3D turntable ---------- */
  var gal = $("#gal");
  if (gal) {
    var slider = $("#slider"), slides = $$(".sl-i", slider);
    var n = slides.length, idx = 0;
    var w = function () { return slider.clientWidth || 1; };
    var lab = $("#lab3"), cnt = $("#cnt3"), dots = $$(".dots i", gal), thumbs = $$("[data-face]", gal);
    thumbs.forEach(function (b, i) { b.setAttribute("data-face", i); });
    var prevB = $("[data-sl='-1']", gal), nextB = $("[data-sl='1']", gal);
    var labels = slides.map(function (s) { return s.getAttribute("data-label"); });
    var sync = function () {
      idx = Math.max(0, Math.min(n - 1, Math.round(slider.scrollLeft / w())));
      if (lab) lab.textContent = labels[idx] || "";
      if (cnt) cnt.textContent = (idx + 1) + " / " + n;
      dots.forEach(function (d, i) { d.classList.toggle("on", i === idx); });
      thumbs.forEach(function (b, i) { b.classList.toggle("on", i === idx); });
      if (prevB) prevB.disabled = idx === 0;
      if (nextB) nextB.disabled = idx === n - 1;
    };
    var go = function (i) { i = Math.max(0, Math.min(n - 1, i)); slider.scrollTo({ left: i * w(), behavior: REDUCED ? "auto" : "smooth" }); };
    var t; slider.addEventListener("scroll", function () { cancelAnimationFrame(t); t = requestAnimationFrame(sync); }, { passive: true });
    if (prevB) prevB.addEventListener("click", function () { go(idx - 1); });
    if (nextB) nextB.addEventListener("click", function () { go(idx + 1); });
    thumbs.forEach(function (b) { b.addEventListener("click", function (e) { e.preventDefault(); var i = +b.getAttribute("data-face"); if ($("#v3d") && !$("#v3d").hidden) go3(i); else go(i); }); });
    slider.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { e.preventDefault(); go(idx + 1); }
      if (e.key === "ArrowLeft") { e.preventDefault(); go(idx - 1); }
    });
    var down = false, sx = 0, s0 = 0;
    slider.addEventListener("pointerdown", function (e) {
      if (e.pointerType !== "mouse") return;
      down = true; sx = e.clientX; s0 = slider.scrollLeft;
      slider.classList.add("drag"); slider.style.scrollSnapType = "none"; slider.setPointerCapture(e.pointerId);
    });
    slider.addEventListener("pointermove", function (e) { if (down) slider.scrollLeft = s0 - (e.clientX - sx); });
    var end = function () { if (!down) return; down = false; slider.classList.remove("drag"); slider.style.scrollSnapType = ""; go(Math.round(slider.scrollLeft / w())); };
    slider.addEventListener("pointerup", end); slider.addEventListener("pointercancel", end);
    slider.addEventListener("dragstart", function (e) { e.preventDefault(); });
    addEventListener("resize", function () { slider.scrollLeft = idx * w(); });
    sync();

    /* 3D turntable built from the real photos. With fewer than 3 photos, extra faces are close-up crops of the first photo. */
    var srcs = slides.map(function (s) { var im = $("img", s); return im ? im.getAttribute("src") : null; }).filter(Boolean);
    var v3 = null, ringEl = null, ry = 0, rx = 0, i3 = 0, N = 0, step = 0, faces = [];
    if (srcs.length) {
      var CROPS = [["Upper left", "210% auto", "0% 0%"], ["Upper right", "210% auto", "100% 0%"], ["Close-up", "320% auto", "50% 38%"], ["Lower left", "210% auto", "0% 100%"], ["Lower right", "210% auto", "100% 100%"]];
      if (srcs.length >= 3) { faces = srcs.slice(0, 8).map(function (s, i) { return { src: s, label: labels[i] || "Photo " + (i + 1) }; }); }
      else {
        faces = srcs.map(function (s, i) { return { src: s, label: labels[i] || "Photo " + (i + 1) }; });
        var c = 0; while (faces.length < 6) { var cr = CROPS[c++ % CROPS.length]; faces.push({ src: srcs[0], label: cr[0], size: cr[1], pos: cr[2] }); }
      }
      N = faces.length; step = 360 / N;
      var modes = $("#vmode");
      var build3d = function () {
        v3 = document.createElement("div");
        v3.className = "v3d"; v3.id = "v3d"; v3.hidden = true; v3.tabIndex = 0;
        v3.setAttribute("role", "group"); v3.setAttribute("aria-roledescription", "3D viewer");
        v3.setAttribute("aria-label", "3D view. Drag sideways to turn it, or use the left and right arrow keys.");
        var k = 0.5 / Math.tan(Math.PI / N);
        v3.innerHTML = '<div class="stage"><div class="ring" id="ring" style="--k:' + k.toFixed(4) + ';--step:' + step + 'deg"></div></div><div class="floor"></div>' +
          '<span class="lab" id="lab3d" aria-live="polite"></span>' +
          '<button type="button" class="nv p" data-step="-1" aria-label="Previous view">\u2039</button><button type="button" class="nv n" data-step="1" aria-label="Next view">\u203A</button>' +
          '<span class="hint" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M14 7l5 5-5 5"/></svg>Drag to turn</span>';
        ringEl = $(".ring", v3);
        faces.forEach(function (f, i) {
          var d = document.createElement("div");
          d.className = "face"; d.style.setProperty("--i", i);
          d.setAttribute("role", "img"); d.setAttribute("aria-label", f.label);
          if (f.size) {
            var cr = document.createElement("div"); cr.className = "crop";
            cr.style.backgroundImage = "url('" + f.src.replace(/'/g, "%27") + "')";
            cr.style.backgroundSize = f.size; cr.style.backgroundPosition = f.pos; d.appendChild(cr);
          } else { var im = document.createElement("img"); im.src = f.src; im.alt = ""; d.appendChild(im); }
          ringEl.appendChild(d);
        });
        $(".vsl", gal).insertAdjacentElement("afterend", v3);
        var apply = function () { ringEl.style.setProperty("--ry", ry + "deg"); ringEl.style.setProperty("--rx", rx + "deg"); };
        var sync3 = function () {
          var cI = ((i3 % N) + N) % N;
          $("#lab3d").textContent = faces[cI].label;
          thumbs.forEach(function (b, i) { b.classList.toggle("on", i === cI); });
        };
        window.go3 = go3 = function (i, user) { i3 = i; ry = -i * step; rx = 0; ringEl.style.transition = ""; apply(); sync3(); if (user) v3.classList.add("used"); };
        var d3 = false, x0 = 0, y0 = 0, lx = 0, lt = 0, vel = 0, base = 0;
        v3.addEventListener("pointerdown", function (e) { if (e.target.closest(".nv")) return; d3 = true; x0 = lx = e.clientX; y0 = e.clientY; lt = performance.now(); vel = 0; base = ry; v3.classList.add("drag", "used"); v3.setPointerCapture(e.pointerId); });
        v3.addEventListener("pointermove", function (e) {
          if (!d3) return;
          ry = base + (e.clientX - x0) * .42; rx = Math.max(-16, Math.min(16, -(e.clientY - y0) * .12));
          var tt = performance.now(); vel = (e.clientX - lx) / Math.max(1, tt - lt); lx = e.clientX; lt = tt; apply();
        });
        var e3 = function () { if (!d3) return; d3 = false; v3.classList.remove("drag"); go3(Math.round(-(ry + vel * 160 * .42) / step)); };
        v3.addEventListener("pointerup", e3); v3.addEventListener("pointercancel", e3);
        v3.addEventListener("keydown", function (e) { if (e.key === "ArrowRight") { e.preventDefault(); go3(i3 + 1, 1); } if (e.key === "ArrowLeft") { e.preventDefault(); go3(i3 - 1, 1); } });
        $$("[data-step]", v3).forEach(function (b) { b.addEventListener("click", function () { go3(i3 + +b.getAttribute("data-step"), 1); }); });
        sync3();
      };
      var go3 = function () {};
      var setMode = function (m) {
        $$("button", modes).forEach(function (b) { var on = b.getAttribute("data-vmode") === m; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); });
        var sl = $(".vsl", gal);
        if (m === "3d") {
          if (!v3) build3d();
          sl.hidden = true; v3.hidden = false;
          $("#note3").textContent = "Drag the photo to turn it." + (srcs.length < 3 ? " Extra angles are close-ups of the product photo." : "");
          ringEl.style.transition = "none"; ringEl.style.setProperty("--ry", ry + "deg"); void ringEl.offsetWidth; ringEl.style.transition = "";
          if (!REDUCED && !v3.dataset.seen) { v3.dataset.seen = 1; setTimeout(function () { if (d3Used()) return; ry -= 26; ringEl.style.setProperty("--ry", ry + "deg"); setTimeout(function () { if (d3Used()) return; ry += 26; ringEl.style.setProperty("--ry", ry + "deg"); }, 850); }, 700); }
          thumbs.forEach(function (b, i) { b.classList.toggle("on", i === ((i3 % N) + N) % N); });
        } else {
          sl.hidden = false; if (v3) v3.hidden = true;
          $("#note3").textContent = "Swipe the photo to see the next one.";
          slider.scrollLeft = idx * w(); sync();
        }
      };
      var d3Used = function () { return v3.classList.contains("used") || v3.classList.contains("drag"); };
      if (modes) $$("button", modes).forEach(function (b) { b.addEventListener("click", function () { setMode(b.getAttribute("data-vmode")); }); });
    }
  }

  /* ---------- sticky add bar on the product page ---------- */
  var sbar = $("#sbar"), addBtn = $("#add");
  if (sbar && addBtn && "IntersectionObserver" in window) {
    new IntersectionObserver(function (es) {
      var gone = !es[0].isIntersecting && es[0].boundingClientRect.top < 0;
      sbar.classList.toggle("on", gone); document.body.classList.toggle("sb-on", gone);
    }).observe(addBtn);
  }
})();
