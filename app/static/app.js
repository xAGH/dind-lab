(function () {
  const selectedSlugs = new Set();
  let clearAfterSwap = false;

  function updateBulkBar() {
    const count = selectedSlugs.size;
    const bar = document.getElementById('bulk-bar');
    if (!bar) return;
    bar.hidden = count === 0;
    document.getElementById('bulk-count').textContent =
      count === 1 ? '1 seleccionada' : count + ' seleccionadas';

    const allCbs = document.querySelectorAll('.row-check');
    const checkAll = document.getElementById('check-all');
    if (!checkAll || allCbs.length === 0) return;
    const checkedCount = [...allCbs].filter(c => c.checked).length;
    checkAll.indeterminate = checkedCount > 0 && checkedCount < allCbs.length;
    checkAll.checked = checkedCount > 0 && checkedCount === allCbs.length;
  }

  function initCheckboxes() {
    if (clearAfterSwap) {
      selectedSlugs.clear();
      clearAfterSwap = false;
    }
    document.querySelectorAll('.row-check').forEach(cb => {
      cb.checked = selectedSlugs.has(cb.value);
    });
    updateBulkBar();
  }

  // Delegated change handler — survives tbody replacement
  document.body.addEventListener('change', function (evt) {
    const cb = evt.target;
    if (cb.classList.contains('row-check')) {
      cb.checked ? selectedSlugs.add(cb.value) : selectedSlugs.delete(cb.value);
      updateBulkBar();
    }
  });

  document.getElementById('check-all').addEventListener('change', function () {
    document.querySelectorAll('.row-check').forEach(cb => {
      cb.checked = this.checked;
      this.checked ? selectedSlugs.add(cb.value) : selectedSlugs.delete(cb.value);
    });
    updateBulkBar();
  });

  document.body.addEventListener('htmx:afterSettle', initCheckboxes);

  // Table busy veil — shown while a mutation (or manual refresh) updates the
  // table, so the pending state is visible even when the spinner lives on a
  // button far from the table (create, bulk, delete). The 15s background poll
  // and the initial load fire from #sessions-body itself, so they're excluded.
  function fromPoll(evt) {
    return (evt.detail.elt && evt.detail.elt.id === 'sessions-body');
  }
  function sessionsCard() {
    return document.querySelector('.sessions-card');
  }
  document.body.addEventListener('htmx:beforeRequest', function (evt) {
    if (fromPoll(evt)) return;
    const path = evt.detail.requestConfig?.path || '';
    if (path.startsWith('/sessions')) sessionsCard()?.classList.add('is-busy');
  });
  ['htmx:afterRequest', 'htmx:responseError', 'htmx:sendError', 'htmx:timeout']
    .forEach(function (ev) {
      document.body.addEventListener(ev, function (evt) {
        if (fromPoll(evt)) return;
        sessionsCard()?.classList.remove('is-busy');
      });
    });

  document.body.addEventListener('htmx:beforeRequest', function (evt) {
    const path = evt.detail.requestConfig?.path || '';
    if (path === '/sessions/bulk-delete' || path === '/sessions/bulk-stop') {
      clearAfterSwap = true;
    }
  });

  window.getBulkSlugs = function () {
    return [...selectedSlugs].join(',');
  };

  // Copy button — delegated, reads password from data attribute
  document.body.addEventListener('click', function (evt) {
    const btn = evt.target.closest('.copy-btn');
    if (!btn) return;
    const pass = btn.dataset.pass;
    if (!pass) return;
    navigator.clipboard.writeText(pass).then(() => {
      btn.dataset.copied = '1';
      setTimeout(() => delete btn.dataset.copied, 1500);
    });
  });

  // Reveal button — toggles password visibility, survives tbody swaps
  document.body.addEventListener('click', function (evt) {
    const btn = evt.target.closest('.reveal-btn');
    if (!btn) return;
    const cell = btn.closest('.cell-pass');
    const span = cell && cell.querySelector('.pass-text');
    if (!span) return;
    const isHidden = !btn.dataset.revealed;
    span.textContent = isHidden ? span.dataset.pass : '••••••••';
    btn.dataset.revealed = isHidden ? '1' : '';
    btn.setAttribute('title', isHidden ? 'Ocultar contraseña' : 'Mostrar contraseña');
    btn.setAttribute('aria-label', isHidden ? 'Ocultar contraseña' : 'Mostrar contraseña');
  });
}());
