// Loaded only on the public documentation pages of an explicitly configured build.
(() => {
  const root = new URL("./", document.querySelector('link[hreflang="en"]').href);
  if (location.origin !== root.origin || !location.pathname.startsWith(root.pathname) ||
      navigator.globalPrivacyControl || navigator.doNotTrack === "1") return;
  const {id, tag: tagId} = document.currentScript.dataset;
  const key = "japan-travel-skills:analytics";
  const settings = document.querySelector("#stats-settings");
  const panel = document.querySelector("#stats");
  const allowed = () => {
    try { return localStorage.getItem(key) === "yes"; }
    catch { return false; }
  };
  const disable = "ga-disable-" + id;
  let started = false;

  function enable() {
    // Enhanced measurement can read search terms directly from the address bar.
    if (started || !allowed() || location.search) return;
    started = true;
    window[disable] = false;
    window.dataLayer = window.dataLayer || [];
    function tag() { window.dataLayer.push(arguments); }
    tag("consent", "default", {
      analytics_storage: "granted", ad_storage: "denied",
      ad_user_data: "denied", ad_personalization: "denied"
    });
    tag("set", {
      page_location: document.querySelector('link[rel="canonical"]').href,
      page_referrer: document.referrer ? new URL(document.referrer).origin : "",
      allow_google_signals: false, allow_ad_personalization_signals: false,
      cookie_domain: "none", cookie_path: root.pathname, cookie_prefix: "jts",
      cookie_flags: "SameSite=Lax;Secure"
    });
    tag("js", new Date());
    const script = document.createElement("script");
    script.async = true;
    script.src = "https://www.googletagmanager.com/gtm.js?id=" + tagId;
    document.head.append(script);

    function count(name) {
      if (name && allowed()) tag("event", name);
    }
    document.addEventListener("prompt-copied", event => {
      const quote = event.target;
      if (quote.matches(".install-prompt")) count("copy_install_prompt");
      else if (quote.matches(".terminal")) count("copy_install_command");
      else count("copy_prompt");
    });
    const actions = new Map([
      ["kyoto-nara-demo.html", "open_map"],
      ["kyoto-nara-daily.html", "open_daily_plan"],
      ["kyoto-nara-slides.html", "preview_slides"],
      ["kyoto-nara.pptx", "download_slides"]
    ]);
    document.addEventListener("click", event => {
      const link = event.target.closest("a[href]");
      if (link?.origin === root.origin) count(actions.get(link.pathname.split("/").pop()));
    });
  }

  function revoke() {
    window[disable] = true;
    for (const cookie of document.cookie.split(";")) {
      const name = cookie.trim().split("=")[0];
      if (name.startsWith("jts_ga")) {
        document.cookie = name + "=; Max-Age=0; Path=" + root.pathname + "; Secure";
      }
    }
    if (started) location.reload();
  }

  try { panel.hidden = Boolean(location.search) || localStorage.getItem(key) !== null; }
  catch { return; }
  settings.hidden = false;
  settings.onclick = () => {
    panel.hidden = !panel.hidden;
    if (!panel.hidden) panel.querySelector("button").focus();
  };
  panel.addEventListener("click", event => {
    if (!event.target.matches("button")) return;
    try { localStorage.setItem(key, event.target.value); }
    catch { panel.hidden = true; return; }
    panel.hidden = true;
    if (allowed()) enable();
    else revoke();
  });
  window.addEventListener("storage", event => {
    if ((event.key === key || event.key === null) && started && !allowed()) revoke();
  });
  enable();
})();
