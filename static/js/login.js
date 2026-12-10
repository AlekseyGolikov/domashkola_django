//static/js/login.js

// показ/скрытие пароля: переключаем тип поля и видимость иконок
// без перерисовки innerHTML — только classList и type
function togglePassShowing(inputId, iconId) {
    const input = document.getElementById(inputId);
    if (!input) return;

    const show = input.type === 'password';   // сейчас скрыт → будем показывать
    input.type = show ? 'text' : 'password';

    const icon = document.getElementById(iconId);
    if (!icon) return;

    // внутри span лежат обе иконки: показываем ту, что соответствует состоянию
    icon.querySelector('.bi-eye-slash')?.classList.toggle('d-none', show);
    icon.querySelector('.bi-eye')?.classList.toggle('d-none', !show);

    // доступность: подсказка скринридеру меняется вместе с состоянием
    icon.setAttribute('aria-label', show ? 'Скрыть пароль' : 'Показать пароль');
}
