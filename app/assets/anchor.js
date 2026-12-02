(() => {
  // The only script this app adds to the page (components/page.py, landing_script). It reads
  // two things, the fragment of the page address (#anchor) and where that heading sits on the
  // screen, and it does one thing: scroll. It sends nothing and keeps nothing: no network
  // request, no browser storage, no reading of anything the visitor typed.
  //
  // Why it is needed: a "Learn more" link opens the Methodology tab at a heading. Streamlit
  // scrolls to a heading once, when it is first drawn; content that arrives or changes size
  // afterwards (formulas, fonts, charts, blocks filled in above) then pushes the heading away.
  // This script keeps the heading at the top until the page has stopped moving, then stops.
  //
  // It depends on one detail of Streamlit: the attribute data-test-script-state on the app's
  // root element, which reads "notRunning" while the app is idle (tests/test_app_links.py
  // pins that name here, so a change is noticed). If the attribute goes away the script only
  // loses its early stop and ends at LIMIT.
  //
  // Never write a less-than sign in this file: Streamlit's sanitizer reads it as markup.
  if (window.poAnchor) return; // one instance per document, however often the element is redrawn
  window.poAnchor = true;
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
  const start = () => {
    stop();
    let id = "";
    try {
      id = decodeURIComponent(location.hash.slice(1));
    } catch {
      return; // a fragment that is not valid text names no heading
    }
    if (!id) return;
    const began = performance.now();
    let calm = 0;
    // The moment the visitor uses the wheel, a finger, a key or the mouse, the script lets go.
    INPUT.forEach((name) => addEventListener(name, stop, { capture: true, passive: true }));
    timer = setInterval(() => {
      if (performance.now() - began > LIMIT) return stop();
      const heading = document.getElementById(id);
      const drawn = heading !== null && heading.getClientRects().length > 0; // not in a closed tab
      const app = document.querySelector('[data-testid="stApp"]');
      const running = app !== null && app.getAttribute("data-test-script-state") !== "notRunning";
      let moved = false;
      if (drawn) {
        const before = heading.getBoundingClientRect().top;
        heading.scrollIntoView({ behavior: "instant", block: "start" });
        moved = Math.abs(heading.getBoundingClientRect().top - before) > 1;
      }
      calm = drawn && !running && !moved ? calm + 1 : 0;
      if (calm >= QUIET) stop();
    }, TICK);
  };
  addEventListener("hashchange", start); // a jump link of "On this page" lands the same way
  start();
})();
