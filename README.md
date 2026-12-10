# Domashkola.ru - Django Bootstrap project


### Описание

Интерактивный сайт на платформе фреймворка ***Django*** с поддержкой ***Bootstrap***, ***JavaScript***.<p>
Каталогизирует данные в СУБД MySQL.

### Ресурсы

Посетите [**domashkola.ru**](https://domashkola.ru/), чтобы увидеть проект на реальном сервере.

---

## Возможности

- **Аккордеон-меню** — дерево «Категория → Класс → Предмет → Презентация» (до 4 уровней вложенности), формируется динамически из БД по запросу `/menujson`. После создания, редактирования или удаления карточки сайт автоматически возвращает пользователя в открытую ветку (`?grade=…&subject=…&presentation=…`).
- **Карточки материалов четырёх типов** — текст, PDF-файл, видео, изображение. Каждый тип рендерит свой класс-наследник единого `TemplateCard` (`TextViewerCard`, `PdfViewerCard`, `VideoViewerCard`, `ImageViewerCard`).
- **Миниатюры в свёрнутом виде** — первая страница PDF, первый кадр видео (`preload=metadata`), статическое превью для YouTube и Rutube, серверный прокси-превью для VK и Яндекс.Диска.
- **Встроенный видеоплеер** с поддержкой YouTube, Rutube, VK (`video_ext.php`), Яндекс.Диска (`iframe=1`), прямых ссылок на файлы и локальных файлов из `media/files/`.
- **Продолжение с места останова** — сворачивание ветки аккордеона ставит видео на паузу и запоминает позицию; при повторном разворачивании воспроизведение продолжается с той же секунды (YouTube — через JS API, локальные файлы — через `currentTime`).
- **Адаптивный плеер** — контейнер с фиксированным соотношением сторон 16:9: размер проигрывателя автоматически масштабируется от смартфона до монитора.
- **Роли пользователей** — гость видит контент; пользователь с флагом `is_staff` получает кнопки добавления, редактирования и удаления карточек.
- **Безопасное удаление** — карточка удаляется вместе со своим файлом из хранилища.
- **Прелоадер** — анимация загрузки на время построения меню и карточек с плавным появлением контента.

---

## Структура проекта

```
domashkola/
├── domashkola/            # настройки проекта (urls, settings)
├── accounts/              # регистрация, вход, get_session_info
├── storage/               # пользовательская часть: аккордеон, /menujson
│   └── models.py          # Content, Grades, Subjects, Presentation, FormatData
├── storage_admin/         # админская часть: CRUD карточек
│   ├── views.py           # фабрики Upload*/Update* на базе BaseContentFactory
│   ├── forms.py           # TextForm, PdfForm, VideoUploadForm, VideoUpdateForm, ImgForm
│   └── urls.py
├── static/
│   ├── js/accordion.js    # меню, карточки, видеоплеер, прокси-миниатюры
│   └── css/styles.css     # .video-view-area (16:9) и прочие стили
├── media/                 # загруженные файлы (files/, …)
└── templates/             # storage/ и storage_admin/
```

### Модель данных

```
Grades        — классы (grade_code: '1', '5', '1_2', 'psyho', …)
Subjects      — предметы (subject_code)
Presentation  — презентации/подразделы (presentation_code)
FormatData    — формат карточки: text | files | movies | images
Content       — карточка: title, content, link, file, status,
                FK → grade, subject, presentation, formatData
```

Коды веток в меню собираются конкатенацией кодов: `grade_code + subject_code + presentation_code`.

---

## Административная часть

CRUD карточек построен на шаблонном методе `BaseContentFactory` (ABC): общая логика
валидации формы, подстановки FK из формы/URL/карточки, очистки старого файла при
новой загрузке и редиректа в открытую ветку меню. Наследники задают только
`template_name`, `form_class` и `save()`:

| Вью | Назначение |
|---|---|
| `UploadTextView` / `UpdateTextView` | текстовые карточки |
| `UploadPdfView` / `UpdatePdfView` | PDF-файлы |
| `UploadVideoView` / `UpdateVideoView` | видео (файл или ссылка) |
| `UploadImgView` / `UpdateImgView` | изображения |
| `delete` | удаление карточки и её файла из хранилища |

---

## Прокси миниатюр VK и Яндекс

У VK и Яндекса нет статических адресов превью — их достаёт вью
`/data/thumbproxy/?url=…` (`storage_admin/views.py`):

- ходит только по **белому списку доменов** (`vk.com`, `vkvideo.ru`, `disk.yandex.*`, `yandex.ru`);
- вытаскивает из страницы мета-тег `og:image`;
- отдаёт редирект `302` на него — обычному `<img>` этого достаточно;
- если превью недоступно, карточка откатывается на урезанный текст.

---

## Запуск

```bash
git clone <репозиторий>
cd domashkola

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/macOS

pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser

python manage.py runserver
```

Сайт: `http://127.0.0.1:8000/` — админка: `http://127.0.0.1:8000/admin/`

### Настройки, на которые стоит обратить внимание

```python
# settings.py
LOGIN_URL = '/accounts/login/'    # обязательно с ведущим слэшем!
```

Без слэша `@login_required` склеивает путь входа с текущим адресом, и пользователь получает 404.
