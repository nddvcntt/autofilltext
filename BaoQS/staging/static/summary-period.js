(() => {
  const period = document.getElementById('summary-period');
  const start = document.getElementById('summary-start');
  const end = document.getElementById('summary-end');

  function updatePeriod() {
    for (const label of period.form.querySelectorAll('[data-periods]')) {
      const active = label.dataset.periods.split(' ').includes(period.value);
      const input = label.querySelector('input');
      label.hidden = !active;
      input.disabled = !active;
      input.required = active;
    }
    end.min = start.value;
  }

  period.addEventListener('change', updatePeriod);
  start.addEventListener('input', () => { end.min = start.value; });
  window.addEventListener('pageshow', updatePeriod);
  updatePeriod();
})();
