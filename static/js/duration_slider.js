(function () {
  function formatHours(value) {
    var n = parseFloat(value);
    if (!n) return "Süre seç";
    var whole = Math.floor(n);
    var half = n - whole === 0.5;
    var label = half ? whole + ",5 saat" : whole + " saat";
    return "~" + label;
  }

  function init(input) {
    var output = input.parentElement.querySelector("[data-duration-label]");
    if (!output) return;
    var update = function () {
      output.textContent = formatHours(input.value);
    };
    input.addEventListener("input", update);
    update();
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-duration-slider]").forEach(init);
  });
})();
