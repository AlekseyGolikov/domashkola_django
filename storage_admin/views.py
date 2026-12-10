#storage_admin/views.py
from abc import ABC, abstractmethod
from django.core.files.uploadedfile import UploadedFile
from django.contrib import messages
from urllib.parse import urlencode
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.core.files.storage import default_storage
from django.shortcuts import render, redirect, get_object_or_404
from django.forms.models import model_to_dict
from django.forms import ModelForm
from .forms import TextForm, PdfForm, VideoUploadForm, VideoUpdateForm, ImgForm
from storage.models import Content, Grades, Subjects, Presentation, FormatData



def _nav_redirect(**params):
    """Редирект на индекс с параметрами открытой ветки меню."""
    url = reverse('storage:index')
    clean = {k: v for k, v in params.items() if v}
    if clean:
        url += '?' + urlencode(clean)
    return redirect(url)

@login_required
def index(request):
	return render(request, 'storage_admin/index.html')

@login_required
def delete(request):
    if request.method == 'POST':
        card_id = request.POST.get('card_id')

        # защита от пустого или нечислового id
        if not card_id or not card_id.isdigit():
            messages.warning(request, 'Карточка не найдена.')
            return redirect('storage:index')

        card = Content.objects.filter(id=card_id).first()

        if card is None:
            messages.warning(request, 'Карточка не найдена.')
            return redirect('storage:index')

        # коды ветки собираем ДО удаления — после card.delete() обращение к FK ненадёжно
        nav = {
            'grade': card.grade.grade_code if card.grade else None,
            'subject': card.subject.subject_code if card.subject else None,
            'presentation': card.presentation.presentation_code if card.presentation else None,
        }

        # если у карточки прикреплён файл — удаляем его из хранилища
        if card.file:
            file_name = card.file.name          # путь относительно MEDIA_ROOT
            if default_storage.exists(file_name):
                default_storage.delete(file_name)

        card.delete()
        messages.success(request, 'Карточка успешно удалена из базы!')
        return _nav_redirect(**nav)

    return redirect('storage:index')


class BaseContentFactory(ABC):
    """Фабрика view: общая логика создания и редактирования карточек Content."""
    template_name = None
    form_class = None
    need_id = False          # True — страница редактирования существующей записи
    success_message = 'Изменения сохранены!'
    use_form = True

    # какие атрибуты doc идут в initial формы при редактировании.
    # Для FK-полей берём *_id, чтобы в select подставился код, а не объект
    initial_map = {
        'title': 'title',
        'link': 'link',
        'content': 'content',
        'status': 'status',
        'grade': 'grade_id',
        'subject': 'subject_id',
        'presentation': 'presentation_id',
    }

    # коды ветки меню: по ним строится редирект после сохранения
    code_attrs = {
        'grade': 'grade_code',
        'subject': 'subject_code',
        'presentation': 'presentation_code',
    }

    # ---------- общие блоки ----------

    def get_res(self):
        return {
            'grades': list(Grades.objects.values('grade_name', 'grade_code').order_by('id')),
            'subjects': list(Subjects.objects.values('subject_name', 'subject_code').order_by('id')),
            'presentation': list(Presentation.objects.values('presentation_name', 'presentation_code').order_by('id')),
            'formatData': list(FormatData.objects.values('format_name', 'format_code').order_by('id')),
            'content': list(Content.objects.exclude(status=3).exclude(status=2).values(
                'id', 'grade_id', 'subject_id', 'presentation_id', 'formatData_id',
                'title', 'content', 'link').order_by('id')),
        }

    def get_url_params(self):
        return ['grade', 'subject', 'presentation'] + self.extra_params()

    def extra_params(self):
        return []

    def get_new_node(self, request):
        # .get() вместо [p] — на страницах редактирования этих параметров может не быть
        return {p: request.GET.get(p) for p in self.get_url_params()}

    def get_href(self, request):
        # в href попадают только те параметры, которые реально есть в URL
        params = []
        if self.need_id and 'id' in request.GET:
            params.append('id')
        params += [p for p in self.get_url_params() if p in request.GET]
        return '?' + '&'.join(f'{p}={request.GET[p]}' for p in params) if params else ''

    def get_doc(self, request):
        if self.need_id:
            return get_object_or_404(Content, id=request.GET['id'])
        return None

    def get_initial(self, doc):
        """Initial-данные формы для редактирования (аналог initial_data из старой вьюхи)."""
        if doc is None:
            return None
        return {field: getattr(doc, attr) for field, attr in self.initial_map.items()
                if getattr(doc, attr, None) is not None}


    def make_form(self, request, doc):
        if not self.use_form:
            return None
        is_model_form = issubclass(self.form_class, ModelForm)
        if request.method == 'POST':
            # запоминаем имя старого файла ДО валидации формы,
            # пока is_valid() не перезаписал doc.file
            self._old_file_name = doc.file.name if doc and doc.file else None
            if doc and is_model_form:
                return self.form_class(request.POST, request.FILES, instance=doc)
            return self.form_class(request.POST, request.FILES)
        if doc:
            return self.form_class(instance=doc) if is_model_form \
                else self.form_class(initial=self.get_initial(doc))
        return self.form_class()


    def clean_old_file(self, doc, form):
        """Удаляет старый файл при новой загрузке или смене источника на ссылку."""
        old_name = getattr(self, '_old_file_name', None)
        if not old_name:
            return

        new_file = form.cleaned_data.get('file')
        # неизменённый файл приходит как FieldFile — его не трогаем;
        # UploadedFile (замена) и None/False (очистка или смена на ссылку) — удаляем
        if isinstance(new_file, UploadedFile) or new_file in (None, False):
            if default_storage.exists(old_name):
                default_storage.delete(old_name)
                print(f'    clean_old_file: удалён {old_name}')


    def fk(self, form, request, field, doc=None):
        """FK-объект: из формы, затем из URL-параметра, затем — прежнее значение карточки."""
        value = form.cleaned_data.get(field)
        if value:
            return value

        models = {
            'grade': Grades,
            'subject': Subjects,
            'presentation': Presentation,
            'formatData': FormatData,
        }
        code_attrs = {
            'grade': 'grade_code',
            'subject': 'subject_code',
            'presentation': 'presentation_code',
            'formatData': 'format_code',
        }

        code = request.GET.get(field)
        if code:
            return models[field].objects.get(**{code_attrs[field]: code})

        if doc is not None:
            return getattr(doc, field)          # при редактировании сохраняем прежнюю FK

        return None


    def redirect_after_save(self, form, doc):
        """Редирект на индекс с параметрами ветки меню.
        Значения берутся из формы, а если там пусто — из карточки."""
        params = {}
        for name, code_attr in self.code_attrs.items():
            obj = None
            if form is not None:
                obj = form.cleaned_data.get(name)
            if obj is None and doc is not None:
                obj = getattr(doc, name, None)
            if obj is not None:
                params[name] = getattr(obj, code_attr)
        return _nav_redirect(**params)


    def prepare_context(self, request, context):
        return context


    # ---------- шаблонный метод ----------

    def dispatch(self, request):
        try:
            doc = self.get_doc(request)                       # здесь KeyError по 'id' — это норма, ловим ниже
            self.doc = doc
            if doc is not None:
                print(f'   doc.file.name = {doc.file.name}')
            update_node = model_to_dict(doc) if doc else None
            res = self.get_res()
            href = self.get_href(request)
            new_node = self.get_new_node(request)
            error = None
            form = self.make_form(request, doc)

            if request.method == 'POST':
                if form and form.is_valid():
                    try:
                        self.save(form, request, doc)
                        messages.success(request, self.success_message)
                        return self.redirect_after_save(form, doc)
                    except Exception as e:
                        error = f'Произошла ошибка при сохранении в БД: {e}'
                elif form is None:
                    # служебная страница: POST не предусмотрен, просто показываем шаблон
                    # для тестов
                    pass
                else:
                    non_field = form.non_field_errors()
                    error = str(non_field[0]) if non_field else \
                        'Проверьте правильность заполнения формы.'


            context = {
                'form': form,
                'error': error,
                'res': res,
                'new_node': new_node,
                'update_node': update_node,
                'href': href,
            }
            context = self.prepare_context(request, context)
            return render(request, self.template_name, context)

        except KeyError as e:
            missing = str(e).strip("'")
            messages.warning(request, f'Не передан обязательный параметр: {missing}')
            return redirect('storage:index')


    @abstractmethod
    def save(self, form, request, doc):
        ...


class UploadView(BaseContentFactory):
    """Базовая страница добавления"""
    template_name = 'storage_admin/upload.html'

    def make_form(self, request, doc):
        return None

    def save(self, form, request, doc):
        pass


class UploadTextView(BaseContentFactory):
    template_name = 'storage_admin/upload_text.html'
    form_class = TextForm
    success_message = 'Карточка успешно добавлена в базу!'

    def extra_params(self):
        return ['formatData']

    def save(self, form, request, doc):
        Content(
            title=form.cleaned_data['title'],
            content=form.cleaned_data['content'],
            link=form.cleaned_data['link'],
            status=form.cleaned_data['status'],
            # grade/subject/presentation берём из формы, а не из URL —
            # их туда записывает JS, и на POST они уже лежат в request.POST
            grade=form.cleaned_data['grade'],
            subject=form.cleaned_data['subject'],
            presentation=form.cleaned_data['presentation'],
            formatData=FormatData.objects.get(format_code=request.GET.get('formatData')),
        ).save()


class UpdateTextView(BaseContentFactory):
    template_name = 'storage_admin/update_text.html'
    form_class = TextForm
    need_id = True
    success_message = 'Карточка успешно обновлена!'

    def save(self, form, request, doc):
        doc.title = form.cleaned_data['title']
        doc.content = form.cleaned_data['content']
        doc.link = form.cleaned_data['link']
        doc.status = form.cleaned_data['status']
        doc.grade = form.cleaned_data['grade']
        doc.subject = form.cleaned_data['subject']
        doc.presentation = form.cleaned_data['presentation']
        doc.save()


class UploadPdfView(BaseContentFactory):
    template_name = 'storage_admin/upload_pdf.html'
    form_class = PdfForm
    success_message = 'Новый файл успешно добавлен!'

    def extra_params(self):
        return ['formatData']

    def save(self, form, request, doc):
        data = form.cleaned_data
        grade = self.fk(form, request, 'grade')
        subject = self.fk(form, request, 'subject')
        presentation = self.fk(form, request, 'presentation')

        Content(
            title=data['title'],
            file=data['file'],
            status=data['status'] or 3,
            grade=grade,
            subject=subject,
            presentation=presentation,
            formatData=self.fk(form, request, 'formatData'),
        ).save()


class UpdatePdfView(BaseContentFactory):
    template_name = 'storage_admin/update_pdf.html'
    form_class = PdfForm
    need_id = True
    success_message = 'Файл успешно обновлён!'

    def extra_params(self):
        return []          # формат фиксирован карточкой — параметр в URL не нужен

    def save(self, form, request, doc):
        self.clean_old_file(doc, form)
        instance = form.save(commit=False)
        instance.grade = self.fk(form, request, 'grade', doc)
        instance.subject = self.fk(form, request, 'subject', doc)
        instance.presentation = self.fk(form, request, 'presentation', doc)
        instance.formatData = doc.formatData
        instance.save()
        form.save_m2m()


class UploadVideoView(BaseContentFactory):
    template_name = 'storage_admin/upload_video.html'
    form_class = VideoUploadForm
    success_message = 'Новый файл успешно добавлен!'

    def extra_params(self):
        return ['formatData']

    def save(self, form, request, doc):
        data = form.cleaned_data
        grade = self.fk(form, request, 'grade')
        subject = self.fk(form, request, 'subject')
        presentation = self.fk(form, request, 'presentation')

        Content(
            title=data['title'],
            file=data['file'] or None,        # None-safe: FileField(required=False)
            link=data['link'],
            status=data['status'] or 3,
            grade=grade,
            subject=subject,
            presentation=presentation,
            formatData=self.fk(form, request, 'formatData'),
        ).save()


class UpdateVideoView(BaseContentFactory):
    template_name = 'storage_admin/update_video.html'
    form_class = VideoUpdateForm
    need_id = True
    success_message = 'Файл успешно обновлён!'

    def save(self, form, request, doc):
        self.clean_old_file(doc, form)
        instance = form.save(commit=False)
        instance.grade = self.fk(form, request, 'grade', doc)
        instance.subject = self.fk(form, request, 'subject', doc)
        instance.presentation = self.fk(form, request, 'presentation', doc)
        instance.formatData = doc.formatData
        instance.save()
        form.save_m2m()


class UploadImgView(BaseContentFactory):
    template_name = 'storage_admin/upload_img.html'
    form_class = ImgForm
    success_message = 'Новое изображение успешно добавлено!'

    def extra_params(self):
        return ['formatData']

    def save(self, form, request, doc):
        data = form.cleaned_data
        grade = self.fk(form, request, 'grade')
        subject = self.fk(form, request, 'subject')
        presentation = self.fk(form, request, 'presentation')

        Content(
            title=data['title'],
            link=data['link'],
            file=data['file'] or None,        # None-safe: FileField(required=False)
            status=data['status'] or 3,
            grade=grade,
            subject=subject,
            presentation=presentation,
            formatData=self.fk(form, request, 'formatData'),
        ).save()


class UpdateImgView(BaseContentFactory):
    template_name = 'storage_admin/update_img.html'
    form_class = ImgForm
    need_id = True
    success_message = 'Картинка успешно обновлена!'

    def save(self, form, request, doc):
        self.clean_old_file(doc, form)
        instance = form.save(commit=False)
        instance.grade = self.fk(form, request, 'grade', doc)
        instance.subject = self.fk(form, request, 'subject', doc)
        instance.presentation = self.fk(form, request, 'presentation', doc)
        instance.formatData = doc.formatData
        instance.save()
        form.save_m2m()


@login_required
def upload(request):
    return UploadView().dispatch(request)

@login_required
def upload_text(request):
    return UploadTextView().dispatch(request)

@login_required
def update_text(request):
    return UpdateTextView().dispatch(request)

@login_required
def upload_pdf(request):
    return UploadPdfView().dispatch(request)

@login_required
def update_pdf(request):
    return UpdatePdfView().dispatch(request)

@login_required
def upload_video(request):
    return UploadVideoView().dispatch(request)

@login_required
def update_video(request):
    return UpdateVideoView().dispatch(request)

@login_required
def upload_img(request):
    return UploadImgView().dispatch(request)

@login_required
def update_img(request):
    return UpdateImgView().dispatch(request)
