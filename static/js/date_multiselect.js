(function () {
  var MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
  var WEEKDAYS = ["Pt", "Sa", "Ça", "Pe", "Cu", "Ct", "Pz"];

  function pad(n) {
    return n < 10 ? "0" + n : "" + n;
  }
  function iso(y, m, d) {
    return y + "-" + pad(m + 1) + "-" + pad(d);
  }
  function formatDay(isoStr) {
    var d = new Date(isoStr + "T00:00:00");
    return d.getDate() + " " + MONTHS[d.getMonth()].slice(0, 3);
  }

  function init(root) {
    var hiddenInput = document.getElementById(root.dataset.datesInput);
    if (!hiddenInput) return;

    var today = new Date();
    var viewYear = today.getFullYear();
    var viewMonth = today.getMonth();
    var selected = [];
    try {
      selected = JSON.parse(hiddenInput.value || "[]");
    } catch (e) {
      selected = [];
    }

    function commit() {
      selected.sort();
      hiddenInput.value = JSON.stringify(selected);
    }

    function toggleDay(cellIso) {
      var idx = selected.indexOf(cellIso);
      if (idx === -1) {
        selected.push(cellIso);
      } else {
        selected.splice(idx, 1);
      }
      commit();
      render();
    }

    function render() {
      root.innerHTML = "";

      var header = document.createElement("div");
      header.className = "drp-header";

      var prevBtn = document.createElement("button");
      prevBtn.type = "button";
      prevBtn.className = "drp-nav-btn";
      prevBtn.textContent = "‹";
      prevBtn.addEventListener("click", function () {
        viewMonth--;
        if (viewMonth < 0) {
          viewMonth = 11;
          viewYear--;
        }
        render();
      });

      var label = document.createElement("span");
      label.className = "drp-month-label";
      label.textContent = MONTHS[viewMonth] + " " + viewYear;

      var nextBtn = document.createElement("button");
      nextBtn.type = "button";
      nextBtn.className = "drp-nav-btn";
      nextBtn.textContent = "›";
      nextBtn.addEventListener("click", function () {
        viewMonth++;
        if (viewMonth > 11) {
          viewMonth = 0;
          viewYear++;
        }
        render();
      });

      header.appendChild(prevBtn);
      header.appendChild(label);
      header.appendChild(nextBtn);
      root.appendChild(header);

      var weekdaysRow = document.createElement("div");
      weekdaysRow.className = "drp-weekdays";
      WEEKDAYS.forEach(function (w) {
        var s = document.createElement("span");
        s.textContent = w;
        weekdaysRow.appendChild(s);
      });
      root.appendChild(weekdaysRow);

      var daysGrid = document.createElement("div");
      daysGrid.className = "drp-days";

      var firstOfMonth = new Date(viewYear, viewMonth, 1);
      var startOffset = (firstOfMonth.getDay() + 6) % 7; // Monday-first grid
      var daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();
      var todayIso = iso(today.getFullYear(), today.getMonth(), today.getDate());

      for (var i = 0; i < startOffset; i++) {
        daysGrid.appendChild(document.createElement("div"));
      }

      for (var day = 1; day <= daysInMonth; day++) {
        var cellIso = iso(viewYear, viewMonth, day);
        var cell = document.createElement("div");
        cell.className = "drp-day";
        cell.textContent = day;

        if (cellIso < todayIso) {
          cell.classList.add("disabled");
        } else {
          if (selected.indexOf(cellIso) !== -1) cell.classList.add("is-selected");
          cell.addEventListener("click", (function (ci) {
            return function () { toggleDay(ci); };
          })(cellIso));
        }
        daysGrid.appendChild(cell);
      }
      root.appendChild(daysGrid);

      var summary = document.createElement("div");
      summary.className = "drp-summary";
      if (selected.length === 0) {
        summary.textContent = "İşin yapılabileceği müsait günleri seç.";
      } else {
        summary.textContent = selected.length + " gün seçildi: " + selected.map(formatDay).join(", ");
      }
      root.appendChild(summary);
    }

    render();
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".date-multiselect").forEach(init);
  });
})();
