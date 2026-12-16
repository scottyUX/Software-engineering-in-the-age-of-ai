(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    var summaryEl = document.getElementById("test-summary");
    var resultsEl = document.getElementById("test-results");
    var summary = globalThis.QuoteAppTests.run();

    summaryEl.textContent = "Passed: " + summary.passed + ", Failed: " + summary.failed;
    summaryEl.setAttribute("data-status", summary.failed === 0 ? "pass" : "fail");

    for (var i = 0; i < summary.results.length; i += 1) {
      var item = summary.results[i];
      var li = document.createElement("li");
      li.textContent = (item.ok ? "[PASS] " : "[FAIL] ") + item.name + (item.error ? " — " + item.error : "");
      resultsEl.appendChild(li);
    }
  });
})();
