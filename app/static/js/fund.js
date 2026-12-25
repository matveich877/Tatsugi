document.addEventListener('DOMContentLoaded', () => {
  const form = document.querySelector('[data-federation-order]');
  if (!form) return;

  const product = form.querySelector('[data-fund-product]');
  const size = form.querySelector('[data-fund-size]');
  const quantity = form.querySelector('[data-fund-qty]');
  const submit = form.querySelector('[data-fund-submit]');
  const error = form.querySelector('[data-fund-error]');
  const calculation = document.querySelector('.fund-calculation');
  const balance = Number(calculation.querySelector('[data-fund-balance]').dataset.fundBalance);
  const money = (value) => `${value.toLocaleString('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ₽`;

  const updateSizes = () => {
    const selected = product.options[product.selectedIndex];
    const previous = size.value;
    const sizes = (selected.dataset.sizes || '').split(',').filter(Boolean);
    size.replaceChildren(...sizes.map((value) => new Option(value, value)));
    if (sizes.includes(previous)) size.value = previous;
  };

  const update = () => {
    const option = product.options[product.selectedIndex];
    let sizePrices = {};
    try { sizePrices = JSON.parse(option?.dataset.sizePrices || '{}'); } catch (_) { sizePrices = {}; }
    const price = Number(sizePrices[size.value] ?? option?.dataset.price ?? 0);
    const count = Math.max(1, Number(quantity.value) || 1);
    const total = price * count;
    const own = Math.round((total / 1.5) * 100) / 100;
    const brand = total - own;
    document.querySelector('[data-fund-total]').textContent = money(total);
    document.querySelector('[data-fund-own]').textContent = money(own);
    document.querySelector('[data-fund-brand]').textContent = money(brand);
    const insufficient = own > balance;
    error.textContent = insufficient ? 'Для такого количества бонусов пока недостаточно. Уменьшите количество или выберите другой товар.' : '';
    submit.disabled = insufficient;
  };

  product.addEventListener('change', () => { updateSizes(); update(); });
  size.addEventListener('change', update);
  quantity.addEventListener('input', update);
  updateSizes();
  update();
});
