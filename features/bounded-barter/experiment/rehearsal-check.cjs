// Exercise the offline page's event handlers with a minimal DOM, without a browser.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const page = fs.readFileSync(path.join(__dirname, "rehearsal.html"), "utf8");
const source = page.split("<script>")[1].split("</script>")[0];
const elements = {};
const document = {
  getElementById(id) {
    assert(page.includes('id="' + id + '"'));
    return elements[id] ??= {
      value: id === "first" ? "A" : "",
      add(option) { if (option.selected) this.value = String(option.value); },
      focus() {},
    };
  },
};
function Option(text, value, defaultSelected, selected) {
  this.selected = selected;
  this.value = value;
}
vm.runInNewContext(source, { Option, document });
const e = elements;
let count = 0;
for (let a = 0; a < 4; a++) {
  for (let b = 0; b < 4; b++) {
    for (const first of ["A", "B"]) {
      for (let stop = 0; stop <= 12; stop++) {
        e.reset.onclick();
        e.capA.value = String(a);
        e.capB.value = String(b);
        e.first.value = first;
        e.first.onchange();
        let k = first;
        const x = { A: 0, B: 0 }, y = { A: 0, B: 0 };
        for (let i = 0; i < stop; i++) {
          const other = k === "A" ? "B" : "A";
          if (i % 2 === 0 && x[k] === Number(e["cap" + k].value)) {
            assert(e.send.hidden);
            break;
          }
          assert(!e.send.hidden);
          if (i % 2 === 0) {
            assert(e.send.textContent.endsWith(k));
            x[k]++;
          } else {
            assert(e.send.textContent.endsWith(other));
            y[other]++;
            k = other;
          }
          e.send.onclick();
        }
        if (!e.stop.hidden) e.stop.onclick();
        assert(e.notice.innerHTML.includes(
          `A released ${x.A} and kept ${y.A}. B released ${x.B} and kept ${y.B}.`));
        assert(e.send.hidden);
        count++;
      }
    }
  }
}
console.log(count, "rehearsal paths checked");
