(() => {
  const feedback = document.querySelector('main [role="alert"], main .notice[role="status"]');
  if (feedback) {
    feedback.tabIndex = -1;
    feedback.focus({ preventScroll: true });
  }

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
        toDay.setCustomValidity(toDay.value && toDay.value < fromDay.value ? 'Ngày về phải từ ngày đi trở đi.' : '');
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

  const report = document.querySelector('#report-form');
  if (!report) return;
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
  report.addEventListener('input', () => {
    if (saveState) saveState.textContent = 'Có thay đổi chưa lưu.';
  });
  report.addEventListener('change', () => {
    if (saveState) saveState.textContent = 'Có thay đổi chưa lưu.';
  });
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

    const addRow = initial => {
      const index = rows.children.length + 1;
      const row = document.createElement('tr');
      const personCell = document.createElement('td');
      const reasonCell = document.createElement('td');
      const locationCell = document.createElement('td');
      const periodCell = document.createElement('td');

      const person = document.createElement('select');
      person.className = 'absentee-person';
      person.id = `absentee-person-${index}`;
      person.required = true;
      person.setAttribute('aria-label', `Họ tên cán bộ vắng thứ ${index}`);
      person.setAttribute('aria-describedby', 'absence-error');
      person.appendChild(option('', 'Chọn cán bộ'));
      people.forEach(item => { person.appendChild(option(item.id, item.name)); });

      const reason = document.createElement('select');
      reason.className = 'absentee-reason';
      reason.id = `absentee-reason-${index}`;
      reason.required = true;
      reason.setAttribute('aria-label', `Lý do vắng của cán bộ thứ ${index}`);
      reason.setAttribute('aria-describedby', 'absence-error');
      reason.appendChild(option('', 'Chọn lý do'));
      reasons.forEach(item => { reason.appendChild(option(item.value, item.label)); });

      const locationInput = document.createElement('input');
      locationInput.type = 'text';
      locationInput.className = 'absentee-location';
      locationInput.id = `absentee-location-${index}`;
      locationInput.maxLength = 255;
      locationInput.placeholder = 'Nhập địa điểm (nếu có)';
      locationInput.setAttribute('aria-label', `Địa điểm của cán bộ thứ ${index}`);
      locationInput.setAttribute('aria-describedby', 'absence-error');

      const datesWrap = document.createElement('div');
      datesWrap.className = 'absence-dates';
      const fromInput = document.createElement('input');
      fromInput.type = 'date';
      fromInput.className = 'absentee-from';
      fromInput.id = `absentee-from-${index}`;
      fromInput.setAttribute('aria-label', `Từ ngày của cán bộ thứ ${index}`);
      fromInput.setAttribute('aria-describedby', 'absence-error');
      const sep = document.createElement('span');
      sep.setAttribute('aria-hidden', 'true');
      sep.textContent = '–';
      const toInput = document.createElement('input');
      toInput.type = 'date';
      toInput.className = 'absentee-to';
      toInput.id = `absentee-to-${index}`;
      toInput.setAttribute('aria-label', `Đến ngày của cán bộ thứ ${index}`);
      toInput.setAttribute('aria-describedby', 'absence-error');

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
          if (!toInput.value || toInput.value < fromInput.value) toInput.value = fromInput.value;
        }
        synchronize(true);
      });
      toInput.addEventListener('change', () => synchronize(true));

      personCell.appendChild(person);
      reasonCell.appendChild(reason);
      locationCell.appendChild(locationInput);
      datesWrap.append(fromInput, sep, toInput);
      periodCell.appendChild(datesWrap);
      row.append(personCell, reasonCell, locationCell, periodCell);
      rows.appendChild(row);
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
    entry.hidden = false;
    fallback.hidden = true;
    validateEntry = () => synchronize(true);
    // Preserve the original report view's validation hooks.
    window.NguoiVang = resizeAbsences;
    window.Validate = validateEntry;
    report.addEventListener('invalid', () => {
      synchronize(true);
      const invalid = report.querySelector('[aria-invalid="true"]');
      if (invalid) invalid.focus();
    }, true);
  }

  report.addEventListener('submit', event => {
    if (!validateEntry()) {
      event.preventDefault();
      const invalid = report.querySelector('[aria-invalid="true"]');
      if (invalid) invalid.focus();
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
