import PhotoSwipe from '../vendor/photoswipe.esm.min.js';

const fullscreenIcon = '<svg viewBox="0 0 32 32" width="24" height="24" aria-hidden="true"><path d="M5 12V5h7M20 5h7v7M27 20v7h-7M12 27H5v-7" fill="none" stroke="currentColor" stroke-width="2"/></svg>';

document.querySelectorAll('[data-product-gallery]').forEach((gallery) => {
  const mainButton = gallery.querySelector('[data-gallery-open]');
  const mainImage = gallery.querySelector('[data-gallery-main-image]');
  const thumbnails = [...gallery.querySelectorAll('[data-gallery-thumb]')];
  let currentIndex = 0;

  const items = thumbnails.length
    ? thumbnails.map((thumbnail) => ({
        src: thumbnail.dataset.full,
        width: Number(thumbnail.dataset.width),
        height: Number(thumbnail.dataset.height),
        alt: thumbnail.dataset.alt,
      }))
    : [{
        src: mainButton.dataset.full,
        width: Number(mainButton.dataset.width),
        height: Number(mainButton.dataset.height),
        alt: mainImage.alt,
      }];

  const selectImage = (index) => {
    currentIndex = index;
    const item = items[index];
    mainImage.src = item.src;
    mainImage.alt = item.alt;
    mainButton.dataset.full = item.src;
    mainButton.setAttribute('aria-label', `Увеличить фотографию: ${item.alt}`);
    thumbnails.forEach((thumbnail, thumbnailIndex) => {
      const isActive = thumbnailIndex === index;
      thumbnail.classList.toggle('is-active', isActive);
      thumbnail.setAttribute('aria-pressed', String(isActive));
    });
  };

  const openGallery = () => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const lightbox = new PhotoSwipe({
      dataSource: items,
      index: currentIndex,
      bgOpacity: 0.96,
      showHideAnimationType: reducedMotion ? 'fade' : 'zoom',
      zoomAnimationDuration: reducedMotion ? 0 : 250,
      closeTitle: 'Закрыть',
      zoomTitle: 'Масштаб',
      arrowPrevTitle: 'Предыдущая фотография',
      arrowNextTitle: 'Следующая фотография',
      easing: 'cubic-bezier(.2,0,.2,1)',
      padding: { top: 24, bottom: 24, left: 16, right: 16 },
      wheelToZoom: true,
      pinchToClose: true,
      closeOnVerticalDrag: true,
    });

    lightbox.on('uiRegister', () => {
      if (!document.fullscreenEnabled) return;

      lightbox.ui.registerElement({
        name: 'fullscreen',
        order: 7,
        isButton: true,
        html: fullscreenIcon,
        title: 'Полноэкранный режим',
        onClick: () => {
          const element = lightbox.element;
          if (document.fullscreenElement) {
            document.exitFullscreen();
          } else {
            element.requestFullscreen();
          }
        },
      });
    });

    lightbox.on('change', () => {
      selectImage(lightbox.currIndex);
    });

    lightbox.init();
  };

  thumbnails.forEach((thumbnail, index) => {
    thumbnail.addEventListener('click', () => selectImage(index));
  });
  mainButton.addEventListener('click', openGallery);
});
