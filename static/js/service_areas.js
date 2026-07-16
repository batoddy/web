(function () {
  function districtBlock(root, name) {
    return root.querySelector('.district-block[data-district="' + CSS.escape(name) + '"]');
  }

  function setSelected(root, path, selected) {
    var name = path.getAttribute("data-district");
    path.classList.toggle("selected", selected);
    var block = districtBlock(root, name);
    if (block) block.style.display = selected ? "" : "none";
  }

  function init(root) {
    var svg = root.querySelector(".istanbul-map");
    if (!svg) return;

    var initialData = {};
    var initialEl = document.getElementById("initial-service-areas");
    if (initialEl) {
      try {
        initialData = JSON.parse(initialEl.textContent);
      } catch (e) {
        initialData = {};
      }
    }

    svg.querySelectorAll(".ilce-path").forEach(function (path) {
      var name = path.getAttribute("data-district");
      var isInitiallySelected = Object.prototype.hasOwnProperty.call(initialData, name);
      setSelected(root, path, isInitiallySelected);

      if (isInitiallySelected) {
        (initialData[name] || []).forEach(function (n) {
          var chip = root.querySelector(
            '.neighborhood-chip[data-district="' + CSS.escape(name) + '"][data-name="' + CSS.escape(n) + '"]'
          );
          if (chip) chip.classList.add("selected");
        });
      }

      path.addEventListener("click", function () {
        setSelected(root, path, !path.classList.contains("selected"));
      });
    });

    root.querySelectorAll(".neighborhood-chip").forEach(function (chip) {
      chip.addEventListener("click", function () {
        chip.classList.toggle("selected");
      });
    });

    var form = root.querySelector("form");
    form.addEventListener("submit", function () {
      var result = {};
      svg.querySelectorAll(".ilce-path.selected").forEach(function (path) {
        var name = path.getAttribute("data-district");
        var block = districtBlock(root, name);
        var chosen = [];
        if (block) {
          block.querySelectorAll(".neighborhood-chip.selected").forEach(function (chip) {
            chosen.push(chip.getAttribute("data-name"));
          });
        }
        result[name] = chosen;
      });
      root.querySelector("#service-areas-json").value = JSON.stringify(result);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var root = document.getElementById("service-areas-app");
    if (root) init(root);
  });
})();
