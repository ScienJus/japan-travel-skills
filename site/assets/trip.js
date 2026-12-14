// Direct links from local search should reveal the matching example.
function revealExample() {
  const target = document.getElementById(location.hash.slice(1));
  if (!target?.matches(".uses details")) return;
  target.open = true;
  target.scrollIntoView();
}
// A second search for the same closed example does not change the hash.
document.querySelector(".finder").addEventListener("click", event => {
  const link = event.target.closest("a");
  if (link && link.hash === location.hash) revealExample();
});
window.addEventListener("hashchange", revealExample);
revealExample();

// Only the scenery follows the scroll. Keep text, focus and normal scrolling in place.
const landscape = document.querySelector(".landscape");
const itinerary = document.querySelector(".route-map");
const line = itinerary.querySelector(".directions");
const length = itinerary.querySelector("#itinerary").getTotalLength();
line.style.strokeDasharray = length;
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const clamp = n => Math.max(0, Math.min(1, n));
let frameId, lastProgress, lastTravel;

function paintScroll() {
  frameId = 0;
  const top = itinerary.getBoundingClientRect().top;
  const progress = reduced.matches ? 1 : clamp((.96 - top / window.innerHeight) / .65);
  const travel = reduced.matches ? 0 : clamp(window.scrollY / landscape.offsetHeight);
  if (travel !== lastTravel) {
    landscape.style.setProperty("--travel", travel);
    lastTravel = travel;
  }
  if (progress !== lastProgress) {
    line.style.strokeDashoffset = length * (1 - progress);
    itinerary.style.setProperty("--arrival", clamp((progress - .76) / .24));
    lastProgress = progress;
  }
}

function queuePaint() {
  if (!frameId) frameId = requestAnimationFrame(paintScroll);
}

function followScroll() {
  if (reduced.matches) window.removeEventListener("scroll", queuePaint);
  else window.addEventListener("scroll", queuePaint, {passive: true});
  queuePaint();
}

reduced.addEventListener("change", followScroll);
window.addEventListener("resize", queuePaint);
window.addEventListener("pageshow", queuePaint);
new ResizeObserver(queuePaint).observe(document.querySelector(".uses"));
followScroll();
