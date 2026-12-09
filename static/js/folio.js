const menuButton = document.querySelector('.menu-toggle');
if (menuButton) {
  menuButton.addEventListener('click', () => {
    const opened = document.querySelector('#main-nav').classList.toggle('open');
    menuButton.setAttribute('aria-expanded', String(opened));
  });
}
document.querySelectorAll('.account-nav a').forEach(link => {
  if (link.pathname === location.pathname) {
    link.classList.add('active');
    link.setAttribute('aria-current', 'page');
  }
});
const productSelect = document.querySelector('#affiliate-product');
if (productSelect) {
  const linkInput = document.querySelector('#affiliate-link');
  linkInput.value = productSelect.value;
  productSelect.addEventListener('change', () => { linkInput.value = productSelect.value; });
  document.querySelector('#copy-link').addEventListener('click', async () => {
    const status = document.querySelector('#copy-status');
    try {
      await navigator.clipboard.writeText(linkInput.value);
      status.textContent = 'Đã sao chép link.';
    } catch (error) {
      linkInput.select();
      status.textContent = 'Chọn link và nhấn Ctrl+C để sao chép.';
    }
  });
}
