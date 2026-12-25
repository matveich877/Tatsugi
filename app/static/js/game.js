document.addEventListener('DOMContentLoaded', () => {
  const money = (value) => `${Math.round(value).toLocaleString('ru-RU')} ₽`;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const lab = document.querySelector('[data-bonus-lab]');
  if (lab) {
    const slider = lab.querySelector('[data-game-slider]');
    const button = lab.querySelector('[data-game-start]');
    const status = lab.querySelector('[data-game-status]');
    const nodes = [...lab.querySelectorAll('[data-game-node]')];
    const values = {
      amount: lab.querySelector('[data-game-amount]'),
      parent: lab.querySelector('[data-game-parent]'),
      federation: lab.querySelector('[data-game-federation]'),
      coach: lab.querySelector('[data-game-coach]'),
    };
    let timer = null;
    const isDemo = lab.dataset.mode !== 'production';

    const update = () => {
      const amount = Number(slider.value);
      const paid = amount * 0.9;
      values.amount.textContent = money(amount);
      values.parent.textContent = money(amount * 0.1);
      values.federation.textContent = money(paid * 0.05);
      values.coach.textContent = money(paid * 0.07);
      nodes.forEach((node) => node.classList.remove('is-active', 'is-complete'));
      status.textContent = 'Сумму можно менять — расчёт обновляется сразу.';
    };

    slider.addEventListener('input', () => {
      if (timer) clearTimeout(timer);
      button.disabled = false;
      update();
    });

    button.addEventListener('click', () => {
      if (timer) clearTimeout(timer);
      button.disabled = true;
      nodes.forEach((node) => node.classList.remove('is-active', 'is-complete'));
      const step = reducedMotion ? 0 : 280;
      status.textContent = isDemo ? 'Проводим демо-покупку…' : 'Рассчитываем начисления…';
      nodes.forEach((node, index) => {
        setTimeout(() => {
          nodes.forEach((item) => item.classList.remove('is-active'));
          node.classList.add('is-active');
          if (index > 0) nodes[index - 1].classList.add('is-complete');
          if (index === nodes.length - 1) {
            timer = setTimeout(() => {
              node.classList.remove('is-active');
              node.classList.add('is-complete');
              status.textContent = 'Готово: скидка применена, федерация и тренер получили бонусы.';
              button.disabled = false;
            }, step);
          }
        }, index * step);
      });
    });
    update();
  }

  const rewardScene = document.querySelector('[data-reward-scene]');
  if (rewardScene) {
    const items = [...rewardScene.querySelectorAll('.reward-item')];
    items.forEach((item, index) => {
      const number = item.querySelector('[data-reward-value]');
      if (!number) return;
      const target = Number(number.dataset.rewardValue);
      const duration = reducedMotion ? 0 : 420;
      setTimeout(() => {
        item.classList.add('is-revealed');
        const start = performance.now();
        const tick = (now) => {
          const progress = duration === 0 ? 1 : Math.min(1, (now - start) / duration);
          const eased = 1 - Math.pow(1 - progress, 3);
          number.textContent = money(target * eased);
          if (progress < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      }, reducedMotion ? 0 : index * 180);
    });
  }
});
