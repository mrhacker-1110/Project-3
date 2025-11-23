// Простая клиентская валидация
document.addEventListener('DOMContentLoaded', () => {
  const forms = document.querySelectorAll('form');
  forms.forEach(f => {
    f.addEventListener('submit', (e) => {
      // optional: you can add custom validation here
    });
  });
  console.log('CareHelp front ready');
});
