//static/js/navigation.js
let autoOpenedHeaders = [];      // заголовки, открытые автоматически при загрузке
let autoOpeningInProgress = false;   // идёт каскад автооткрытия

//Сворачивание автооткрытой ветки
function collapse_auto_opened(){
    autoOpenedHeaders.forEach(function($header){
        const $tab = $header.next('.accordion-collapse');
        if (!$tab.hasClass('show')) return;
        $tab.slideUp(350).removeClass('show');
        $header.find('.accordion-button').addClass('collapsed');
    });
    autoOpenedHeaders = [];
}

//сворачивание всех развёрнутых карточек (используется стикером и кликами по меню)
function collapse_expanded_cards(){
    $('.card-expanded').each(function(){
        // кликаем по видимой стрелке-экспандеру: сработает штатный обработчик,
        // который переключит иконки и вызовет collapse_card() с анимацией
        $(this).find('.card-expander').not('.d-none').trigger('click');
    });
}



//функция разворачивания карточки при клике пользователя
function expand_card($card, card) {
    $card.siblings().addClass('d-none');
    $card.parent().siblings().animate({'width': 0, 'height': 0}, 'slow', function(){
        $(this).addClass('d-none');
    });

    $card.animate({'width': '90%', 'height': '90%'}, 'slow', function(){
        $card.removeClass('card-collapsed').addClass('card-expanded');
        card.expanding();
    });
}

//функция сворачивания карточки при клике пользователя
function collapse_card($card, card) {
    $card.parent().siblings().animate({'width': '100%', 'height': '2.5rem'}, 'slow', function(){
        $(this).removeClass('d-none');
    });

    $card.animate({'width': '18rem', 'height': '15rem'}, 'slow', function(){
        $card.removeClass('card-expanded').addClass('card-collapsed');
        card.collapsing();
        $card.siblings().removeClass('d-none');
    });
}

//общий алгоритм разворачивания и сворачивания карточки кликом пользователя
$(document).on('click', '.card-expander', function(){
    const $card = $(this).closest('.card');
    const id = Number($card.attr('data-card-id'));
    const card = cards.get(id);
    if (!card) return;   // карточка не в Map: неизвестный формат или карта ещё не создана

    // переключаем пару стрелок: текущая прячется, парная показывается
    $(this).toggleClass('d-none')
        .siblings('.card-expander').removeClass('d-none');

    if ($card.hasClass('card-collapsed')) {
        expand_card($card, card);
    }
    else {
        collapse_card($card, card);
    }
});

//раскрытие свёрнутой карточки кликом по её тексту (и по миниатюре)
$(document).on('click', '.card-collapsed .card-text', function(event){
    // не перехватываем клики по ссылкам и элементам форм внутри текста
    if ($(event.target).closest('a, button, input, label, select').length) return;

    const $card = $(this).closest('.card');
    // кликаем по видимой стрелке-экспандеру: сработает штатный обработчик,
    // который переключит иконки и вызовет expand_card() с анимацией
    $card.find('.card-expander').not('.d-none').trigger('click');
});

//навигация по аккордеонному меню
$(document).on('click', '.accordion-header', function(event){
    if (event.isTrigger !== true) {
        // любой пользовательский клик по заголовку сворачивает развёрнутую карточку:
        // заголовок либо выше по её ветке (ветка сейчас свернётся),
        // либо вообще в другой ветке
        collapse_expanded_cards();

        // первый пользовательский клик: если он вне автооткрытой ветки — сворачиваем её
        if (autoOpenedHeaders.length) {
            const $clicked = $(this);
            const isOwnBranch = autoOpenedHeaders.some(function($h){
                return $h.is($clicked) ||
                       $h.next('.accordion-collapse').find($clicked).length > 0;
            });
            if (!isOwnBranch) collapse_auto_opened();
        }
    }

    const $tab = $(this).next('.accordion-collapse');
    if ($tab.is(':animated')) return;   // не мешаем текущей анимации

    // раскрываем/скрываем кликнутую секцию
    $tab.toggle(150).toggleClass('show');
    $(this).find('.accordion-button').toggleClass('collapsed');

    // закрываем все прочие открытые секции уровня curLvl и глубже
    const lvl = $tab.data('lvl');
    $('.accordion-collapse.show')
        .not($tab)
        .filter(function(){ return $(this).data('lvl') >= lvl; })
        .each(function(){
            const $el = $(this);
            $el.slideUp(350).removeClass('show');
            $el.prev().find('.accordion-button').addClass('collapsed');
        });
});

//алгоритм обрабатывает клик по чек-боксам выбора категорий карточек: текста, pdf, видео или картинки
$(document).on('change', 'input[type="checkbox"][name="btncheck"]', function(){
    $(this).closest('.accordion-body')
        .find('.card_' + this.id)
        .each(function(){
            $(this).toggle(150);
        });
});

//алгоритм обрабатывает удаление карточки из меню аккордеон
$(document).on('click', '.btn-delete', function(){
    const card_id = document.getElementById('card_id');
    const $ancestor = $(this).closest('[data-card-id]');
    if (!$ancestor.length) return;

    const id = $ancestor.attr('data-card-id');
    const title = $ancestor.attr('data-card-title');

    if(title.length){
        document.getElementById('card-title').textContent = title;
    }
    else{
        document.getElementById('card-title').textContent = id;
    }
    card_id.value = Number(id);
});

//сворачивание всех открытых веток аккордеона по клику на стикер
$(document).on('click', '#collapse-all-sticker', function(){
    autoOpenedHeaders = [];             // сбрасываем: автооткрытых веток больше нет
    collapse_expanded_cards();          // сворачиваем развёрнутые карточки
    $('.accordion-collapse.show').each(function(){
        const $el = $(this);
        $el.slideUp(350).removeClass('show');
        $el.prev().find('.accordion-button').addClass('collapsed');
    });
});
