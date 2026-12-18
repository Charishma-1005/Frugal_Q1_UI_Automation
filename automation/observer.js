(() => {
  const events = window.audit = [];
  function record(kind, data) {
    events.push({kind, data, ms:performance.now()});
    window.dispatchEvent(new Event("audit:" + kind));
  }
  window.addEventListener("shop", e => record(e.detail.kind, structuredClone(e.detail.data)));
  for (const name of ["pointerdown","click","dblclick"]) {
    document.addEventListener(name, e => {
      if (e.target.matches("article:first-of-type .size")) record(name, e.isTrusted);
    }, true);
  }
  let loading = false, done = false;
  new MutationObserver(records => {
    const host = document.querySelector("#listing");
    if (!host) return;
    for (const mutation of records) {
      if (mutation.target === host && mutation.attributeName === "aria-busy")
        record("busy", {from:mutation.oldValue, to:host.ariaBusy});
    }
    const skeleton = host.querySelector(".skeleton");
    if (!loading && host.ariaBusy === "true" && skeleton?.getBoundingClientRect().height > 0 &&
        skeleton.checkVisibility({opacityProperty:true, visibilityProperty:true}) && skeleton.offsetWidth > 0) {
      loading = true;
      record("loading", {busy:host.ariaBusy, skeletons:host.querySelectorAll(".skeleton").length});
    }
    if (loading && !done && !skeleton) {
      done = true;
      record("gone", {busy:host.ariaBusy, ready:!!host.querySelector("article .size")});
    }
    const cart = document.querySelector("#cart");
    if (cart && records.some(r => cart.contains(r.target))) {
      record("dom", {text:cart.innerText, boundary:!!cart.querySelector("[data-error-boundary]")});
    }
  }).observe(document, {subtree:true, attributes:true, attributeOldValue:true, childList:true, characterData:true});
  window.untilEvent = (kind, budget) => new Promise((resolve, reject) => {
    const deadline = performance.now() + budget;
    function poll() {
      window.removeEventListener("audit:" + kind, poll);
      cancelAnimationFrame(frame);
      const event = events.find(e => e.kind === kind);
      if (performance.now() > deadline) reject(Error("Deadline exceeded for " + kind));
      else if (event) resolve(event);
      else {
        window.addEventListener("audit:" + kind, poll);
        frame = requestAnimationFrame(poll);
      }
    }
    let frame = 0;
    poll();
  });
})();

