(function () {
  "use strict";
  var d = document, root = d.documentElement, body = d.body;
  root.classList.remove("no-js");
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* header: solid after scroll, hide on scroll down */
  var header = d.querySelector("[data-header]"), lastY = 0;
  function onScroll() {
    var y = window.scrollY;
    if (header) {
      header.classList.toggle("solid", y > 40 || body.classList.contains("page-light"));
      header.classList.toggle("hide", y > 500 && y > lastY && !body.classList.contains("menu-open"));
    }
    lastY = y;
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* mobile menu */
  var burger = d.querySelector("[data-burger]"), mnav = d.querySelector("[data-mnav]");
  if (burger && mnav) {
    mnav.hidden = false;
    burger.addEventListener("click", function () {
      var open = body.classList.toggle("menu-open");
      burger.setAttribute("aria-expanded", open);
      burger.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    });
    mnav.addEventListener("click", function (ev) {
      if (ev.target.closest("a")) body.classList.remove("menu-open");
    });
  }

  /* split headline into lines (by <br>) */
  d.querySelectorAll("[data-split]").forEach(function (el) {
    var parts = el.innerHTML.split(/<br\s*\/?>/i);
    el.innerHTML = parts.map(function (p) { return '<span class="ln"><span>' + p.trim() + "</span></span>"; }).join("");
    el.querySelectorAll(".ln>span").forEach(function (s, i) { s.style.transitionDelay = 120 + i * 110 + "ms"; });
    requestAnimationFrame(function () { requestAnimationFrame(function () { el.classList.add("go"); }); });
  });

  /* reveal on scroll */
  var items = d.querySelectorAll(".reveal,.reveal-img,.steps li");
  if ("IntersectionObserver" in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    items.forEach(function (el) { io.observe(el); });
  } else {
    items.forEach(function (el) { el.classList.add("in"); });
  }

  /* counters */
  var counters = d.querySelectorAll("[data-count]");
  if ("IntersectionObserver" in window && !reduce) {
    var co = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var el = en.target, end = +el.getAttribute("data-count"), t0 = null;
        function step(t) {
          if (!t0) t0 = t;
          var p = Math.min((t - t0) / 1600, 1), v = 1 - Math.pow(1 - p, 3);
          el.textContent = Math.round(end * v);
          if (p < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
        co.unobserve(el);
      });
    }, { threshold: 0.6 });
    counters.forEach(function (el) { el.textContent = "0"; co.observe(el); });
  }

  /* gentle parallax on hero image */
  var heroImg = d.querySelector(".hero-media, .svc-hero-media");
  if (heroImg && !reduce) {
    var ticking = false;
    window.addEventListener("scroll", function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        var y = Math.min(window.scrollY, window.innerHeight);
        heroImg.style.transform = "translate3d(0," + y * 0.25 + "px,0)";
        ticking = false;
      });
    }, { passive: true });
  }

  /* project filter */
  d.querySelectorAll(".filters button").forEach(function (b) {
    b.addEventListener("click", function () {
      var f = b.getAttribute("data-filter");
      d.querySelectorAll(".filters button").forEach(function (x) { x.classList.toggle("on", x === b); });
      d.querySelectorAll("[data-gallery] .gal-item").forEach(function (it) {
        it.classList.toggle("hidden", f !== "*" && it.getAttribute("data-cat") !== f);
      });
    });
  });

  /* forms */
  d.querySelectorAll("[data-form]").forEach(function (form) {
    var ts = form.querySelector('[name="ts"]'), pg = form.querySelector('[name="page"]');
    if (ts) ts.value = Date.now();
    if (pg) pg.value = location.pathname;
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var status = form.querySelector(".f-status"), ok = true;
      ["name", "phone"].forEach(function (n) {
        var f = form.elements[n];
        var bad = !f.value.trim() || (n === "phone" && f.value.replace(/\D/g, "").length < 7);
        f.classList.toggle("invalid", bad);
        if (bad) ok = false;
      });
      var em = form.elements.email;
      if (em.value && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em.value)) { em.classList.add("invalid"); ok = false; } else em.classList.remove("invalid");
      if (!ok) { status.className = "f-status err"; status.textContent = "Please add your name and a valid phone number."; return; }
      var btn = form.querySelector('button[type="submit"]');
      btn.disabled = true;
      status.className = "f-status"; status.textContent = "Sending…";
      fetch(form.action, { method: "POST", body: new FormData(form), headers: { Accept: "application/json" } })
        .then(function (r) { return r.json().catch(function () { return { ok: r.ok }; }); })
        .then(function (res) {
          if (res && res.ok) {
            if (window.gtag) gtag("event", "generate_lead");
            location.href = "/thank-you/";
          } else { throw new Error((res && res.error) || "fail"); }
        })
        .catch(function () {
          btn.disabled = false;
          var msg = "Hello Eco Pergola, my name is " + form.elements.name.value + ". " +
            (form.elements.service.value ? "Service: " + form.elements.service.value + ". " : "") +
            (form.elements.location.value ? "Location: " + form.elements.location.value + ". " : "") + form.elements.message.value;
          status.className = "f-status err";
          status.innerHTML = 'The form could not be sent. Please <a href="https://wa.me/971553399107?text=' + encodeURIComponent(msg) + '">send it on WhatsApp</a> or call +971 55 339 9107.';
        });
    });
  });
})();
