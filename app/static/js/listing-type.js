/* Shows only the fields that apply to the chosen type of Opus. Without JavaScript every
   field shows, and the server ignores the ones that don't apply. */
(function () {
  var picks = document.querySelectorAll('input[name="listing_type"]');
  if (!picks.length) return;
  function update() {
    var picked = document.querySelector('input[name="listing_type"]:checked');
    var type = picked ? picked.value : '';
    document.querySelectorAll('[data-types]').forEach(function (el) {
      var on = el.dataset.types.split(' ').indexOf(type) !== -1;
      el.hidden = !on;
      var box = el.querySelector('input[type=checkbox]');
      if (!on && box && box.checked) {
        box.checked = false;
        box.dispatchEvent(new Event('change', { bubbles: true }));
      }
    });
    var label = document.querySelector('[data-preview="type"]');
    if (label && picked) label.textContent = picked.dataset.label;
  }
  picks.forEach(function (p) { p.addEventListener('change', update); });
  update();
})();
