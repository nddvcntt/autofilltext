(() => {
  const field = document.getElementById('login-password');
  const toggle = document.getElementById('password-toggle');
  if (!field || !toggle) return;
  toggle.hidden = false;
  toggle.addEventListener('click', () => {
    const showing = field.type === 'password';
    field.type = showing ? 'text' : 'password';
    toggle.textContent = showing ? 'Ẩn' : 'Hiện';
    toggle.setAttribute('aria-label', showing ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
    toggle.setAttribute('aria-pressed', String(showing));
  });
})();
