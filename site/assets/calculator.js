const calculator = document.querySelector(".calculator");
const fields = [...calculator.querySelectorAll("input, textarea")];
const result = calculator.querySelector("output");
const labels = result.dataset;
const yen = new Intl.NumberFormat(document.documentElement.lang, {
  style: "currency", currency: "JPY", maximumFractionDigits: 0
});

function readYen(value) {
  const normalized = value.trim().normalize("NFKC");
  if (!/^(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(normalized)) return NaN;
  return Number(normalized.replaceAll(",", ""));
}

function updateComparison() {
  let invalid = false;
  const totals = fields.map(field => {
    const raw = field.value.trim();
    const amount = raw.split("\n").reduce((sum, line) => sum + readYen(line), 0);
    const error = raw !== "" && (!Number.isSafeInteger(amount) || (field.id === "price" && amount === 0));
    field.setAttribute("aria-invalid", String(error));
    invalid ||= error;
    return amount;
  });
  const [price, tickets, extras] = totals;
  if (invalid || totals.some(Number.isNaN)) {
    result.textContent = invalid ? labels.invalid : labels.incomplete;
    return;
  }
  const pass = price + extras;
  if (!Number.isSafeInteger(pass)) {
    fields[0].setAttribute("aria-invalid", "true");
    fields[2].setAttribute("aria-invalid", "true");
    result.textContent = labels.invalid;
    return;
  }
  const savings = tickets - pass;
  const verdict = savings === 0 ? labels.equal :
    (savings > 0 ? labels.passSaves : labels.ticketsSave) + " " + yen.format(Math.abs(savings));
  const summary = [labels.tickets + " " + yen.format(tickets),
    labels.pass + " " + yen.format(pass), verdict];
  if (tickets > extras) summary.push(labels.breakEven + " " + yen.format(tickets - extras));
  result.textContent = summary.join("\n");
}

function setAmounts(values) {
  fields.forEach((field, index) => { field.value = values[index]; });
  updateComparison();
}

calculator.addEventListener("input", updateComparison);
document.querySelector("#example-prices").addEventListener("click", () => setAmounts(["14000", "6000\n5500\n4500", "1000"]));
document.querySelector("#clear-prices").addEventListener("click", () => setAmounts(["", "", ""]));
updateComparison();
calculator.hidden = false;
