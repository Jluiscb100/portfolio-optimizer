(() => {
  // The only script this app adds to the page (components/page.py, landing_script). It does
  // several things. It brings the selected tab into view in the tab bar (see below). It lands a
  // "Learn more" link on its heading: it reads the fragment of the page address (#anchor) and
  // where that heading sits on the screen, and scrolls. And it keeps the page address
  // from adding history entries: a change of the selection replaces the address instead of
  // pushing a new one, so Back leaves the app and a link still shares the selection.
  // It also works the control panel's two buttons on screens narrower than 1024 px, where the
  // panel is closed at first: "Choose your assets" under the header opens it, "See the results"
  // at its end closes it and moves the keyboard focus back to "Choose your assets". Both only
  // press Streamlit's own open and close controls. On a phone, Enter in the asset box also closes
  // its list of options (below). A mouse double click on a Period option counts as one click
  // (below). On load it also sets the panel by the window
  // width alone, closed below 1024 px and open from 1024 px (see below). The names it depends
  // on are pinned in tests/test_app_links.py.
  // It sends nothing and keeps nothing: no network request, no browser storage, no reading of
  // anything the visitor typed.
  //
  // Why the scroll is needed: a "Learn more" link opens the Methodology tab at a heading.
  // Streamlit scrolls to a heading once, when it is first drawn; content that arrives or changes
  // size afterwards (formulas, fonts, charts, blocks filled in above) then pushes the heading
  // away. This script keeps the heading at the top until the page has stopped moving, then
  // stops.
  //
  // Why the address is replaced: Streamlit writes each change of the address with
  // history.pushState, and on Streamlit Community Cloud the outer page that holds the app's
  // frame pushes an entry of its own as well, so Back took two presses per change and did not
  // restore every value. Here pushState is made to replace instead, in this page and, when the
  // app sits in a frame of the same origin, in the outer page. Locally there is no outer page
  // (window.parent is this window). If the outer page cannot be reached, it is left as it is.
  //
  // It depends on one detail of Streamlit: the attribute data-test-script-state on the app's
  // root element, which reads "notRunning" while the app is idle (tests/test_app_links.py
  // pins that name here, so a change is noticed). If the attribute goes away the script only
  // loses its early stop and ends at LIMIT.
  //
  // On a phone the tab bar is wider than the screen. A page opened on a tab past its right
  // edge (?tab=methodology) showed the bar from its start, with the selected tab cut off. So,
  // while the page loads, the script also slides the tab bar sideways until the selected tab
  // is in view. Only the bar moves, never the page, and it stops with the rest: on the
  // visitor's first tap, click, key or wheel, so it never fights a swipe or a tab change.
  //
  // Never write a less-than sign in this file: Streamlit's sanitizer reads it as markup.
  if (window.poAnchor) return; // one instance per document, however often the element is redrawn
  window.poAnchor = true;
  // Every address write replaces the current history entry; nothing else of the history changes.
  const replaceOnly = (h) => {
    h.pushState = function (s, t, u) {
      return h.replaceState(s, t, u);
    };
  };
  replaceOnly(window.history);
  try {
    if (window.parent !== window) replaceOnly(window.parent.history);
  } catch {
    // an outer page of another origin: left as it is
  }
  const press = (selector) => {
    const control = document.querySelector(selector);
    if (control !== null) control.click();
    return control !== null;
  };
  addEventListener("click", (e) => {
    const b = e.target instanceof Element ? e.target.closest(".po-panel-open, .po-panel-close") : null;
    if (b === null) return;
    if (b.classList.contains("po-panel-open")) {
      press('[data-testid="stExpandSidebarButton"]');
      return;
    }
    if (!press('[data-testid="stSidebarCollapseButton"] button')) return;
    const began = performance.now();
    const back = setInterval(() => {
      const open = document.querySelector(".po-panel-open");
      if (open !== null && open.getClientRects().length > 0) {
        open.focus();
        clearInterval(back);
      } else if (performance.now() - began > 2000) clearInterval(back);
    }, 50);
  });
  // N11: on a phone, Enter in the asset box takes the keyboard focus out of it a moment later,
  // so its list of options closes and does not cover the note under the box. It presses nothing
  // and reads nothing the visitor typed (only the key); above phone width the focus stays, for
  // typing the next ticker. If Streamlit renames the box, nothing happens.
  addEventListener("keydown", (e) => {
    if (e.key !== "Enter" || innerWidth > 640 || !(e.target instanceof Element)) return;
    if (e.target.closest('[data-testid="stMultiSelect"]') === null) return;
    setTimeout(() => {
      if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
    }, 150);
  }, true); // in the capture phase: the box's own handler may stop the key from bubbling
  // C02: the second click of a double click on a Period option is dropped. The control lets a
  // click on the selected option clear it, so a double click on a new option selected it and
  // cleared it at once, and the browser sent the app only the end state, nothing selected: the
  // app never learned which option was pressed and kept the old period. The browser counts the
  // clicks made quickly in one place (detail); from the second on, the click stops here, before
  // the control sees it, so a double click is one click. Keys are not touched (their count is
  // 0). Only for a mouse: with a finger the control already takes a double tap as one choice
  // (measured on the public app, 5 Dec 2026), and dropping a tap there left the control and
  // the address apart. If Streamlit renames the group, nothing happens.
  addEventListener("click", (e) => {
    if (e.detail > 1 && e.pointerType === "mouse" && e.target instanceof Element &&
        e.target.closest('[role="radiogroup"][aria-label="Period"]') !== null) {
      e.stopImmediatePropagation();
      e.preventDefault();
    }
  }, true); // in the capture phase: before the control's own handler
  // The panel's state on load depends on the window width only (N08, N14): closed below 1024
  // px, open from 1024 px, whatever the device. Streamlit decides by its own width (closed
  // up to 767 px) but lets the visitor's last choice, which it keeps in the browser, win, and opens it between 768 and 1023 px. So once the panel is drawn, the script presses
  // Streamlit's own control when the state is not the one the width calls for.
  const closed = 1024 > innerWidth;
  const began = performance.now();
  const once = setInterval(() => {
    const bar = document.querySelector('[data-testid="stSidebar"]');
    if (bar !== null && document.querySelector(".po-panel-open") !== null) {
      if ((bar.getAttribute("data-collapsed") === "true") !== closed) {
        press(closed ? '[data-testid="stSidebarCollapseButton"] button' : '[data-testid="stExpandSidebarButton"]');
      }
      clearInterval(once);
    } else if (performance.now() - began > 5000) clearInterval(once);
  }, 100);
  const TICK = 100; // ms between checks
  // Checks in a row that must find the heading in place and the app idle before stopping (one
  // second). Counted in checks, not in time: while the page is busy drawing, no check runs, and
  // that silence must not pass for a page at rest.
  const QUIET = 10;
  const LIMIT = 15000; // ms after a load or a change of anchor: never run longer than this
  const INPUT = ["wheel", "touchstart", "keydown", "mousedown"]; // the visitor takes over
  let timer = 0;
  const stop = () => {
    clearInterval(timer);
    timer = 0;
    INPUT.forEach((name) => removeEventListener(name, stop, true));
  };
  const EDGE = 40; // px: the faded edges of the tab bar at phone width (style.css, 2.5rem)
  // Slides the tab bar so the selected tab clears its faded edges; true once nothing moves (the
  // tab is in view, or the bar is as far as it goes), false while it moves or is not drawn yet.
  const placeTabs = () => {
    const bar = document.querySelector('.st-key-po-tabs [role="tablist"]');
    const tab = bar === null ? null : bar.querySelector('[role="tab"][aria-selected="true"]');
    if (tab === null || tab.getClientRects().length === 0) return false;
    const b = bar.getBoundingClientRect();
    const t = tab.getBoundingClientRect();
    const past = Math.max(0, t.right - (b.right - EDGE)); // cut at the right
    const before = Math.max(0, b.left + EDGE - t.left); // cut at the left
    const was = bar.scrollLeft;
    bar.scrollLeft = was + (past > 0 ? past : -before);
    return bar.scrollLeft === was;
  };
  const start = () => {
    stop();
    let id = "";
    try {
      id = decodeURIComponent(location.hash.slice(1));
    } catch {
      id = ""; // a fragment that is not valid text names no heading
    }
    const began = performance.now();
    let calm = 0;
    // The moment the visitor uses the wheel, a finger, a key or the mouse, the script lets go.
    INPUT.forEach((name) => addEventListener(name, stop, { capture: true, passive: true }));
    timer = setInterval(() => {
      if (performance.now() - began > LIMIT) return stop();
      const placed = placeTabs();
      const heading = id ? document.getElementById(id) : null;
      const drawn = heading !== null && heading.getClientRects().length > 0; // not in a closed tab
      const app = document.querySelector('[data-testid="stApp"]');
      const running = app !== null && app.getAttribute("data-test-script-state") !== "notRunning";
      let moved = false;
      if (drawn) {
        const before = heading.getBoundingClientRect().top;
        heading.scrollIntoView({ behavior: "instant", block: "start" });
        moved = Math.abs(heading.getBoundingClientRect().top - before) > 1;
      }
      const landed = !id || (drawn && !moved); // no heading to land on, or on it and still
      calm = placed && landed && !running ? calm + 1 : 0;
      if (calm >= QUIET) stop();
    }, TICK);
  };
  addEventListener("hashchange", start); // a jump link of "On this page" lands the same way
  start();
})();
