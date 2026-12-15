(() => {
  const feedback = document.querySelector('main [role="alert"], main .notice[role="status"]');
  if (feedback) {
    feedback.tabIndex = -1;
    feedback.focus({ preventScroll: true });
  }

  const isoToVi = iso => {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec((iso || '').trim());
    return match ? `${match[3]}/${match[2]}/${match[1]}` : '';
  };

  const viToIso = text => {
    const match = /^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/.exec((text || '').trim());
    if (!match) return null;
    const day = Number(match[1]);
    const month = Number(match[2]);
    const year = Number(match[3]);
    if (year < 1900 || year > 2100 || month < 1 || month > 12 || day < 1 || day > 31) return null;
    const probe = new Date(year, month - 1, day);
    if (probe.getFullYear() !== year || probe.getMonth() !== month - 1 || probe.getDate() !== day) return null;
    return `${String(year).padStart(4, '0')}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
  };

  const resolveDateLabel = nativeInput => {
    const explicit = nativeInput.getAttribute('aria-label');
    if (explicit) return explicit;
    let label = null;
    if (nativeInput.id) {
      label = document.querySelector(`label[for="${CSS.escape(nativeInput.id)}"]`);
    }
    if (!label) label = nativeInput.closest('label');
    if (!label) return '';
    const clone = label.cloneNode(true);
    clone.querySelectorAll('input, select, button, .vi-date-wrap').forEach(el => el.remove());
    return clone.textContent.replace(/\s+/g, ' ').trim();
  };

  const enhanceDateInput = nativeInput => {
    if (!nativeInput || nativeInput.dataset.viDate === '1') return;
    nativeInput.dataset.viDate = '1';

    const labelText = resolveDateLabel(nativeInput);
    const wrap = document.createElement('span');
    wrap.className = 'vi-date-wrap';
    nativeInput.parentNode.insertBefore(wrap, nativeInput);

    nativeInput.classList.add('vi-date-native');
    nativeInput.tabIndex = -1;
    nativeInput.setAttribute('aria-hidden', 'true');

    const displayInput = document.createElement('input');
    displayInput.type = 'text';
    displayInput.className = 'vi-date-display';
    displayInput.inputMode = 'numeric';
    displayInput.maxLength = 10;
    displayInput.placeholder = 'dd/mm/yyyy';
    displayInput.autocomplete = 'off';
    if (labelText) {
      displayInput.setAttribute('aria-label', labelText);
    }
    if (nativeInput.getAttribute('aria-describedby')) {
      displayInput.setAttribute('aria-describedby', nativeInput.getAttribute('aria-describedby'));
    }
    displayInput.value = isoToVi(nativeInput.value);

    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'vi-date-btn';
    button.tabIndex = -1;
    button.setAttribute('aria-label', labelText ? `Mở lịch chọn ${labelText.toLowerCase()}` : 'Mở lịch chọn ngày');
    const icon = document.createElement('img');
    icon.className = 'vi-date-icon';
    icon.src = '/static/media/calendar.svg';
    icon.width = 16;
    icon.height = 16;
    icon.alt = '';
    button.appendChild(icon);

    wrap.append(nativeInput, displayInput, button);

    const validateBounds = iso => {
      if (!iso) return '';
      if (nativeInput.min && iso < nativeInput.min) {
        return `Ngày phải từ ${isoToVi(nativeInput.min) || nativeInput.min} trở đi.`;
      }
      if (nativeInput.max && iso > nativeInput.max) {
        return `Ngày không được sau ${isoToVi(nativeInput.max) || nativeInput.max}.`;
      }
      return '';
    };

    const syncState = () => {
      displayInput.disabled = nativeInput.disabled;
      button.disabled = nativeInput.disabled;
      displayInput.required = nativeInput.required;
      const raw = displayInput.value.trim();
      if (!nativeInput._viDateFormatError) {
        const parsed = raw ? viToIso(raw) : '';
        if (!raw && nativeInput.required) {
          nativeInput._viDateInvalid = true;
          displayInput.setCustomValidity('Vui lòng chọn ngày theo định dạng dd/mm/yyyy.');
        } else if (parsed) {
          const boundsMsg = validateBounds(parsed);
          nativeInput._viDateInvalid = Boolean(boundsMsg);
          displayInput.setCustomValidity(boundsMsg);
        } else if (!raw) {
          nativeInput._viDateInvalid = false;
          displayInput.setCustomValidity('');
        }
      }
      const isInvalid = Boolean(nativeInput._viDateInvalid || nativeInput.getAttribute('aria-invalid') === 'true');
      if (isInvalid) displayInput.setAttribute('aria-invalid', 'true');
      else displayInput.removeAttribute('aria-invalid');
    };

    nativeInput._viDateDisplay = displayInput;
    nativeInput._viDateInvalid = false;
    nativeInput._viDateFormatError = false;
    nativeInput._syncStateViDate = syncState;
    nativeInput._syncViDate = () => {
      displayInput.value = isoToVi(nativeInput.value);
      nativeInput._viDateInvalid = false;
      nativeInput._viDateFormatError = false;
      displayInput.setCustomValidity('');
      syncState();
    };

    new MutationObserver(syncState).observe(nativeInput, {
      attributes: true,
      attributeFilter: ['disabled', 'required', 'aria-invalid', 'min', 'max'],
    });

    nativeInput.addEventListener('focus', () => {
      if (!displayInput.disabled) displayInput.focus();
    });

    button.addEventListener('click', () => {
      if (nativeInput.disabled) return;
      if (typeof nativeInput.showPicker === 'function') {
        try {
          nativeInput.showPicker();
          return;
        } catch (_) {}
      }
      nativeInput.focus();
      nativeInput.click();
    });

    let syncingFromDisplay = false;
    nativeInput.addEventListener('change', () => {
      if (syncingFromDisplay) return;
      displayInput.value = isoToVi(nativeInput.value);
      nativeInput._viDateFormatError = false;
      nativeInput._viDateInvalid = false;
      displayInput.setCustomValidity('');
      syncState();
    });

    const emitNative = events => {
      syncingFromDisplay = true;
      try {
        events.forEach(name => nativeInput.dispatchEvent(new Event(name, { bubbles: true })));
      } finally {
        syncingFromDisplay = false;
      }
    };

    displayInput.addEventListener('input', () => {
      const raw = displayInput.value.trim();
      if (!raw) {
        nativeInput._viDateFormatError = false;
        if (!nativeInput.required) {
          nativeInput.value = '';
          nativeInput._viDateInvalid = false;
          displayInput.setCustomValidity('');
          syncState();
          emitNative(['input', 'change']);
        } else {
          nativeInput._viDateInvalid = true;
          displayInput.setCustomValidity('Vui lòng chọn ngày theo định dạng dd/mm/yyyy.');
        }
        return;
      }
      const iso = viToIso(raw);
      if (iso) {
        nativeInput._viDateFormatError = false;
        nativeInput.value = iso;
        const boundsMsg = validateBounds(iso);
        nativeInput._viDateInvalid = Boolean(boundsMsg);
        displayInput.setCustomValidity(boundsMsg);
        syncState();
        emitNative(['input', 'change']);
      } else {
        nativeInput._viDateFormatError = true;
        nativeInput._viDateInvalid = true;
        displayInput.setCustomValidity('Nhập ngày theo định dạng dd/mm/yyyy (ví dụ 15/12/2026).');
      }
    });

    displayInput.addEventListener('invalid', syncState);

    const commitDisplay = () => {
      const raw = displayInput.value.trim();
      if (!raw) {
        nativeInput._viDateFormatError = false;
        if (nativeInput.required) {
          nativeInput._viDateInvalid = true;
          displayInput.setCustomValidity('Vui lòng chọn ngày theo định dạng dd/mm/yyyy.');
          syncState();
          emitNative(['input', 'change']);
        } else {
          nativeInput.value = '';
          nativeInput._viDateInvalid = false;
          displayInput.setCustomValidity('');
          syncState();
          emitNative(['change']);
        }
        return;
      }
      const iso = viToIso(raw);
      if (iso) {
        nativeInput._viDateFormatError = false;
        displayInput.value = isoToVi(iso);
        nativeInput.value = iso;
        const boundsMsg = validateBounds(iso);
        nativeInput._viDateInvalid = Boolean(boundsMsg);
        displayInput.setCustomValidity(boundsMsg);
        syncState();
        emitNative(['input', 'change']);
      } else {
        nativeInput._viDateFormatError = true;
        nativeInput._viDateInvalid = true;
        displayInput.setCustomValidity('Nhập ngày theo định dạng dd/mm/yyyy (ví dụ 15/12/2026).');
        syncState();
        emitNative(['input', 'change']);
      }
    };

    displayInput.addEventListener('change', commitDisplay);
    displayInput.addEventListener('blur', commitDisplay);
    syncState();
  };

  const enhanceAllDateInputs = (root = document) => {
    const hasEnhancedReport = Boolean(document.querySelector('#report-form[data-editable="1"]') && document.querySelector('#absence-entry'));
    root.querySelectorAll('input[type="date"]').forEach(input => {
      if (hasEnhancedReport && input.closest('#roster-fallback')) return;
      enhanceDateInput(input);
    });
  };

  enhanceAllDateInputs(document);

  document.querySelectorAll('form[data-confirm]').forEach(form => {
    form.addEventListener('submit', event => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  document.querySelectorAll('.registration-form').forEach(form => {
    const fromDay = form.querySelector('#from-day');
    const toDay = form.querySelector('#to-day');
    const fromHour = form.querySelector('#from-hour');
    const toHour = form.querySelector('#to-hour');
    const validateRange = () => {
      if (fromDay && toDay) {
        toDay.min = fromDay.value;
        const badRange = Boolean(toDay.value && fromDay.value && toDay.value < fromDay.value);
        toDay.setCustomValidity(badRange ? 'Ngày về phải từ ngày đi trở đi.' : '');
        if (badRange) toDay.setAttribute('aria-invalid', 'true');
        else toDay.removeAttribute('aria-invalid');
        if (toDay._viDateDisplay && !toDay._viDateInvalid) {
          toDay._viDateDisplay.setCustomValidity(badRange ? 'Ngày về phải từ ngày đi trở đi.' : '');
        }
        if (toDay._syncStateViDate) toDay._syncStateViDate();
      }
      if (fromHour && toHour) {
        toHour.min = fromHour.value;
        toHour.setCustomValidity(toHour.value && Number(toHour.value) < Number(fromHour.value) ? 'Giờ về phải từ giờ đi trở đi.' : '');
      }
    };
    form.addEventListener('input', validateRange);
    form.addEventListener('submit', event => {
      validateRange();
      if (!form.reportValidity()) { event.preventDefault(); return; }
      const button = form.querySelector('button[type="submit"]');
      if (button) { button.disabled = true; button.textContent = 'Đang lưu…'; }
      form.setAttribute('aria-busy', 'true');
    });
    validateRange();
  });

  const tableColumnHeaders = tbl => {
    const rows = [...tbl.querySelectorAll('thead tr')];
    if (!rows.length) return [];
    const grid = [];
    rows.forEach((tr, r) => {
      grid[r] = grid[r] || [];
      let c = 0;
      [...tr.children].forEach(th => {
        while (grid[r][c] !== undefined) c += 1;
        const rs = th.rowSpan || 1;
        const cs = th.colSpan || 1;
        const label = th.textContent.trim();
        for (let rr = r; rr < r + rs; rr += 1) {
          grid[rr] = grid[rr] || [];
          for (let cc = c; cc < c + cs; cc += 1) {
            grid[rr][cc] = label;
          }
        }
        c += cs;
      });
    });
    return grid[rows.length - 1] || [];
  };

  // Dim zero counts and highlight active absence figures for fast scanning.
  document.querySelectorAll('.workspace-table').forEach(tbl => {
    const headers = tableColumnHeaders(tbl);
    const absentIdx = headers.lastIndexOf('Vắng');
    const reasonHeaders = new Set(['Công tác', 'Đi học', 'Phép', 'Ốm', 'Nghỉ chờ', 'Thai sản']);
    tbl.querySelectorAll('tbody tr:not(.total-row)').forEach(tr => {
      const cells = [...tr.children];
      cells.forEach((cell, idx) => {
        if (cell.tagName !== 'TD' || !cell.classList.contains('number')) return;
        const txt = cell.textContent.trim();
        if (txt === '0' || txt === '—') {
          cell.dataset.val = 'zero';
        } else {
          const num = Number(txt);
          if (Number.isFinite(num) && num > 0) {
            if (idx === absentIdx) cell.dataset.val = 'alert';
            else if (reasonHeaders.has(headers[idx])) cell.dataset.val = 'active';
          }
        }
      });
    });
  });

  // Quick search & status filter on /today.
  const todayToolbar = document.querySelector('#today-toolbar');
  const todayTable = document.querySelector('#today-units-table');
  if (todayToolbar && todayTable) {
    todayToolbar.hidden = false;
    const searchInput = document.querySelector('#today-unit-search');
    const filterCount = document.querySelector('#today-filter-count');
    const pills = [...todayToolbar.querySelectorAll('[data-today-filter]')];
    const baseMeta = filterCount ? filterCount.textContent : '';
    const tbody = todayTable.querySelector('tbody');
    const headers = tableColumnHeaders(todayTable);
    const absentCol = headers.indexOf('Vắng');
    let activeMode = 'all';

    const applyTodayFilter = () => {
      const query = (searchInput ? searchInput.value : '').trim().toLowerCase();
      const rows = [...tbody.querySelectorAll('tr:not(.total-row)')];
      const branches = [];
      let currentBranch = null;
      rows.forEach(tr => {
        if (tr.classList.contains('branch-row')) {
          currentBranch = { branch: tr, subs: [] };
          branches.push(currentBranch);
        } else if (tr.classList.contains('sub-unit-row') && currentBranch) {
          currentBranch.subs.push(tr);
        } else {
          currentBranch = null;
        }
      });

      const matchesRow = tr => {
        const unitCell = tr.querySelector('.unit-cell');
        const name = (unitCell ? unitCell.textContent : '').toLowerCase();
        if (query && !name.includes(query)) return false;
        if (activeMode === 'pending') return !!tr.querySelector('.workspace-status.is-pending');
        if (activeMode === 'absent') {
          const cell = absentCol >= 0 ? tr.children[absentCol] : null;
          return cell && Number(cell.textContent.trim()) > 0;
        }
        return true;
      };

      let visibleUnits = 0;
      const matchedBranches = new Set();
      rows.forEach(tr => {
        if (tr.classList.contains('branch-row')) return;
        const ok = matchesRow(tr);
        tr.classList.toggle('is-filtered-out', !ok);
        if (ok) visibleUnits += 1;
      });
      branches.forEach(b => {
        const branchNameOk = query && (b.branch.querySelector('.unit-cell')?.textContent || '').toLowerCase().includes(query);
        if (branchNameOk && activeMode === 'all') {
          b.subs.forEach(sub => {
            if (sub.classList.contains('is-filtered-out')) {
              sub.classList.remove('is-filtered-out');
              visibleUnits += 1;
            }
          });
        }
        const anySub = b.subs.some(sub => !sub.classList.contains('is-filtered-out'));
        b.branch.classList.toggle('is-filtered-out', !anySub);
        if (anySub) matchedBranches.add(b.branch);
      });

      if (filterCount) {
        filterCount.textContent = (query || activeMode !== 'all') ? `Hiển thị ${visibleUnits} đơn vị` : baseMeta;
      }
    };

    pills.forEach(btn => {
      btn.addEventListener('click', () => {
        activeMode = btn.dataset.todayFilter;
        pills.forEach(p => p.classList.toggle('is-active', p === btn));
        applyTodayFilter();
      });
    });
    if (searchInput) searchInput.addEventListener('input', applyTodayFilter);
  }

  const report = document.querySelector('#report-form');
  if (!report) return;
  let reportDirty = false;
  const unitSelect = document.querySelector('.legacy-unit-picker select');
  if (unitSelect && unitSelect.form) {
    let lastUnitValue = unitSelect.value;
    unitSelect.addEventListener('change', () => {
      if (!reportDirty || window.confirm('Chuyển sang đơn vị khác? Các thay đổi chưa lưu sẽ bị bỏ.')) {
        lastUnitValue = unitSelect.value;
        unitSelect.form.submit();
      } else {
        unitSelect.value = lastUnitValue;
      }
    });
  }
  if (report.dataset.editable !== '1') return;
  const selects = [...report.querySelectorAll('.status-select')];
  const counter = document.querySelector('#roster-count');
  const update = () => {
    const present = selects.filter(select => select.value === 'present').length;
    if (counter) counter.textContent = `${present} có mặt · ${selects.length - present} vắng / ${selects.length} cán bộ`;
  };
  selects.forEach(select => select.addEventListener('change', update));
  update();

  const entry = document.querySelector('#absence-entry');
  const fallback = document.querySelector('#roster-fallback');
  const absentCount = document.querySelector('#VangMat');
  const presentCount = document.querySelector('#CoMat');
  const rows = document.querySelector('#absence-rows');
  const error = document.querySelector('#absence-error');
  const tableRegion = document.querySelector('#divVangMat');
  const noAbsences = document.querySelector('#no-absences');
  const saveState = document.querySelector('#report-save-state');
  const markDirty = () => {
    reportDirty = true;
    if (saveState) saveState.textContent = 'Có thay đổi chưa lưu.';
  };
  report.addEventListener('input', markDirty);
  report.addEventListener('change', markDirty);
  const enhanced = entry && fallback && absentCount && presentCount && rows && error && selects.length > 0;
  let validateEntry = () => true;

  if (enhanced) {
    const reportDay = report.dataset.day || '';
    const people = selects.map(select => {
      const id = select.name.slice('status_'.length);
      const locationControl = report.querySelector(`[name="location_${id}"]`);
      const fromControl = report.querySelector(`[name="absent_from_${id}"]`);
      const toControl = report.querySelector(`[name="absent_to_${id}"]`);
      return {
        id,
        name: select.dataset.personName,
        status: select.value,
        location: locationControl ? locationControl.value : '',
        absentFrom: (fromControl && fromControl.value) || reportDay,
        absentTo: (toControl && toControl.value) || reportDay,
        control: select,
        locationControl,
        fromControl,
        toControl,
      };
    });
    const reasons = [...selects[0].options]
      .filter(option => option.value !== 'present')
      .map(option => ({ value: option.value, label: option.textContent }));

    const message = text => {
      error.textContent = text;
      error.hidden = !text;
    };

    const countValue = () => {
      const value = absentCount.value.trim();
      const count = Number(value);
      return value !== '' && Number.isInteger(count) && count >= 0 && count <= people.length ? count : null;
    };

    const synchronize = (showError = false) => {
      const count = countValue();
      if (count === null || rows.children.length !== count) {
        if (showError) message('Số người vắng phải là số nguyên từ 0 đến tổng quân số.');
        return false;
      }
      const chosen = new Map();
      let problem = '';
      rows.querySelectorAll('tr').forEach(row => {
        const person = row.querySelector('.absentee-person');
        const reason = row.querySelector('.absentee-reason');
        const locationInput = row.querySelector('.absentee-location');
        const fromInput = row.querySelector('.absentee-from');
        const toInput = row.querySelector('.absentee-to');
        [person, reason, locationInput, fromInput, toInput].forEach(el => {
          el.setCustomValidity('');
          el.removeAttribute('aria-invalid');
        });
        const fromVal = fromInput.value || reportDay;
        const toVal = toInput.value || reportDay;
        if (fromInput.value) toInput.min = fromInput.value;
        const locVal = locationInput.value.trim();

        if (!person.value || !reason.value) {
          const control = !person.value ? person : reason;
          control.setCustomValidity('Chọn đầy đủ cán bộ và lý do vắng.');
          control.setAttribute('aria-invalid', 'true');
          problem = problem || 'Chọn đầy đủ họ tên và lý do cho từng cán bộ vắng.';
        } else if (chosen.has(person.value)) {
          person.setCustomValidity('Cán bộ này đã có trong danh sách vắng.');
          person.setAttribute('aria-invalid', 'true');
          problem = problem || 'Mỗi cán bộ chỉ được chọn một lần trong danh sách vắng.';
        } else if (locVal.length > 255) {
          locationInput.setCustomValidity('Địa điểm không được vượt quá 255 ký tự.');
          locationInput.setAttribute('aria-invalid', 'true');
          problem = problem || 'Địa điểm không được vượt quá 255 ký tự.';
        } else if (fromInput._viDateInvalid || toInput._viDateInvalid) {
          const bad = fromInput._viDateInvalid ? fromInput : toInput;
          bad.setAttribute('aria-invalid', 'true');
          problem = problem || 'Nhập ngày theo định dạng dd/mm/yyyy (ví dụ 15/12/2026).';
        } else if (toVal && fromVal && toVal < fromVal) {
          toInput.setCustomValidity('Ngày kết thúc không được nhỏ hơn ngày bắt đầu.');
          toInput.setAttribute('aria-invalid', 'true');
          problem = problem || 'Ngày kết thúc không được nhỏ hơn ngày bắt đầu.';
        } else if (reportDay && ((fromVal && fromVal > reportDay) || (toVal && toVal < reportDay))) {
          const bad = fromVal > reportDay ? fromInput : toInput;
          bad.setCustomValidity('Thời gian vắng phải bao gồm ngày báo cáo.');
          bad.setAttribute('aria-invalid', 'true');
          problem = problem || 'Thời gian vắng phải bao gồm ngày báo cáo.';
        } else {
          chosen.set(person.value, { status: reason.value, location: locVal, absentFrom: fromVal, absentTo: toVal });
        }
        [fromInput, toInput].forEach(el => {
          if (el._syncStateViDate) el._syncStateViDate();
        });
      });
      if (problem) {
        if (showError) message(problem);
        return false;
      }
      people.forEach(person => {
        const entryData = chosen.get(person.id);
        if (entryData) {
          person.control.value = entryData.status;
          if (person.locationControl) person.locationControl.value = entryData.location;
          if (person.fromControl) person.fromControl.value = entryData.absentFrom;
          if (person.toControl) person.toControl.value = entryData.absentTo;
        } else {
          person.control.value = 'present';
          if (person.locationControl) person.locationControl.value = '';
          if (person.fromControl) person.fromControl.value = '';
          if (person.toControl) person.toControl.value = '';
        }
      });
      message('');
      update();
      return true;
    };

    const option = (value, label) => {
      const element = document.createElement('option');
      element.value = value;
      element.textContent = label;
      return element;
    };

    let nextRowId = 0;

    const addRow = initial => {
      const index = rows.children.length + 1;
      const rowId = ++nextRowId;
      const row = document.createElement('tr');
      const personCell = document.createElement('td');
      const reasonCell = document.createElement('td');
      const locationCell = document.createElement('td');
      const periodCell = document.createElement('td');

      const person = document.createElement('select');
      person.className = 'absentee-person';
      person.id = `absentee-person-${rowId}`;
      person.required = true;
      person.setAttribute('aria-label', `Họ tên cán bộ vắng thứ ${index}`);
      person.setAttribute('aria-describedby', 'absence-error');
      person.appendChild(option('', 'Chọn cán bộ'));
      people.forEach(item => { person.appendChild(option(item.id, item.name)); });

      const reason = document.createElement('select');
      reason.className = 'absentee-reason';
      reason.id = `absentee-reason-${rowId}`;
      reason.required = true;
      reason.setAttribute('aria-label', `Lý do vắng của cán bộ thứ ${index}`);
      reason.setAttribute('aria-describedby', 'absence-error');
      reason.appendChild(option('', 'Chọn lý do'));
      reasons.forEach(item => { reason.appendChild(option(item.value, item.label)); });

      const locationInput = document.createElement('input');
      locationInput.type = 'text';
      locationInput.className = 'absentee-location';
      locationInput.id = `absentee-location-${rowId}`;
      locationInput.maxLength = 255;
      locationInput.placeholder = 'Nhập địa điểm (nếu có)';
      locationInput.setAttribute('aria-label', `Địa điểm của cán bộ thứ ${index}`);
      locationInput.setAttribute('aria-describedby', 'absence-error');

      const datesWrap = document.createElement('div');
      datesWrap.className = 'absence-dates';
      const fromInput = document.createElement('input');
      fromInput.type = 'date';
      fromInput.className = 'absentee-from';
      fromInput.id = `absentee-from-${rowId}`;
      fromInput.setAttribute('aria-label', `Từ ngày của cán bộ thứ ${index}`);
      fromInput.setAttribute('aria-describedby', 'absence-error');
      const sep = document.createElement('span');
      sep.setAttribute('aria-hidden', 'true');
      sep.textContent = '–';
      const toInput = document.createElement('input');
      toInput.type = 'date';
      toInput.className = 'absentee-to';
      toInput.id = `absentee-to-${rowId}`;
      toInput.setAttribute('aria-label', `Đến ngày của cán bộ thứ ${index}`);
      toInput.setAttribute('aria-describedby', 'absence-error');

      const actionCell = document.createElement('td');
      const removeBtn = document.createElement('button');
      removeBtn.type = 'button';
      removeBtn.className = 'row-remove-btn';
      removeBtn.textContent = '×';
      removeBtn.title = 'Bỏ dòng này';
      removeBtn.setAttribute('aria-label', `Bỏ cán bộ vắng thứ ${index}`);
      removeBtn.addEventListener('click', () => {
        row.remove();
        const nextCount = rows.children.length;
        absentCount.value = nextCount;
        presentCount.value = people.length - nextCount;
        if (counter) counter.textContent = `${people.length - nextCount} có mặt · ${nextCount} vắng / ${people.length} cán bộ`;
        tableRegion.hidden = nextCount === 0;
        noAbsences.hidden = nextCount !== 0;
        [...rows.children].forEach((tr, idx) => {
          const btn = tr.querySelector('.row-remove-btn');
          if (btn) btn.setAttribute('aria-label', `Bỏ cán bộ vắng thứ ${idx + 1}`);
        });
        synchronize(false);
        markDirty();
      });

      if (initial) {
        person.value = initial.id;
        reason.value = initial.status;
        locationInput.value = initial.location || '';
        fromInput.value = initial.absentFrom || reportDay;
        toInput.value = initial.absentTo || reportDay;
      } else {
        fromInput.value = reportDay;
        toInput.value = reportDay;
      }
      if (fromInput.value) toInput.min = fromInput.value;

      person.addEventListener('change', () => synchronize(true));
      reason.addEventListener('change', () => synchronize(true));
      locationInput.addEventListener('input', () => synchronize(true));
      fromInput.addEventListener('change', () => {
        if (fromInput.value) {
          toInput.min = fromInput.value;
          if (!toInput.value || toInput.value < fromInput.value) {
            toInput.value = fromInput.value;
            if (toInput._syncViDate) toInput._syncViDate();
          }
        }
        synchronize(true);
      });
      toInput.addEventListener('change', () => synchronize(true));

      personCell.appendChild(person);
      reasonCell.appendChild(reason);
      locationCell.appendChild(locationInput);
      datesWrap.append(fromInput, sep, toInput);
      periodCell.appendChild(datesWrap);
      actionCell.appendChild(removeBtn);
      row.append(personCell, reasonCell, locationCell, periodCell, actionCell);
      rows.appendChild(row);
      enhanceDateInput(fromInput);
      enhanceDateInput(toInput);
    };

    const resizeAbsences = (confirmRemoval = false) => {
      const count = countValue();
      absentCount.setCustomValidity('');
      if (count === null) {
        absentCount.setAttribute('aria-invalid', 'true');
        absentCount.setCustomValidity('Nhập số người vắng từ 0 đến tổng quân số.');
        message('Số người vắng phải là số nguyên từ 0 đến tổng quân số.');
        return;
      }
      absentCount.removeAttribute('aria-invalid');
      const removedRows = [...rows.children].slice(count);
      if (confirmRemoval && removedRows.some(row => row.querySelector('.absentee-person').value)
          && !window.confirm(`Giảm còn ${count} người vắng? Thông tin của ${removedRows.length} dòng cuối sẽ được bỏ.`)) {
        absentCount.value = rows.children.length;
        return;
      }
      while (rows.children.length > count) rows.lastElementChild.remove();
      while (rows.children.length < count) addRow();
      presentCount.value = people.length - count;
      if (counter) counter.textContent = `${people.length - count} có mặt · ${count} vắng / ${people.length} cán bộ`;
      tableRegion.hidden = count === 0;
      noAbsences.hidden = count !== 0;
      message('');
      synchronize();
    };

    people.filter(person => person.status !== 'present').forEach(person => addRow(person));
    absentCount.value = rows.children.length;
    resizeAbsences();
    absentCount.addEventListener('change', () => resizeAbsences(true));
    const addAbsenceBtn = document.querySelector('#add-absence-btn');
    if (addAbsenceBtn) {
      addAbsenceBtn.addEventListener('click', () => {
        const cur = countValue();
        if (cur === null || cur >= people.length) return;
        absentCount.value = cur + 1;
        resizeAbsences(false);
        markDirty();
        const lastSelect = rows.lastElementChild && rows.lastElementChild.querySelector('.absentee-person');
        if (lastSelect) lastSelect.focus();
      });
    }
    entry.hidden = false;
    fallback.hidden = true;
    validateEntry = () => synchronize(true);
    // Preserve the original report view's validation hooks.
    window.NguoiVang = resizeAbsences;
    window.Validate = validateEntry;
    report.addEventListener('invalid', () => {
      synchronize(true);
      const invalid = report.querySelector('[aria-invalid="true"]');
      if (invalid) (invalid._viDateDisplay || invalid).focus();
    }, true);
  }

  report.addEventListener('submit', event => {
    if (!validateEntry()) {
      event.preventDefault();
      const invalid = report.querySelector('[aria-invalid="true"]');
      if (invalid) (invalid._viDateDisplay || invalid).focus();
      return;
    }
    const button = report.querySelector('button[type="submit"]');
    if (button) {
      button.disabled = true;
      button.textContent = 'Đang lưu…';
    }
    report.setAttribute('aria-busy', 'true');
    if (saveState) saveState.textContent = 'Đang lưu báo cáo. Vui lòng chờ.';
  });
})();
