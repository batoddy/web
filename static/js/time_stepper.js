(function () {
  function pad(n) {
    return n < 10 ? "0" + n : "" + n;
  }

  function init(root) {
    var field = root.closest(".field");
    if (!field) return;
    var hidden = field.querySelector("[data-time-hidden]");
    var hourEl = root.querySelector("[data-hour-display]");
    var minuteEl = root.querySelector("[data-minute-display]");
    if (!hidden || !hourEl || !minuteEl) return;

    var initial = (hidden.value || "09:00").split(":");
    var state = {
      h: parseInt(initial[0], 10) || 0,
      m: parseInt(initial[1], 10) || 0,
    };

    function render() {
      hourEl.textContent = pad(state.h);
      minuteEl.textContent = pad(state.m);
      hidden.value = pad(state.h) + ":" + pad(state.m);
    }

    root.querySelectorAll(".time-stepper-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var dir = parseInt(btn.dataset.dir, 10);
        if (btn.dataset.unit === "hour") {
          state.h = (state.h + dir + 24) % 24;
        } else {
          state.m = (state.m + dir * 15 + 60) % 60;
        }
        render();
      });
    });

    render();
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-time-stepper]").forEach(init);
  });
})();
