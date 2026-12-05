(() => {
  // Home slideshow: crossfades every 6s, pauses on hover/focus, honours reduced motion.
  const slider = document.querySelector("[data-slider]");
  if (slider) {
    const slides = [...slider.querySelectorAll(".slide")];
    const dots = [...slider.querySelectorAll(".dots button")];
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let index = 0;
    let timer;

    const show = (n) => {
      index = (n + slides.length) % slides.length;
      slides.forEach((s, k) => {
        s.classList.toggle("is-active", k === index);
        s.inert = k !== index;
      });
      dots.forEach((d, k) => (k === index ? d.setAttribute("aria-current", "true") : d.removeAttribute("aria-current")));
    };
    const play = () => {
      clearInterval(timer);
      if (!reduce && slides.length > 1) timer = setInterval(() => show(index + 1), 6000);
    };
    const pause = () => clearInterval(timer);

    dots.forEach((d, k) => d.addEventListener("click", () => { show(k); play(); }));
    slider.addEventListener("mouseenter", pause);
    slider.addEventListener("mouseleave", play);
    slider.addEventListener("focusin", pause);
    slider.addEventListener("focusout", play);
    document.addEventListener("visibilitychange", () => (document.hidden ? pause() : play()));
    show(0);
    play();
  }

  // Confirm destructive dashboard actions.
  for (const f of document.querySelectorAll("form[data-confirm]")) {
    f.addEventListener("submit", (e) => { if (!confirm(f.dataset.confirm)) e.preventDefault(); });
  }

  // Mobile menu: a button opens and closes the links on small screens.
  const nav = document.querySelector("[data-nav]");
  const navToggle = nav && nav.querySelector(".nav-toggle");
  if (navToggle) {
    nav.classList.add("js-nav");
    const setOpen = (open) => {
      nav.classList.toggle("is-open", open);
      navToggle.setAttribute("aria-expanded", String(open));
      navToggle.setAttribute("aria-label", open ? "Close the menu" : "Open the menu");
    };
    navToggle.addEventListener("click", () => setOpen(!nav.classList.contains("is-open")));
    document.addEventListener("keydown", (e) => {
      // The Services dropdown handles its own Escape first.
      if (e.key === "Escape" && nav.classList.contains("is-open") && !nav.querySelector("details[open]")) {
        setOpen(false);
        navToggle.focus();
      }
    });
    matchMedia("(min-width: 1025px)").addEventListener("change", (e) => { if (e.matches) setOpen(false); });

    // A soft shadow under the menu once the page is scrolled.
    const shade = () => nav.classList.toggle("scrolled", window.scrollY > 4);
    window.addEventListener("scroll", shade, { passive: true });
    shade();
  }

  // Services menu: opens on hover on computers, on tap elsewhere; closes on outside click or Escape.
  const navMenu = document.querySelector("[data-nav-menu]");
  if (navMenu) {
    const summary = navMenu.querySelector("summary");
    const hoverable = matchMedia("(hover: hover) and (min-width: 1025px)");
    let closeTimer, openedByHover = false;
    navMenu.addEventListener("mouseenter", () => {
      if (!hoverable.matches) return;
      clearTimeout(closeTimer);
      if (!navMenu.open) { navMenu.open = true; openedByHover = true; }
    });
    navMenu.addEventListener("mouseleave", () => {
      if (hoverable.matches) closeTimer = setTimeout(() => { navMenu.open = false; }, 180);
    });
    summary.addEventListener("click", (e) => {
      // A click right after hovering keeps the menu open instead of closing it again.
      if (openedByHover && hoverable.matches) { e.preventDefault(); openedByHover = false; }
    });
    navMenu.addEventListener("toggle", () => { if (!navMenu.open) openedByHover = false; });
    document.addEventListener("click", (e) => { if (!navMenu.contains(e.target)) navMenu.open = false; });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && navMenu.open) { navMenu.open = false; summary.focus(); }
    });
  }

  // Toasts fade after a few seconds.
  for (const t of document.querySelectorAll("[data-toast]")) {
    setTimeout(() => t.remove(), 6000);
  }
})();
