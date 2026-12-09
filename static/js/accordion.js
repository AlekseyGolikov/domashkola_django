//static/js/accordion.js

const Accordion = ((user) => {
    let instance = null;

    return class Accordion {
        constructor(user) {
        if(instance === null) {
            this.accordion = document.getElementById('accordion');
            this.item1 = new MenuItem(this.accordion, 'Дошкольники', 1, 'preSchool');
            this.item2 = new MenuItem(this.accordion, 'Начальная школа', 1, 'elSchool');
            this.item3 = new MenuItem(this.accordion, 'Средняя школа', 1, 'hiSchool');
            this.item4 = new MenuItem(this.accordion, 'Познавательные материалы', 1, 'usefullMaterials');

            getMenu(user);

            instance = this;
        }
        return instance;
        }
    }
})();


async function getAccordion(){
    if (document.getElementById('accordion') === null) {
        document.body.classList.add('loaded');
        document.body.classList.remove('loaded_hiding');
        return;
    }

    start_preloader();
    try{
        const response = await fetch('/accounts/get_session_info');
        if (!response.ok) {
            console.error('get_session_info недоступен: HTTP ' + response.status);
            finish_preloader();
            return;
        }

        const user = await response.json();

        if(Number(user.user_id) != 0){
            new Accordion(user);
        }
        else{
            console.log('Никто не авторизован');
        }

        finish_preloader();
    }
    catch(error){
        finish_preloader();
        console.error('Error:', error);
    }
}


var cards = new Map();


class MenuItem {
    _parent;
    _header;
    _level;
    _id;

    _lvl_1_icon =
        `<svg xmlns="http://www.w3.org/2000/svg" width="1em" height="1em" fill="currentColor" class="bi bi-book ms-2 me-2" viewBox="0 0 16 16">
            <path d="M1 2.828c.885-.37 2.154-.769 3.388-.893 1.33-.134 2.458.063 3.112.752v9.746c-.935-.53-2.12-.603-3.213-.493-1.18.12-2.37.461-3.287.811V2.828zm7.5-.141c.654-.689 1.782-.886 3.112-.752 1.234.124 2.503.523 3.388.893v9.923c-.918-.35-2.107-.692-3.287-.81-1.094-.111-2.278-.039-3.213.492V2.687zM8 1.783C7.015.936 5.587.81 4.287.94c-1.514.153-3.042.672-3.994 1.105A.5.5 0 0 0 0 2.5v11a.5.5 0 0 0 .707.455c.882-.4 2.303-.881 3.68-1.02 1.409-.142 2.59.087 3.223.877a.5.5 0 0 0 .78 0c.633-.79 1.814-1.019 3.222-.877 1.378.139 2.8.62 3.681 1.02A.5.5 0 0 0 16 13.5v-11a.5.5 0 0 0-.293-.455c-.952-.433-2.48-.952-3.994-1.105C10.413.809 8.985.936 8 1.783z"/>
        </svg>`;
    _lvl_2_icon =
        `<svg xmlns="http://www.w3.org/2000/svg" width="1em" height="1em" fill="currentColor" class="bi bi-person ms-3 me-2" viewBox="0 0 16 16">
            <path d="M8 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm2-3a2 2 0 1 1-4 0 2 2 0 0 1 4 0Zm4 8c0 1-1 1-1 1H3s-1 0-1-1 1-4 6-4 6 3 6 4Zm-1-.004c-.001-.246-.154-.986-.832-1.664C11.516 10.68 10.289 10 8 10c-2.29 0-3.516.68-4.168 1.332-.678.678-.83 1.418-.832 1.664h10Z"/>
        </svg>`;
    _lvl_3_icon =
        `<svg xmlns="http://www.w3.org/2000/svg" width="1rem" height="1rem" fill="currentColor" class="bi bi-folder ms-4 me-2" viewBox="0 0 16 16">
            <path d="M.54 3.87.5 3a2 2 0 0 1 2-2h3.672a2 2 0 0 1 1.414.586l.828.828A2 2 0 0 0 9.828 3h3.982a2 2 0 0 1 1.992 2.181l-.637 7A2 2 0 0 1 13.174 14H2.826a2 2 0 0 1-1.991-1.819l-.637-7a1.99 1.99 0 0 1 .342-1.31zM2.19 4a1 1 0 0 0-.996 1.09l.637 7a1 1 0 0 0 .995.91h10.348a1 1 0 0 0 .995-.91l.637-7A1 1 0 0 0 13.81 4H2.19zm4.69-1.707A1 1 0 0 0 6.172 2H2.5a1 1 0 0 0-1 .981l.006.139C1.72 3.042 1.95 3 2.19 3h5.396l-.707-.707z"/>
        </svg>`;
    _lvl_4_icon =
        `<svg xmlns="http://www.w3.org/2000/svg" width="1rem" height="1rem" fill="currentColor" class="bi bi-postcard ms-5 me-2" viewBox="0 0 16 16">
            <path fill-rule="evenodd" d="M2 2a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H2ZM1 4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1V4Zm7.5.5a.5.5 0 0 0-1 0v7a.5.5 0 0 0 1 0v-7ZM2 5.5a.5.5 0 0 1 .5-.5H6a.5.5 0 0 1 0 1H2.5a.5.5 0 0 1-.5-.5Zm0 2a.5.5 0 0 1 .5-.5H6a.5.5 0 0 1 0 1H2.5a.5.5 0 0 1-.5-.5Zm0 2a.5.5 0 0 1 .5-.5H6a.5.5 0 0 1 0 1H2.5a.5.5 0 0 1-.5-.5ZM10.5 5a.5.5 0 0 0-.5.5v3a.5.5 0 0 0 .5.5h3a.5.5 0 0 0 .5-.5v-3a.5.5 0 0 0-.5-.5h-3ZM13 8h-2V6h2v2Z"/>
        </svg>`

    constructor(parentNode, header, level, id) {
        this._parent = parentNode;
        this._header = header;
        this._level = level;
        this._id = id;

        const accordion_item = document.createElement('div');
        accordion_item.id = 'item_'+this._id;
        accordion_item.classList.add('accordion-item');

        if(!window.location.href.includes('data/')){
            accordion_item.classList.add('d-none');
        }
        this._parent.appendChild(accordion_item);

        const accordion_header = document.createElement('h2');
        accordion_header.id = 'header_'+this._id;
        accordion_header.classList.add('accordion-header');
        accordion_item.appendChild(accordion_header);

        const accordion_button = document.createElement('button');
        accordion_button.id = 'button_' + this._id;
        accordion_button.classList.add('accordion-button');
        accordion_button.classList.add('collapsed');
        accordion_button.setAttribute('type', 'button');
        const accordion_textNode = document.createTextNode(this._header);
        accordion_button.appendChild(accordion_textNode);
        accordion_header.appendChild(accordion_button);

        const lvl_icon = document.createElement('svg');
        switch (this._level){
            case 1:
                lvl_icon.innerHTML = this._lvl_1_icon;
                break;
            case 2:
                lvl_icon.innerHTML = this._lvl_2_icon;
                break;
            case 3:
                lvl_icon.innerHTML = this._lvl_3_icon;
                break;
            case 4:
                lvl_icon.innerHTML = this._lvl_4_icon;
                break;
        }
        accordion_button.insertBefore(lvl_icon, accordion_textNode);

        const accordion_collapse = document.createElement('div');
        accordion_collapse.id = 'collapse_'+this._id;
        accordion_collapse.classList.add('accordion-collapse');
        accordion_collapse.classList.add('collapse');
        accordion_collapse.setAttribute('data-lvl', this._level);
        accordion_item.appendChild(accordion_collapse);

        const accordion_body = document.createElement('div');
        accordion_body.id = 'body_'+this._id;
        accordion_body.classList.add('accordion-body');
        accordion_body.setAttribute('style', 'padding-bottom: 0;');
        accordion_body.setAttribute('data-id', 'body_'+this._id);
        accordion_collapse.appendChild(accordion_body);
    }
}


function createItem(parentNode, grade, subjects, presentation, formatData, user){
    let href = '';

    let item = new MenuItem(parentNode=parentNode, header=grade.grade_name, level=2, id=grade.grade_code);
    for (let k=0; k<subjects.length; k++){
        item = new MenuItem(parentNode=document.getElementById('body_'+grade.grade_code), header=subjects[k].subject_name, level=3, id=grade.grade_code+subjects[k].subject_code);

        for (let j=0; j<presentation.length; j++){
            item = new MenuItem(parentNode=document.getElementById('body_'+grade.grade_code+subjects[k].subject_code), header=presentation[j].presentation_name, level=4, id=grade.grade_code+subjects[k].subject_code+presentation[j].presentation_code);

            if(user.is_staff){
                const wrap_btn_insert_new_card_area = document.createElement('div');
                wrap_btn_insert_new_card_area.classList.add('d-flex');
                wrap_btn_insert_new_card_area.classList.add('justify-content-center');
                document.getElementById('body_'+grade.grade_code+subjects[k].subject_code+presentation[j].presentation_code).appendChild(wrap_btn_insert_new_card_area);

                const wrap_btn_insert_new_card = document.createElement('a');
                wrap_btn_insert_new_card.classList.add('btn');
                wrap_btn_insert_new_card.classList.add('btn-primary');
                wrap_btn_insert_new_card.classList.add('mb-1');
                wrap_btn_insert_new_card.setAttribute('role', 'button');

                if(!window.location.href.includes('data/')){
                    href = 'data/upload?grade='+grade.grade_code+
                                                    '&subject='+subjects[k].subject_code+
                                                    '&presentation='+presentation[j].presentation_code;
                }
                else
                {
                    href = 'upload?grade='+grade.grade_code+
                                    '&subject='+subjects[k].subject_code+
                                    '&presentation='+presentation[j].presentation_code;
                }
                wrap_btn_insert_new_card.setAttribute('href', href);
                wrap_btn_insert_new_card.textContent = 'Добавить новую запись';
                wrap_btn_insert_new_card_area.appendChild(wrap_btn_insert_new_card);
            }

            const wrap_btn_group = document.createElement('div');
            wrap_btn_group.classList.add('d-flex');
            document.getElementById('body_'+grade.grade_code+subjects[k].subject_code+presentation[j].presentation_code).appendChild(wrap_btn_group);

            const btn_group = document.createElement('div');
            btn_group.classList.add('btn-group');
            btn_group.classList.add('checkbox-group-expanded');
            btn_group.classList.add('flex-grow-1');
            wrap_btn_group.appendChild(btn_group);

            for (let n=0; n<formatData.length; n++){

                item = new CheckboxItem(parentNode=btn_group, header=formatData[n].format_name, level=5, id=grade.grade_code+subjects[k].subject_code+presentation[j].presentation_code+formatData[n].format_code);

            }

            const wrap_content = document.createElement('div');
            wrap_content.id = 'wrap_content_'+grade.grade_code+subjects[k].subject_code+presentation[j].presentation_code;
            wrap_content.classList.add('d-flex');
            wrap_content.classList.add('justify-content-sm-around');
            wrap_content.classList.add('justify-content-center');
            wrap_content.classList.add('mt-5');
            wrap_content.classList.add('flex-row');
            wrap_content.classList.add('flex-wrap');
            wrap_content.classList.add('w-100');
            document.getElementById('body_'+grade.grade_code+subjects[k].subject_code+presentation[j].presentation_code).appendChild(wrap_content);

        }

    }
}

//автоматическое открытие ветки после удаления карточки через меню аккордеон, создания и редактирования новых карточек
function open_saved_path(){
    const params = new URLSearchParams(window.location.search);
    const grade = params.get('grade');
    if (!grade) return;   // параметров нет — аккордеон остаётся как есть

    const subject = params.get('subject');
    const presentation = params.get('presentation');

    // сначала делаем видимыми сами пункты меню (они создаются с d-none)
    const items = [grade];
    if (subject) items.push(grade + subject);
    if (subject && presentation) items.push(grade + subject + presentation);

    items.forEach(function(id){
        $('#item_' + id).removeClass('d-none');
    });

    // собираем цепочку заголовков для клика:
    // 1) визуальные категории-предки пункта grade (внешняя — первой)
    const headers = [];
    $('#collapse_' + grade).parents('.accordion-collapse').each(function(){
        headers.push($(this).prev('.accordion-header'));
    });
    headers.reverse();          // от внешней категории к внутренней

    // 2) затем сама ветка: класс, предмет, презентация
    items.forEach(function(id){
        headers.push($('#collapse_' + id).prev('.accordion-header'));
    });

        // 3) раскрываем кликами — тем же кодом, что и у пользователя
    autoOpenedHeaders = [];
    autoOpeningInProgress = true;
    let i = 0;
    headers.forEach(function($header){
        const $tab = $header.next('.accordion-collapse');
        if (!$header.length || $tab.hasClass('show')) return;
        autoOpenedHeaders.push($header);
        setTimeout(function(){
            $header.trigger('click');
        }, i * 200);
        i++;
    });
    // каскад закончится через i*200 мс; даём запас на последнюю анимацию 150 мс
    setTimeout(function(){ autoOpeningInProgress = false; }, i * 200 + 400);

}



async function getMenu(user){

    try{
        const response = await fetch('/menujson');

        const data = await response.json();
        if(response.ok){
            for (let i=0; i<data.grades.length; i++){
                switch (data.grades[i].grade_code){
                    case '1_2':
                    case '2_3':
                    case '3_5':
                    case '5_7':
                        createItem(document.getElementById('body_preSchool'), data.grades[i], data.subjects, data.presentation, data.formatData, user)
                        break;
                    case '1':
                    case '2':
                    case '3':
                    case '4':
                        createItem(document.getElementById('body_elSchool'), data.grades[i], data.subjects, data.presentation, data.formatData, user)
                        break;
                    case '5':
                    case '6':
                    case '7':
                    case '8':
                    case '9':
                    case '10':
                    case '11':
                        createItem(document.getElementById('body_hiSchool'), data.grades[i], data.subjects, data.presentation, data.formatData, user)
                        break;
                    case 'psyho':
                        createItem(document.getElementById('body_usefullMaterials'), data.grades[i], data.subjects, data.presentation, data.formatData, user)
                        break;
                }
            }
            addContent(data.content, user);
            open_saved_path();      // ← раскрываем ветку из URL
        }

    }
    catch(error){
        console.error('Error:', error);
        const errorMsg = 'ошибка при формировании меню Accordion: '+error;
        $('#errorAccordion').html(errorMsg).removeClass('d-none');
        $('#accordion').addClass('d-none');
        finish_preloader()
    }
    // navigation();
}


function addContent(data, user){
    let note;

    for (let i=0; i<data.length; i++){
        parentNode = document.getElementById('wrap_content_'+data[i].grade_id+data[i].subject_id+data[i].presentation_id);
        createNote(parentNode, data[i], user);
        note = document.getElementById(data[i].grade_id+data[i].subject_id+data[i].presentation_id+data[i].formatData_id);
        note.checked = true;
    }
    finish_preloader();
}

function start_preloader() {
    document.body.classList.remove('loaded');
    document.body.classList.remove('loaded_hiding');
}

    //Завершение работы прелоадера
function finish_preloader() {
    if (document.body.classList.contains('loaded_hiding')) return;

    document.body.classList.add('loaded_hiding');
    setTimeout(() => {
        document.body.classList.add('loaded');
        document.body.classList.remove('loaded_hiding');
    }, 300);
}



class CheckboxItem {

    constructor(parentNode, header, level, id) {
        this._parent = parentNode;
        this._header = header;
        this._level = level;
        this._id = id;

        const btn_check = document.createElement('input');
        btn_check.id = this._id;
        btn_check.setAttribute('type', 'checkbox');
        btn_check.setAttribute('name', 'btncheck');
        btn_check.classList.add('btn-check');
        btn_check.setAttribute('autocomplete', 'off');

        this._parent.appendChild(btn_check);

        const btn_label = document.createElement('label');
        btn_label.setAttribute('for', this._id);
        btn_label.classList.add('btn');
        btn_label.classList.add('btn-outline-primary');
        this._parent.appendChild(btn_label);

        const check_textNode = document.createTextNode(this._header);
        btn_label.appendChild(check_textNode);
    }
}


function createNote(parentNode, data, user){

    cards.set(data.id, new FactoryCard(parentNode, data, user).getCard());
    cards.get(data.id).collapsing();

    switch(data.grade_id){
        case '1_2':
        case '2_3':
        case '3_5':
        case '5_7':
            $('#item_preSchool').removeClass('d-none');
            break;
        case '1':
        case '2':
        case '3':
        case '4':
            $('#item_elSchool').removeClass('d-none');
            break;
        case '5':
        case '6':
        case '7':
        case '8':
        case '9':
        case '10':
        case '11':
            $('#item_hiSchool').removeClass('d-none');
            break;
        case 'psyho':
            $('#item_usefullMaterials').removeClass('d-none');
            break;
    }

    $('#item_'+data.grade_id).removeClass('d-none');
    $('#item_'+data.grade_id+data.subject_id).removeClass('d-none');
    $('#item_'+data.grade_id+data.subject_id+data.presentation_id).removeClass('d-none');

}

class FactoryCard {
    constructor(parentNode, data, user){
        this._parentNode = parentNode;
        this._data = data;
        this._user = user;
    }

    getCard() {
        switch (this._data.formatData_id) {
            case 'text':  return new TextViewerCard(this._parentNode, this._data, this._user);
            case 'files': return new PdfViewerCard(this._parentNode, this._data, this._user);
            case 'movies': return new VideoViewerCard(this._parentNode, this._data, this._user);
            case 'images': return new ImageViewerCard(this._parentNode, this._data, this._user);
            default: return;
        }
    }
}

class TemplateCard {
    _card;
    _card_body;
    _data;
    _user;

    _view_area_prefix;
    _footer_format;
    _use_footer_link;
    _trancate_sizes;

    constructor(parentNode, data, user, config = {}) {
        this._data = data;
        this._user = user;
        this._view_area_prefix = config.view_area_prefix || '';
        this._footer_format = config.footer_format || '';
        this._use_footer_link = config.use_footer_link !== undefined
            ? config.use_footer_link
            : true;
        this._trancate_sizes = config.trancate_sizes || text_trancate_sizes;

        this._card = document.createElement('div');
        this._card.id = 'card_' + data.id + '_' + data.grade_id + data.subject_id + data.presentation_id + data.formatData_id;
        this._card.classList.add('card_' + data.grade_id + data.subject_id + data.presentation_id + data.formatData_id);
        this._card.classList.add('card');
        this._card.classList.add('card-collapsed');
        this._card.classList.add('shadow');
        this._card.classList.add('mb-3');
        this._card.classList.add('bg-body-tertiary');
        this._card.classList.add('rounded');
        this._card.classList.add('card-item');
        this._card.setAttribute('data-card-id', data.id);
        this._card.setAttribute('data-card-title', data.title);
        parentNode.appendChild(this._card);

        this._card_body = document.createElement('div');
        this._card.appendChild(this._card_body);
        this._card_body.classList.add('card-body');
        this._card_body.classList.add('d-flex');
        this._card_body.classList.add('flex-column');
        this._card_body.classList.add('h-100');
        this._card_body.classList.add('position-relative');

        switch(data.formatData_id){
            case "text": this._card_body.innerHTML = "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1rem\" height=\"1rem\" fill=\"#0d6efd\""
                                                        + "class=\"bi bi-card-text position-absolute top-0 end-0 m-2\" viewBox=\"0 0 16 16\">"
                                                        + "<path d=\"M14.5 3a.5.5 0 0 1 .5.5v9a.5.5 0 0 1-.5.5h-13a.5.5 0 0 1-.5-.5v-9a.5.5 0 0 1 .5-.5h13zm-13-1A1.5 1.5 0 0 0 0 3.5v9A1.5 1.5 0 0 0 1.5 14h13a1.5 1.5 0 0 0 1.5-1.5v-9A1.5 1.5 0 0 0 14.5 2h-13z\"/>"
                                                        + "<path d=\"M3 5.5a.5.5 0 0 1 .5-.5h9a.5.5 0 0 1 0 1h-9a.5.5 0 0 1-.5-.5zM3 8a.5.5 0 0 1 .5-.5h9a.5.5 0 0 1 0 1h-9A.5.5 0 0 1 3 8zm0 2.5a.5.5 0 0 1 .5-.5h6a.5.5 0 0 1 0 1h-6a.5.5 0 0 1-.5-.5z\"/>"
                                                    + "</svg>";
                                                    break;
            case 'files': this._card_body.innerHTML = "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1rem\" height=\"1rem\" fill=\"#0d6efd\" class=\"bi bi-file-earmark-pdf position-absolute top-0 end-0 m-2\" viewBox=\"0 0 16 16\">"
                                                        + "<path d=\"M14 14V4.5L9.5 0H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2zM9.5 3A1.5 1.5 0 0 0 11 4.5h2V14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V2a1 1 0 0 1 1-1h5.5v2z\"/>"
                                                        + "<path d=\"M4.603 14.087a.81.81 0 0 1-.438-.42c-.195-.388-.13-.776.08-1.102.198-.307.526-.568.897-.787a7.68 7.68 0 0 1 1.482-.645 19.697 19.697 0 0 0 1.062-2.227 7.269 7.269 0 0 1-.43-1.295c-.086-.4-.119-.796-.046-1.136.075-.354.274-.672.65-.823.192-.077.4-.12.602-.077a.7.7 0 0 1 .477.365c.088.164.12.356.127.538.007.188-.012.396-.047.614-.084.51-.27 1.134-.52 1.794a10.954 10.954 0 0 0 .98 1.686 5.753 5.753 0 0 1 1.334.05c.364.066.734.195.96.465.12.144.193.32.2.518.007.192-.047.382-.138.563a1.04 1.04 0 0 1-.354.416.856.856 0 0 1-.51.138c-.331-.014-.654-.196-.933-.417a5.712 5.712 0 0 1-.911-.95 11.651 11.651 0 0 0-1.997.406 11.307 11.307 0 0 1-1.02 1.51c-.292.35-.609.656-.927.787a.793.793 0 0 1-.58.029zm1.379-1.901c-.166.076-.32.156-.459.238-.328.194-.541.383-.647.547-.094.145-.096.25-.04.361.01.022.02.036.026.044a.266.266 0 0 0 .035-.012c.137-.056.355-.235.635-.572a8.18 8.18 0 0 0 .45-.606zm1.64-1.33a12.71 12.71 0 0 1 1.01-.193 11.744 11.744 0 0 1-.51-.858 20.801 20.801 0 0 1-.5 1.05zm2.446.45c.15.163.296.3.435.41.24.19.407.253.498.256a.107.107 0 0 0 .07-.015.307.307 0 0 0 .094-.125.436.436 0 0 0 .059-.2.095.095 0 0 0-.026-.063c-.052-.062-.2-.152-.518-.209a3.876 3.876 0 0 0-.612-.053zM8.078 7.8a6.7 6.7 0 0 0 .2-.828c.031-.188.043-.343.038-.465a.613.613 0 0 0-.032-.198.517.517 0 0 0-.145.04c-.087.035-.158.106-.196.283-.04.192-.03.469.046.822.024.111.054.227.09.346z\"/>"
                                                    + "</svg>";
                                                    break;
            case 'movies': this._card_body.innerHTML = "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1rem\" height=\"1rem\" fill=\"#0d6efd\" class=\"bi bi-youtube position-absolute top-0 end-0 m-2\" viewBox=\"0 0 16 16\">"
                                                        + "<path d=\"M8.051 1.999h.089c.822.003 4.987.033 6.11.335a2.01 2.01 0 0 1 1.415 1.42c.101.38.172.883.22 1.402l.01.104.022.26.008.104c.065.914.073 1.77.074 1.957v.075c-.001.194-.01 1.108-.082 2.06l-.008.105-.009.104c-.05.572-.124 1.14-.235 1.558a2.007 2.007 0 0 1-1.415 1.42c-1.16.312-5.569.334-6.18.335h-.142c-.309 0-1.587-.006-2.927-.052l-.17-.006-.087-.004-.171-.007-.171-.007c-1.11-.049-2.167-.128-2.654-.26a2.007 2.007 0 0 1-1.415-1.419c-.111-.417-.185-.986-.235-1.558L.09 9.82l-.008-.104A31.4 31.4 0 0 1 0 7.68v-.123c.002-.215.01-.958.064-1.778l.007-.103.003-.052.008-.104.022-.26.01-.104c.048-.519.119-1.023.22-1.402a2.007 2.007 0 0 1 1.415-1.42c.487-.13 1.544-.21 2.654-.26l.17-.007.172-.006.086-.003.171-.007A99.788 99.788 0 0 1 7.858 2h.193zM6.4 5.209v4.818l4.157-2.408L6.4 5.209z\"/>"
                                                    + "</svg>";
                                                    break;
            case 'images': this._card_body.innerHTML = "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1rem\" height=\"1rem\" fill=\"#0d6efd\" class=\"bi bi-image position-absolute top-0 end-0 m-2\" viewBox=\"0 0 16 16\">"
                                                            + "<path d=\"M6.002 5.5a1.5 1.5 0 1 1-3 0 1.5 1.5 0 0 1 3 0z\"/>"
                                                            + "<path d=\"M2.002 1a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V3a2 2 0 0 0-2-2h-12zm12 1a1 1 0 0 1 1 1v6.5l-3.777-1.947a.5.5 0 0 0-.577.093l-3.71 3.71-2.66-1.772a.5.5 0 0 0-.63.062L1.002 12V3a1 1 0 0 1 1-1h12z\"/>"
                                                        + "</svg>";
                                                        break;
            default: this._card_body.innerHTML = "";
        }


        if (this._data.title != '') {
            this._card_body.innerHTML += "<h5 class=\"card-title\">" + this._data.title + "</h5>";
        }

        // const card_visually_hidden = document.createElement('div');
        // card_visually_hidden.classList.add('visually-hidden');
        // card_visually_hidden.setAttribute('data-content', data.content);
        // card_visually_hidden.id = this._data.id;
        // this._card_body.appendChild(card_visually_hidden);

        this._card_body.innerHTML += this._collapsed_text_html();
        this._card_body.innerHTML += this._view_area_html();
        this._card_body.innerHTML += this._footer_html();
    }

    _text_key() {
        const hasTitle = this._data.title != '';
        const hasLink = this._data.link != '';
        if (!hasTitle && hasLink)  return 'notitle_link';
        if (hasTitle && !hasLink)  return 'title_nolink';
        if (!hasTitle && !hasLink) return 'notitle_nolink';
        return 'title_link';
    }

    _collapsed_text() {
        if (this._data.content.length >= 100) {
            const sizes = this._trancate_sizes;
            const key = this._text_key();
            const size = sizes[key] !== undefined
                ? sizes[key]
                : (this._data.title != '' ? sizes['title_nolink'] : sizes['notitle_nolink']);
            return text_trancate(this._data.content, size);
        }
        return this._data.content;
    }

    _collapsed_text_html() {
        return "<p class=\"card-text flex-grow-1\">" + this._collapsed_text() + "</p>";
    }

    _view_area_html() {
        if (this._view_area_prefix === '') return '';
        return "<div id=\"" + this._view_area_prefix + "_view_area_" + this._data.id
             + "\" class=\"container\"></div>";
    }

    _view_area() {
        return document.getElementById(
            this._view_area_prefix + '_view_area_' + this._data.id);
    }

    _footer_html() {
        const link = this._use_footer_link ? this._data.link : '';
        const href = {
            'text':   'data/text/update?id=',
            'file':   'data/pdf/update?id=',
            'movies': 'data/video/update?id=',
            'images': 'data/img/update?id=',
        }[this._footer_format] ?? '';

        let html = "<div class=\"d-flex flex-row w-100 border border-primary border-bottom-0 border-start-0 border-end-0 \">"
            + "<div class=\"flex-grow-1 \">";
        if (link != '') {
            html += "<a href=\"" + link + "\" class=\" card-link link-offset-2 link-offset-3-hover link-underline link-underline-opacity-25 link-underline-opacity-100-hover \" target=\"_blank\" >Перейти по ссылке</a>";
        } else {
            html += "<div class=\" card-link \" style=\"height: 1.5rem\"></div>";
        }
        html += "</div>"
            + "<div class=\"\">";

        if (this._user.is_staff) {
            html += "<a href=\"" + href + this._data.id + "\">"
                    + "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1.5rem\" height=\"1.5rem\" fill=\"blue\" class=\"bi bi-pencil-square me-2\" viewBox=\"0 0 16 16\">"
                        + "<path d=\"M15.502 1.94a.5.5 0 0 1 0 .706L14.459 3.69l-2-2L13.502.646a.5.5 0 0 1 .707 0l1.293 1.293zm-1.75 2.456-2-2L4.939 9.21a.5.5 0 0 0-.121.196l-.805 2.414a.25.25 0 0 0 .316.316l2.414-.805a.5.5 0 0 0 .196-.12l6.813-6.814z\"/>"
                        + "<path fill-rule=\"evenodd\" d=\"M1 13.5A1.5 1.5 0 0 0 2.5 15h11a1.5 1.5 0 0 0 1.5-1.5v-6a.5.5 0 0 0-1 0v6a.5.5 0 0 1-.5.5h-11a.5.5 0 0 1-.5-.5v-11a.5.5 0 0 1 .5-.5H9a.5.5 0 0 0 0-1H2.5A1.5 1.5 0 0 0 1 2.5v11z\"/>"
                    + "</svg></a>"
                    + "<a type=\"button\" class=\"btn-delete\" data-bs-toggle=\"modal\" data-bs-target=\"#exampleModal\" >"
                        + "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1.5rem\" height=\"1.5rem\" fill=\"red\" class=\"card-delete bi bi-trash-fill me-2\" viewBox=\"0 0 16 16\">"
                            + "<path d=\"M2.5 1a1 1 0 0 0-1 1v1a1 1 0 0 0 1 1H3v9a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2V4h.5a1 1 0 0 0 1-1V2a1 1 0 0 0-1-1H10a1 1 0 0 0-1-1H7a1 1 0 0 0-1 1H2.5zm3 4a.5.5 0 0 1 .5.5v7a.5.5 0 0 1-1 0v-7a.5.5 0 0 1 .5-.5zM8 5a.5.5 0 0 1 .5.5v7a.5.5 0 0 1-1 0v-7A.5.5 0 0 1 8 5zm3 .5v7a.5.5 0 0 1-1 0v-7a.5.5 0 0 1 1 0z\"/>"
                        + "</svg>"
                    + "</a>";
        }

        html += "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1.5rem\" height=\"1.5rem\" fill=\"currentColor\" class=\"card-expander bi bi-box-arrow-down-right   text-primary hover-target \" viewBox=\"0 0 16 16\">"
                    + "<path fill-rule=\"evenodd\" d=\"M8.636 12.5a.5.5 0 0 1-.5.5H1.5A1.5 1.5 0 0 1 0 11.5v-10A1.5 1.5 0 0 1 1.5 0h10A1.5 1.5 0 0 1 13 1.5v6.636a.5.5 0 0 1-1 0V1.5a.5.5 0 0 0-.5-.5h-10a.5.5 0 0 0-.5.5v10a.5.5 0 0 0 .5.5h6.636a.5.5 0 0 1 .5.5z\"/>"
                    + "<path fill-rule=\"evenodd\" d=\"M16 15.5a.5.5 0 0 1-.5.5h-5a.5.5 0 0 1 0-1h3.793L6.146 6.854a.5.5 0 1 1 .708-.708L15 14.293V10.5a.5.5 0 0 1 1 0v5z\"/>"
                + "</svg>"
                + "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1.5rem\" height=\"1.5rem\" fill=\"currentColor\" class=\"card-expander d-none bi bi-box-arrow-up-left text-primary hover-target \" viewBox=\"0 0 16 16\">"
                        + "<path fill-rule=\"evenodd\" d=\"M7.364 3.5a.5.5 0 0 1 .5-.5H14.5A1.5 1.5 0 0 1 16 4.5v10a1.5 1.5 0 0 1-1.5 1.5h-10A1.5 1.5 0 0 1 3 14.5V7.864a.5.5 0 1 1 1 0V14.5a.5.5 0 0 0 .5.5h10a.5.5 0 0 0 .5-.5v-10a.5.5 0 0 0-.5-.5H7.864a.5.5 0 0 1-.5-.5z\"/>"
                        + "<path fill-rule=\"evenodd\" d=\"M0 .5A.5.5 0 0 1 .5 0h5a.5.5 0 0 1 0 1H1.707l8.147 8.146a.5.5 0 0 1-.708.708L1 1.707V5.5a.5.5 0 0 1-1 0v-5z\"/>"
                + "</svg>"
            + "</div></div>";

        return html;
    }

    collapsing() {
        if (this._card_body.querySelector('.card-title')) {
            this._card_body.querySelector('.card-title').classList.remove('text-center');
        }
        if (this._view_area_prefix !== '') {
            this._view_area().innerHTML = '';
        }
        const text = this._card_body.querySelector('.card-text');
        text.innerHTML = this._collapsed_text();

        const src = this._data.file
            ? 'media/' + encodeURIComponent(this._data.file)
            : '';
        if (!src) return;

        // контейнер — колонка: картинка по центру сверху, текст под ней
        text.style.display = 'flex';
        text.style.flexDirection = 'column';
        text.style.justifyContent = 'center';   // выравнивание блока по вертикали
        text.style.alignItems = 'center';       // картинка по горизонтали — в середину
        text.style.gap = '0.5rem';
        text.style.overflow = 'hidden';

        const thumb = document.createElement('img');
        thumb.src = src;
        thumb.alt = this._data.title || '';
        thumb.title = this._data.title;         // всплывающая подсказка
        thumb.classList.add('img-thumbnail', 'rounded');
        thumb.style.maxHeight = '100%';         // не выше контейнера
        thumb.style.maxWidth = '100%';          // не шире контейнера
        thumb.style.width = 'auto';
        thumb.style.height = 'auto';
        thumb.style.objectFit = 'contain';      // без подрезки: картинка целиком
        text.prepend(thumb);
    }


    expanding() {
        if (this._card_body.querySelector('.card-title')) {
            this._card_body.querySelector('.card-title').classList.add('text-center');
        }
        this._card_body.querySelector('.card-text').innerHTML = this._data.content;
        this._fill_view_area();
    }

    _fill_view_area() {}
}

class TextViewerCard extends TemplateCard {
    constructor(parentNode, data, user) {
        super(parentNode, data, user, {
            footer_format: 'text',
            trancate_sizes: { 'notitle_link': 190, 'title_nolink': 120, 'notitle_nolink': 200, 'title_link': 100 },
        });
    }
}

class PdfViewerCard extends TemplateCard {
    constructor(parentNode, data, user) {
        super(parentNode, data, user, {
            view_area_prefix: 'pdf',
            footer_format: 'file',
            use_footer_link: false,
            trancate_sizes: { 'title_nolink': 120, 'notitle_nolink': 200 },
        });
    }

    _fill_view_area() {
        const area = this._view_area();
        area.classList.add('pdf-view-area');
        area.innerHTML = '<embed src="media/' + this._data.file
            + '" type="application/pdf" width="100%" height="100%" title="Документ PDF">';
    }
}

class VideoViewerCard extends TemplateCard {
    constructor(parentNode, data, user) {
        super(parentNode, data, user, {
            view_area_prefix: 'video',
            footer_format: 'movies',
            trancate_sizes: { 'title_nolink': 120, 'notitle_nolink': 200 },
        });
    }

    _fill_view_area() {
        const area = this._view_area();
        area.classList.add('video-view-area');
        area.innerHTML = '<embed src="media/' + this._data.file
            + '" type="video/*" width="100%" height="100%" title="Документ video">';
    }
}

class ImageViewerCard extends TemplateCard {
    constructor(parentNode, data, user) {
        super(parentNode, data, user, {
            view_area_prefix: 'image',
            footer_format: 'images',
            trancate_sizes: { 'notitle_link': 190, 'title_nolink': 120, 'notitle_nolink': 200, 'title_link': 100 },
        });
    }


    _fill_view_area() {
        const area = this._view_area();
        area.classList.add('image-view-area');

        // контейнер: flex, картинка — по центру и по горизонтали, и по вертикали
        area.style.display = 'flex';
        area.style.justifyContent = 'center';   // центр по горизонтали
        area.style.alignItems = 'center';       // центр по вертикали
        area.style.overflow = 'hidden';

        const title = (this._data.title || '').replace(/"/g, '&quot;');
        const src = this._data.file
            ? 'media/' + encodeURIComponent(this._data.file)
            : this._data.link;

        area.innerHTML = '<img src="' + src + '"'
            + ' alt="' + title + '"'
            + ' title="' + title + '"'
            + ' class="img-fluid rounded"'
            + ' style="max-width: 100%; max-height: 100%;'
            + ' width: auto; height: auto; object-fit: contain;">';
    }


}


function isMobileDevice() {
    const isMobileUA = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
    const isHighDPI = window.devicePixelRatio >= 2;
    const isSmallScreen = window.innerWidth < 768;

    if (isMobileUA || (isHighDPI && isSmallScreen)) {
        document.getElementById('isMobile').innerText = "Скорее всего, это мобильное устройство";
    } else {
        document.getElementById('isMobile').innerText = "Десктоп или устройство без высокого DPI";
    }
}

function text_trancate(str, numLts){
    let res = '';
    for(let i=0; i<(numLts-3); i++){
        res += str[i];
    }
    res += '...';

    return res;
}

text_trancate_sizes = { 'notitle_link': 190, 'title_nolink': 120, 'notitle_nolink': 200, 'title_link': 100 }
