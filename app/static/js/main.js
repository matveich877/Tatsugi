document.addEventListener('DOMContentLoaded', () => {
  const roleSelect = document.querySelector('[data-role-select]');
  const roleFields = document.querySelectorAll('[data-role-fields]');
  const updateRoleFields = () => {
    if (!roleSelect) return;
    roleFields.forEach((field) => {
      const roles = field.dataset.roleFields.split(' ');
      field.classList.toggle('is-visible', roles.includes(roleSelect.value));
    });
  };
  if (roleSelect) {
    roleSelect.addEventListener('change', updateRoleFields);
    updateRoleFields();
  }

  const orderForm = document.querySelector('[data-order-form]');
  if (orderForm) {
    const productSelect = orderForm.querySelector('[data-product-select]');
    const sizeSelect = orderForm.querySelector('[data-size-select]');
    const qtyInput = orderForm.querySelector('[data-order-qty]');
    const referralInput = orderForm.querySelector('[data-referral-input]');
    const money = (value) => `${Math.round(value).toLocaleString('ru-RU')} ₽`;
    const setText = (selector, value) => {
      const element = document.querySelector(selector);
      if (element) element.textContent = money(value);
    };
    const updateOrder = () => {
      const option = productSelect.selectedOptions[0];
      let sizePrices = {};
      try { sizePrices = JSON.parse(option?.dataset.sizePrices || '{}'); } catch (_) { sizePrices = {}; }
      const price = Number(sizePrices[sizeSelect.value] ?? option?.dataset.price ?? 0);
      const qty = Math.max(1, Number(qtyInput.value || 1));
      const automaticClub = orderForm.dataset.hasClub === 'true';
      const automaticFederation = orderForm.dataset.hasFederation === 'true';
      const automaticCoach = orderForm.dataset.autoCoach === 'true';
      const hasReferral = referralInput ? referralInput.value.trim().length > 0 : false;
      const hasClub = automaticClub || hasReferral;
      const hasFederation = automaticFederation || hasReferral;
      const hasCoach = automaticCoach || (!automaticClub && hasReferral);
      const discountPercent = automaticClub ? Number(orderForm.dataset.discountPercent || 0) : 10;
      const subtotal = price * qty;
      const discount = hasClub ? subtotal * discountPercent / 100 : 0;
      const total = subtotal - discount;
      setText('[data-order-total]', total);
      setText('[data-order-discount]', discount);
      setText('[data-order-federation]', hasFederation ? total * 0.05 : 0);
      setText('[data-order-coach]', hasCoach ? total * 0.07 : 0);
    };
    const updateSizes = () => {
      const option = productSelect.selectedOptions[0];
      const sizes = (option?.dataset.sizes || '').split(',').filter(Boolean);
      sizeSelect.replaceChildren(...sizes.map((size) => new Option(size, size)));
      updateOrder();
    };
    productSelect.addEventListener('change', updateSizes);
    sizeSelect.addEventListener('change', updateOrder);
    qtyInput.addEventListener('input', updateOrder);
    if (referralInput) referralInput.addEventListener('input', updateOrder);
    updateSizes();
  }

  document.querySelectorAll('[data-copy-target]').forEach((button) => {
    button.addEventListener('click', async () => {
      const input = document.getElementById(button.dataset.copyTarget);
      const feedback = document.querySelector(`[data-copy-feedback="${button.dataset.copyTarget}"]`);
      if (!input) return;
      try {
        await navigator.clipboard.writeText(input.value);
        if (feedback) feedback.textContent = 'Ссылка скопирована';
      } catch (_) {
        input.select();
        document.execCommand('copy');
        if (feedback) feedback.textContent = 'Ссылка выделена и скопирована';
      }
    });
  });
});
