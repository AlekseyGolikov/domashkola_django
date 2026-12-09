# storage_admin/tests.py
import shutil
import tempfile
from io import BytesIO
from PIL import Image


from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile, UploadedFile
from django.forms.models import model_to_dict
from django.test import RequestFactory, TestCase, override_settings
from django.contrib.messages.storage.fallback import FallbackStorage
from django.urls import reverse

from storage.models import Content, Grades, Subjects, Presentation, FormatData
from .views import UploadView, UploadTextView, UpdateTextView, UploadPdfView
from .forms import TextForm, PdfForm, VideoUploadForm, VideoUpdateForm, ImgForm

User = get_user_model()

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='test_media_')

def make_user(username, password='test12345'):
    return User.objects.create_user(
        username=username,
        email=f'{username}@example.com',
        password=password,
    )

def make_request(method, url, data=None):
    """Собирает request с messages-фреймворком (для messages.warning/success)."""
    request = getattr(RequestFactory(), method)(url, data or {})
    request.session = 'session'
    request._messages = FallbackStorage(request)
    return request

def make_png_bytes(size=(8, 8)):
    buf = BytesIO()
    Image.new('RGB', size, color=(180, 30, 30)).save(buf, format='PNG')
    return buf.getvalue()


class NavRedirectTestMixin:
    def assertNavRedirects(self, response, **params):
        from urllib.parse import urlencode
        expected = reverse('storage:index')
        clean = {k: v for k, v in params.items() if v}
        if clean:
            expected += '?' + urlencode(clean)
        self.assertRedirects(response, expected)

class UploadViewTest(TestCase):
    """Тесты для UploadView — базовой страницы добавления."""
    @classmethod
    def setUpTestData(cls):
        cls.user = make_user(cls.__name__.lower())


    def setUp(self):
        self.url = reverse('storage_admin:upload_text')
        # self.user = User.objects.create_user(
        #     email='admin_test@example.com',
        #     password='test_password_123',
        # )
        self.client.force_login(self.user)


        # реальные справочники вашего проекта
        self.grade = Grades.objects.create(
            grade_name='5 класс', grade_code='5')
        self.subject = Subjects.objects.create(
            subject_name='История', subject_code='hist1')
        self.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        self.fmt = FormatData.objects.create(
            format_name='Текст', format_code='text')
        self.fmt_files = FormatData.objects.create(
            format_name='Файл PDF', format_code='files')


    # ---------- доступ ----------
    def test_redirects_anonymous_to_login(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn('accounts/login/', response.url)
        self.assertIn('next=/data/text/upload', response.url)


    def test_accessible_for_logged_in_user(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    # ---------- шаблон и контекст ----------

    def test_uses_correct_template(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, 'storage_admin/upload_text.html')

    def test_context_contains_expected_keys(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        for key in ('error', 'res', 'new_node', 'update_node', 'href'):
            self.assertIn(key, response.context)

    # ---------- содержимое res ----------

    def test_res_structure(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        res = response.context['res']
        for key in ('grades', 'subjects', 'presentation', 'formatData', 'content'):
            self.assertIn(key, res)
            self.assertIsInstance(res[key], list)

    def test_res_excludes_status_2_and_3(self):
        """В res['content'] нет карточек со статусами 2 и 3."""
        Content.objects.create(
            title='Публичная', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt)
        Content.objects.create(
            title='Черновик', status=2,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt)
        Content.objects.create(
            title='Архивная', status=3,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt)

        self.client.force_login(self.user)
        response = self.client.get(self.url)
        titles = [c['title'] for c in response.context['res']['content']]
        self.assertIn('Публичная', titles)
        self.assertNotIn('Черновик', titles)
        self.assertNotIn('Архивная', titles)

    # ---------- URL-параметры ----------

    def test_new_node_from_get_params(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url, {
            'grade': '5_7',
            'subject': 'math',
            'presentation': 'docs_cinema',
        })
        self.assertEqual(response.context['new_node'], {
            'grade': '5_7',
            'subject': 'math',
            'presentation': 'docs_cinema',
            'formatData': None,
        })


    def test_new_node_empty_without_get_params(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.context['new_node'], {
            'grade': None,
            'subject': None,
            'presentation': None,
            'formatData': None,
        })

    def test_form_is_textform_on_upload_view(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        form = response.context['form']
        self.assertIsNotNone(form)
        self.assertFalse(form.is_bound)     # форма не отправлялась — данные не привязаны
        self.assertFalse(form.is_valid())   # и пустая форма не валидна


    def test_form_fields(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(
            list(response.context['form'].fields),
            ['grade', 'subject', 'presentation', 'title', 'link', 'content', 'status'],
        )


class TextFormTest(TestCase):
    """Юнит-тесты TextForm: обязательность content, кастомное сообщение, поля."""

    @classmethod
    def setUpTestData(cls):
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Мультфильмы', presentation_code='cartoons')
        cls.fmt = FormatData.objects.create(format_name='Текст', format_code='text')

    def base_data(self, **overrides):
        data = {
            'title': 'Карточка',
            'link': 'https://example.com',
            'content': 'Текст материала',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        data.update(overrides)
        return data

    # ---------- валидация ----------

    def test_valid_data(self):
        form = TextForm(data=self.base_data())
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['content'], 'Текст материала')

    def test_empty_content_invalid_with_custom_message(self):
        """Кастомное error_messages обязано пробиться наружу."""
        form = TextForm(data=self.base_data(content=''))
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['content'], ['Заполните текст карточки!'])

    def test_missing_content_invalid_with_custom_message(self):
        """Поле отсутствует в POST целиком — то же сообщение, не стандартное 'required'."""
        form = TextForm(data=self.base_data())
        del form.data  # не нужно: проверяем через полностью пустые данные ниже
        form = TextForm(data={k: v for k, v in self.base_data().items() if k != 'content'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['content'], ['Заполните текст карточки!'])

    # ---------- структура формы ----------

    def test_content_is_required_field(self):
        form = TextForm()
        self.assertTrue(form.fields['content'].required)

    def test_content_label(self):
        form = TextForm()
        self.assertEqual(form.fields['content'].label, 'Текст материала')

    def test_no_file_field(self):
        """У текстовой карточки нет поля file — в отличие от PdfForm."""
        form = TextForm()
        self.assertNotIn('file', form.fields)

    def test_meta_fields_match_base_class_expectations(self):
        """Набор полей формы соответствует initial_map фабрики (кроме опущенных)."""
        form = TextForm()
        self.assertEqual(
            list(form.fields),
            ['grade', 'subject', 'presentation', 'title', 'link', 'content', 'status'],
        )


class UploadTextViewTest(NavRedirectTestMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = make_user(cls.__name__.lower())
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Мультфильмы', presentation_code='cartoons',
        )
        cls.format = FormatData.objects.create(format_name='Текст', format_code='text')

    def setUp(self):
        self.client.force_login(self.user)

    def valid_data(self):
        return {
            'title': 'Тестовая карточка',
            'link': 'https://example.com',
            'content': 'Какой-то текст',
            'status': 1,
            'grade': self.grade.grade_code,          # было self.grade.pk
            'subject': self.subject.subject_code,    # было self.subject.pk
            'presentation': self.presentation.presentation_code,  # было pk
        }

    # ---------- доступ ----------

    def test_anonymous_redirects_to_login(self):
        self.client.logout()
        response = self.client.get(reverse('storage_admin:upload_text'), {'formatData': 'text'})
        self.assertEqual(response.status_code, 302)
        self.assertIn(settings.LOGIN_URL, response['Location'])

    # ---------- GET ----------

    def test_get_returns_200_and_uses_template(self):
        response = self.client.get(reverse('storage_admin:upload_text'), {'formatData': 'text'})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storage_admin/upload_text.html')

    def test_get_context_contains_reference_lists(self):
        response = self.client.get(reverse('storage_admin:upload_text'), {'formatData': 'text'})
        res = response.context['res']
        for key in ('grades', 'subjects', 'presentation', 'formatData', 'content'):
            self.assertIn(key, res)

    def test_get_res_excludes_status_2_and_3(self):
        common = dict(grade=self.grade, subject=self.subject,
                      presentation=self.presentation, formatData=self.format)
        Content.objects.create(title='скрытая', status=2, **common)
        Content.objects.create(title='видимая', status=1, **common)

        response = self.client.get(reverse('storage_admin:upload_text'), {'formatData': 'text'})
        titles = [c['title'] for c in response.context['res']['content']]
        self.assertNotIn('скрытая', titles)
        self.assertIn('видимая', titles)

    def test_get_new_node_contains_url_params(self):
        response = self.client.get(reverse('storage_admin:upload_text'), {
            'grade': '5', 'subject': 'math',
            'presentation': 'cartoons', 'formatData': 'text',
        })
        self.assertEqual(
            response.context['new_node'],
            {'grade': '5', 'subject': 'math',
             'presentation': 'cartoons', 'formatData': 'text'},
        )

    def test_get_href_builds_query_string(self):
        response = self.client.get(reverse('storage_admin:upload_text'), {
            'grade': self.grade.grade_code,
            'formatData': self.format.format_code,
        })
        self.assertEqual(
            response.context['href'],
            f'?grade={self.grade.grade_code}&formatData={self.format.format_code}',
        )

    def test_get_href_empty_without_params(self):
        response = self.client.get(reverse('storage_admin:upload_text'))
        self.assertEqual(response.context['href'], '')

    def test_form_not_bound_on_get(self):
        response = self.client.get(reverse('storage_admin:upload_text'), {'formatData': 'text'})
        self.assertFalse(response.context['form'].is_bound)

    # ---------- POST ----------

    def test_post_valid_creates_content(self):
        response = self.client.post(
            reverse('storage_admin:upload_text') + '?formatData=text', self.valid_data())
        self.assertEqual(response.status_code, 302)
        self.assertNavRedirects(response, grade='5', subject='math', presentation='cartoons')


        obj = Content.objects.get(title='Тестовая карточка')
        self.assertEqual(obj.grade, self.grade)
        self.assertEqual(obj.subject, self.subject)
        self.assertEqual(obj.presentation, self.presentation)
        self.assertEqual(obj.formatData, self.format)
        self.assertEqual(obj.status, 1)
        self.assertEqual(obj.link, 'https://example.com')

    def test_post_valid_sets_success_message(self):
        response = self.client.post(
            reverse('storage_admin:upload_text') + '?formatData=text',
            self.valid_data(), follow=True,
        )
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Карточка успешно добавлена в базу!', messages)

    def test_post_invalid_shows_error_and_rerenders(self):
        response = self.client.post(
            reverse('storage_admin:upload_text') + '?formatData=text', {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['error'],
                         'Проверьте правильность заполнения формы.')
        self.assertFalse(Content.objects.exists())

    def test_post_with_unknown_format_code_shows_db_error(self):
        response = self.client.post(
            reverse('storage_admin:upload_text') + '?formatData=nope', self.valid_data())
        self.assertEqual(response.status_code, 200)
        self.assertIn('Произошла ошибка при сохранении в БД', response.context['error'])
        self.assertFalse(Content.objects.exists())

    def test_post_without_format_data_param_shows_db_error(self):
        response = self.client.post(reverse('storage_admin:upload_text'), self.valid_data())
        self.assertEqual(response.status_code, 200)
        self.assertIn('Произошла ошибка при сохранении в БД', response.context['error'])


class UpdateTextViewTest(NavRedirectTestMixin, TestCase):
    """Тесты страницы редактирования текстовой карточки (UpdateTextView)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = make_user(cls.__name__.lower())
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.other_grade = Grades.objects.create(grade_name='9 класс', grade_code='9')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Мультфильмы', presentation_code='cartoons')
        cls.fmt = FormatData.objects.create(format_name='Текст', format_code='text')

        cls.card = Content.objects.create(
            title='Старый заголовок', content='Старый текст',
            link='https://example.com/old', status=1,
            grade=cls.grade, subject=cls.subject,
            presentation=cls.presentation, formatData=cls.fmt)

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse('storage_admin:update_text') + f'?id={self.card.id}'

    def valid_data(self):
        return {
            'title': 'Новый заголовок',
            'content': 'Новый текст',
            'link': 'https://example.com/new',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }

    # ---------- GET ----------

    def test_get_renders_template_with_prefilled_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storage_admin/update_text.html')

        form = response.context['form']
        self.assertEqual(form.initial.get('title'), 'Старый заголовок')

        expected = model_to_dict(self.card)
        actual = response.context['update_node']
        self.assertEqual(
            {k: v for k, v in actual.items() if k != 'file'},
            {k: v for k, v in expected.items() if k != 'file'},
        )
        self.assertIsNone(response.context['error'])


    def test_get_without_id_redirects_with_warning(self):
        response = self.client.get(reverse('storage_admin:update_text'), follow=True)
        self.assertEqual(response.redirect_chain[-1][0], reverse('storage:index'))
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Не передан обязательный параметр: id', messages)

    def test_get_unknown_id_returns_404(self):
        response = self.client.get(
            reverse('storage_admin:update_text') + '?id=999999')
        self.assertEqual(response.status_code, 404)

    def test_get_href_starts_with_id(self):
        """При need_id=True id попадает в href первым, остальные параметры — после него."""
        response = self.client.get(self.url + '&grade=5')
        self.assertEqual(response.context['href'], f'?id={self.card.id}&grade=5')

        response = self.client.get(self.url)
        self.assertEqual(response.context['href'], f'?id={self.card.id}')

    # ---------- POST ----------

    def test_post_valid_updates_card_and_redirects(self):
        response = self.client.post(self.url, self.valid_data())
        self.assertEqual(response.status_code, 302)
        self.assertNavRedirects(response, grade='5', subject='math', presentation='cartoons')

        obj = Content.objects.get(pk=self.card.pk)
        self.assertEqual(obj.title, 'Новый заголовок')
        self.assertEqual(obj.content, 'Новый текст')
        self.assertEqual(obj.link, 'https://example.com/new')
        self.assertEqual(obj.status, 1)
        self.assertEqual(obj.grade, self.grade)
        self.assertEqual(obj.formatData, self.fmt)      # тип карточки не менялся

    def test_post_valid_sets_success_message(self):
        response = self.client.post(self.url, self.valid_data(), follow=True)
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Карточка успешно обновлена!', messages)

    def test_post_invalid_shows_error_and_keeps_data(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['error'],
                         'Проверьте правильность заполнения формы.')

        obj = Content.objects.get(pk=self.card.pk)
        self.assertEqual(obj.title, 'Старый заголовок')  # данные не перетёрлись

    def test_post_without_id_redirects_with_warning(self):
        response = self.client.post(
            reverse('storage_admin:update_text'), self.valid_data(), follow=True)
        self.assertEqual(response.redirect_chain[-1][0], reverse('storage:index'))
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Не передан обязательный параметр: id', messages)
        # карточка не изменилась
        obj = Content.objects.get(pk=self.card.pk)
        self.assertEqual(obj.title, 'Старый заголовок')

    # ---------- initial_map (модульная логика get_initial) ----------

    def test_get_initial_maps_fk_to_id(self):
        """Для FK-полей в initial идут *_id, чтобы в select подставился код."""
        initial = UpdateTextView().get_initial(self.card)

        self.assertEqual(initial['title'], 'Старый заголовок')
        self.assertEqual(initial['grade'], self.card.grade_id)
        self.assertEqual(initial['subject'], self.card.subject_id)
        self.assertEqual(initial['presentation'], self.card.presentation_id)

    def test_get_initial_skips_none_values(self):
        """FK с незаполненными значениями не попадают в initial; простые поля с '' — попадают."""
        card = Content.objects.create(title='Минимальная', formatData=self.fmt)

        initial = UpdateTextView().get_initial(card)
        self.assertEqual(initial['title'], 'Минимальная')
        self.assertEqual(initial['status'], 3)          # дефолтный статус
        self.assertNotIn('grade', initial)
        self.assertNotIn('subject', initial)
        self.assertNotIn('presentation', initial)


    def test_get_initial_none_for_new_doc(self):
        self.assertIsNone(UpdateTextView().get_initial(None))


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PdfFormTest(TestCase):
    """Юнит-тесты логики PdfForm.clean(): обязательность файла при загрузке,
    удержание старого файла при редактировании, валидация типа файла."""

    @classmethod
    def setUpTestData(cls):
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        cls.fmt_files = FormatData.objects.create(format_name='Файл', format_code='files')

    def pdf(self, name='new_file.pdf'):
        return SimpleUploadedFile(name, b'new pdf content',
                                  content_type='application/pdf')

    def base_data(self, **overrides):
        data = {
            'title': 'Карточка',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        data.update(overrides)
        return data

    # ---------- загрузка (instance.pk is None) ----------

    def test_upload_without_file_invalid_with_field_error(self):
        form = PdfForm(data=self.base_data())
        self.assertFalse(form.is_valid())
        self.assertIn('Необходимо выбрать файл.', form.errors['file'])

    def test_upload_with_file_valid(self):
        form = PdfForm(data=self.base_data(), files={'file': self.pdf()})
        self.assertTrue(form.is_valid())
        self.assertIsInstance(form.cleaned_data['file'], UploadedFile)

    def test_upload_empty_status_gives_none(self):
        """Форма не подставляет статус сама — 'or 3' это дело вьюхи."""
        form = PdfForm(data=self.base_data(status=''), files={'file': self.pdf()})
        self.assertTrue(form.is_valid())
        self.assertIn(form.cleaned_data['status'], (None, ''))

    def test_upload_non_pdf_rejected(self):
        form = PdfForm(data=self.base_data(),
                       files={'file': SimpleUploadedFile('doc.txt', b'text')})
        self.assertFalse(form.is_valid())
        self.assertTrue(form.errors['file'])

    # ---------- редактирование (instance.pk не None) ----------

    def test_edit_without_file_keeps_old_file(self):
        """Пустое поле файла при редактировании = прежний файл, а не ошибка."""
        card = Content.objects.create(
            title='Старая', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_files,
            file=self.pdf('old_file.pdf'))
        old_name = card.file.name

        form = PdfForm(data=self.base_data(title='Правка'), instance=card)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['file'].name, old_name)
        self.assertNotIsInstance(form.cleaned_data['file'], UploadedFile)

    def test_edit_with_new_file_replaces(self):
        card = Content.objects.create(
            title='Старая', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_files,
            file=self.pdf('old_file.pdf'))

        form = PdfForm(data=self.base_data(), files={'file': self.pdf()}, instance=card)
        self.assertTrue(form.is_valid())
        self.assertIsInstance(form.cleaned_data['file'], UploadedFile)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UploadPdfViewTest(NavRedirectTestMixin, TestCase):
    """Тесты страницы добавления PDF-карточки (UploadPdfView)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = make_user(cls.__name__.lower())
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        cls.fmt_files = FormatData.objects.create(format_name='Файл', format_code='files')

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse('storage_admin:upload_pdf') + '?formatData=files'

    def pdf_file(self, name='new_file.pdf'):
        return SimpleUploadedFile(name, b'new pdf content',
                                  content_type='application/pdf')

    def valid_data(self, with_file=True, **overrides):
        data = {
            'title': 'Новая PDF-карточка',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        if with_file:
            data['file'] = self.pdf_file()
        data.update(overrides)
        return data

    # ---------- GET ----------

    def test_get_uses_correct_template_and_unbound_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storage_admin/upload_pdf.html')
        self.assertFalse(response.context['form'].is_bound)

    def test_new_node_includes_format_data(self):
        """extra_params() добавляет formatData в new_node — отличие от текстовой загрузки."""
        response = self.client.get(self.url, {
            'grade': '5', 'subject': 'math',
            'presentation': 'docs_cinema', 'formatData': 'files',
        })
        self.assertEqual(response.context['new_node'], {
            'grade': '5', 'subject': 'math',
            'presentation': 'docs_cinema', 'formatData': 'files',
        })

    def test_new_node_defaults_to_none_without_params(self):
        response = self.client.get(reverse('storage_admin:upload_pdf'))
        self.assertEqual(response.context['new_node'], {
            'grade': None, 'subject': None,
            'presentation': None, 'formatData': None,
        })

    def test_href_includes_format_data(self):
        response = self.client.get(self.url)
        self.assertEqual(response.context['href'], f'?formatData=files')

    # ---------- POST ----------

    def test_post_valid_creates_card_with_file(self):
        response = self.client.post(self.url, self.valid_data())
        self.assertEqual(response.status_code, 302)
        self.assertNavRedirects(response, grade='5', subject='math', presentation='docs_cinema')


        obj = Content.objects.get(title='Новая PDF-карточка')
        self.assertEqual(obj.status, 1)
        self.assertEqual(obj.grade, self.grade)
        self.assertEqual(obj.subject, self.subject)
        self.assertEqual(obj.presentation, self.presentation)
        self.assertEqual(obj.formatData, self.fmt_files)   # formatData пришёл из URL

        self.assertTrue(obj.file)                          # файл сохранился в БД
        self.assertTrue(default_storage.exists(obj.file.name))

    def test_post_sets_success_message(self):
        response = self.client.post(self.url, self.valid_data(), follow=True)
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Новый файл успешно добавлен!', messages)

    def test_post_empty_status_defaults_to_3(self):
        """status не заполнен — срабатывает фолбэк data['status'] or 3."""
        response = self.client.post(self.url, self.valid_data(status=''))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(title='Новая PDF-карточка')
        self.assertEqual(obj.status, 3)

    def test_post_without_file_shows_error_and_creates_nothing(self):
        response = self.client.post(self.url, self.valid_data(with_file=False))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['error'],
                         'Проверьте правильность заполнения формы.')
        self.assertFalse(Content.objects.exists())

    def test_post_with_unknown_format_code_shows_db_error(self):
        """formatData в URL указывает на несуществующий код — fk() не найдёт объект."""
        response = self.client.post(
            reverse('storage_admin:upload_pdf') + '?formatData=nope',
            self.valid_data())
        self.assertEqual(response.status_code, 200)
        self.assertIn('Произошла ошибка при сохранении в БД', response.context['error'])
        self.assertFalse(Content.objects.exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UpdatePdfViewTest(NavRedirectTestMixin, TestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.user = make_user('update_pdf_admin')
        self.client.force_login(self.user)
        self.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        self.other_grade = Grades.objects.create(grade_name='9 класс', grade_code='9')
        self.subject = Subjects.objects.create(subject_name='История', subject_code='hist1')
        self.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        self.fmt_files = FormatData.objects.create(format_name='Файл', format_code='files')

        old = SimpleUploadedFile('old_file.pdf', b'old pdf content',
                                 content_type='application/pdf')
        self.card = Content.objects.create(
            title='Старая карточка', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_files,
            file=old,
        )
        # имя файла на диске (Django мог добавить суффикс к old_file.pdf)
        self.old_file_name = self.card.file.name
        self.url = reverse('storage_admin:update_pdf') + f'?id={self.card.id}'

    # ---------- хелперы ----------

    def pdf_file(self, name='new_file.pdf'):
        return SimpleUploadedFile(name, b'new pdf content',
                                  content_type='application/pdf')

    # ---------- GET ----------

    def test_get_renders_template_with_prefilled_form(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storage_admin/update_pdf.html')

        form = response.context['form']
        self.assertEqual(form.instance.pk, self.card.pk)
        self.assertEqual(form.initial.get('title'), 'Старая карточка')
        self.assertEqual(response.context['update_node'], model_to_dict(self.card))


    def test_get_without_id_redirects_with_warning(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('storage_admin:update_pdf'), follow=True)
        self.assertEqual(response.redirect_chain[-1][0], reverse('storage:index'))
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Не передан обязательный параметр: id', messages)


    def test_get_unknown_id_returns_404(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse('storage_admin:update_pdf') + '?id=999999')
        self.assertEqual(response.status_code, 404)

    # ---------- POST: замена файла ----------

    def test_post_valid_updates_card_and_replaces_file(self):
        response = self.client.post(self.url, self.post_data())
        self.assertEqual(response.status_code, 302)
        self.assertNavRedirects(response, grade='5', subject='hist1', presentation='docs_cinema')

        obj = Content.objects.get(pk=self.card.pk)
        self.assertEqual(obj.title, 'Новое название')
        self.assertEqual(obj.status, 1)

        self.assertFalse(default_storage.exists(self.old_file_name))
        self.assertTrue(default_storage.exists(obj.file.name))
        self.assertNotEqual(obj.file.name, self.old_file_name)


    def test_post_without_new_file_keeps_old_file(self):
        """Новая загрузки не было — clean_old_file не должен трогать старый файл."""
        response = self.client.post(self.url, {
            'title': 'Правка без файла',
            'status': 1,
        })
        obj = Content.objects.get(pk=self.card.pk)
        # имя файла не изменилось, файл на месте — независимо от того,
        # прошла форма валидацию или нет
        self.assertEqual(obj.file.name, self.old_file_name)
        self.assertTrue(default_storage.exists(self.old_file_name))


    def test_invalid_post_keeps_old_file_and_shows_error(self):
        response = self.client.post(self.url, self.post_data(status='abc'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['error'],
                         'Проверьте правильность заполнения формы.')
        obj = Content.objects.get(pk=self.card.pk)
        self.assertEqual(obj.title, 'Старая карточка')
        self.assertTrue(default_storage.exists(self.old_file_name))


    # ---------- POST: фолбэки fk() ----------

    def test_post_with_url_param_overrides_grade(self):
        """FK пришла только в URL — fk() должен взять её оттуда."""
        response = self.client.post(
            self.url + f'&grade={self.other_grade.grade_code}',
            self.post_data(grade=self.other_grade.grade_code, with_file=False),
        )
        self.assertEqual(response.status_code, 302)
        obj = Content.objects.get(pk=self.card.pk)
        self.assertEqual(obj.grade, self.other_grade)   # grade заменён из URL
        self.assertEqual(obj.subject, self.subject)     # остальные сохранены (из doc)


    def test_post_without_any_fk_keeps_existing_values(self):
        """FK не в форме и не в URL — сохраняются прежние значения карточки."""
        response = self.client.post(self.url, self.post_data())
        self.assertEqual(response.status_code, 302)
        obj = Content.objects.get(pk=self.card.pk)
        self.assertEqual(obj.grade, self.grade)
        self.assertEqual(obj.subject, self.subject)
        self.assertEqual(obj.presentation, self.presentation)
        self.assertEqual(obj.formatData, self.fmt_files)

    # ---------- сообщения ----------

    def test_post_valid_sets_success_message(self):
        response = self.client.post(self.url, self.post_data(), follow=True)
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Файл успешно обновлён!', messages)


    def valid_post_data(self, **overrides):
        data = {
            'title': 'Новое название',
            'status': 1,
            'file': self.pdf_file(),
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        data.update(overrides)
        return data

    def post_data(self, with_file=True, **overrides):
        data = {
            'title': 'Новое название',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        if with_file:
            data['file'] = self.pdf_file()
        data.update(overrides)
        return data

    def test_url_grade_is_ignored_when_form_provides_grade(self):
        """Форма перекрывает URL: fk() берёт значение из cleaned_data."""
        response = self.client.post(
            self.url + f'&grade={self.other_grade.grade_code}',
            self.post_data(),   # grade в POST — self.grade, URL говорит other_grade
        )
        self.assertEqual(response.status_code, 302)
        obj = Content.objects.get(pk=self.card.pk)
        self.assertEqual(obj.grade, self.grade)          # победила форма, не URL

    def test_format_data_is_not_changed_on_update(self):
        """Редактирование не меняет тип карточки, даже если formatData есть в URL."""
        fmt_pdf = FormatData.objects.create(format_name='PDF', format_code='pdf2')
        response = self.client.post(
            self.url + '&formatData=pdf2', self.post_data(with_file=False))
        self.assertEqual(response.status_code, 302)
        obj = Content.objects.get(pk=self.card.pk)
        self.assertEqual(obj.formatData, self.fmt_files)   # остался прежним, URL проигнорирован


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class VideoUploadFormTest(TestCase):
    """Юнит-тесты VideoUploadForm: строго один источник — файл или ссылка."""

    @classmethod
    def setUpTestData(cls):
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        cls.fmt_video = FormatData.objects.create(format_name='Видео', format_code='video')

    def video_file(self, name='video.mp4'):
        return SimpleUploadedFile(name, b'video content', content_type='video/mp4')

    def base_data(self, with_link=False, **overrides):
        data = {
            'title': 'Видео-карточка',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        if with_link:
            data['link'] = 'https://example.com/video'
        data.update(overrides)
        return data

    def test_upload_with_file_only_valid_link_cleared(self):
        """Загрузка файла: ссылка стёрта формой, чтобы в БД не попала."""
        form = VideoUploadForm(data=self.base_data(),
                               files={'file': self.video_file()})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['link'], '')
        self.assertIsInstance(form.cleaned_data['file'], UploadedFile)

    def test_upload_with_link_only_valid_file_none(self):
        """Загрузка по ссылке: файл стёрт."""
        form = VideoUploadForm(data=self.base_data(with_link=True))
        self.assertTrue(form.is_valid())
        self.assertIsNone(form.cleaned_data['file'])
        self.assertEqual(form.cleaned_data['link'], 'https://example.com/video')

    def test_upload_with_link_strips_whitespace(self):
        form = VideoUploadForm(data=self.base_data(with_link=True,
                                                   link='  https://example.com  '))
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['link'], 'https://example.com')

    def test_upload_without_both_sources_three_errors(self):
        """Ни файла, ни ссылки: ошибки на обоих полях + non-field сообщение."""
        form = VideoUploadForm(data=self.base_data())
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['file'], ['Необходимо выбрать файл.'])
        self.assertEqual(form.errors['link'], ['Необходимо заполнить поле ссылки.'])
        self.assertEqual(
            form.non_field_errors(),
            ['Для сохранения карточки должен быть либо выбран файл, '
             'либо должно быть заполнено поле ссылки!'],
        )

    def test_upload_with_both_sources_rejected(self):
        """Оба источника — non-field ошибка, полевых ошибок нет."""
        form = VideoUploadForm(data=self.base_data(with_link=True),
                               files={'file': self.video_file()})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.non_field_errors(),
                         ['Допускается заполнять только одно поле!'])
        self.assertNotIn('file', form.errors)
        self.assertNotIn('link', form.errors)

    def test_upload_link_whitespace_only_counts_as_empty(self):
        """Ссылка из одних пробелов = пустая: срабатывает ветка 'нет источника'."""
        form = VideoUploadForm(data=self.base_data(link='   '))
        self.assertFalse(form.is_valid())
        self.assertIn('Необходимо выбрать файл.', form.errors['file'])

    def test_upload_accepts_any_file_type(self):
        """Валидации типа видео в форме нет (в отличие от validate_pdf/validate_image
        у соседних форм): любой файл проходит. accept='video/*' — подсказка браузеру."""
        form = VideoUploadForm(data=self.base_data(),
                               files={'file': SimpleUploadedFile('doc.txt', b'text')})
        self.assertTrue(form.is_valid())

    def test_no_content_field(self):
        """У видео нет поля content — в отличие от ImgForm."""
        form = VideoUploadForm()
        self.assertNotIn('content', form.fields)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class VideoUpdateFormTest(TestCase):
    """Юнит-тесты VideoUpdateForm: тип источника записи не меняется,
    файл удерживается через clean(), очистка — только с file_cleared."""

    @classmethod
    def setUpTestData(cls):
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        cls.fmt_video = FormatData.objects.create(format_name='Видео', format_code='video')

    def video_file(self, name='video.mp4'):
        return SimpleUploadedFile(name, b'video content', content_type='video/mp4')

    def base_data(self, with_link=False, **overrides):
        data = {
            'title': 'Видео-карточка',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        if with_link:
            data['link'] = 'https://example.com/video'
        data.update(overrides)
        return data

    def make_card_with_file(self):
        return Content.objects.create(
            title='Видео с файлом', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_video,
            file=self.video_file('old_video.mp4'))

    def make_card_with_link(self):
        return Content.objects.create(
            title='Видео со ссылкой', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_video,
            link='https://example.com/old')

    def test_edit_file_card_without_upload_keeps_file_and_no_link(self):
        """FileInput не возвращает старый файл — clean() удерживает его сам."""
        card = self.make_card_with_file()
        form = VideoUpdateForm(data=self.base_data(), instance=card)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['file'].name, card.file.name)
        self.assertNotIsInstance(form.cleaned_data['file'], UploadedFile)
        self.assertEqual(form.cleaned_data['link'], '')

    def test_edit_file_card_with_new_upload_replaces(self):
        card = self.make_card_with_file()
        form = VideoUpdateForm(data=self.base_data(),
                               files={'file': self.video_file()}, instance=card)
        self.assertTrue(form.is_valid())
        self.assertIsInstance(form.cleaned_data['file'], UploadedFile)

    def test_edit_file_card_cleared_without_new_file_is_error(self):
        """file_cleared=1 без новой загрузки — ошибка валидации: файл не теряется молча."""
        card = self.make_card_with_file()
        form = VideoUpdateForm(data=self.base_data(file_cleared='1'), instance=card)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['file'], ['Необходимо выбрать файл.'])

    def test_edit_file_card_cleared_with_new_file_valid(self):
        """Очистка с одновременной заменой — валидный сценарий."""
        card = self.make_card_with_file()
        form = VideoUpdateForm(data=self.base_data(file_cleared='1'),
                               files={'file': self.video_file()}, instance=card)
        self.assertTrue(form.is_valid())

    def test_edit_file_card_link_is_forced_empty(self):
        """Файловой карточке нельзя приписать ссылку — clean() её стирает."""
        card = self.make_card_with_file()
        form = VideoUpdateForm(data=self.base_data(with_link=True), instance=card)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['link'], '')

    def test_edit_link_card_requires_link(self):
        """У ссылочной карточки пустая ссылка в POST — ошибка валидации."""
        card = self.make_card_with_link()
        form = VideoUpdateForm(data=self.base_data(), instance=card)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['link'], ['Необходимо заполнить поле ссылки.'])

    def test_edit_link_card_with_link_keeps_file_none(self):
        """Ссылочная карточка с непустой ссылкой в POST валидна:
        файл стёрт, ссылка берётся из POST (может отличаться от прежней)."""
        card = self.make_card_with_link()
        form = VideoUpdateForm(data=self.base_data(with_link=True), instance=card)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['link'], 'https://example.com/video')
        self.assertIsNone(form.cleaned_data['file'])

    def test_edit_link_card_link_can_be_changed(self):
        """Ссылку ссылочной карточки можно заменить — форма принимает новое значение."""
        card = self.make_card_with_link()
        form = VideoUpdateForm(data=self.base_data(
            link='https://example.com/new'), instance=card)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['link'], 'https://example.com/new')

    def test_edit_record_without_source_is_error(self):
        """Аномалия в данных: у записи нет ни файла, ни ссылки."""
        card = Content.objects.create(
            title='Битая карточка', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_video)
        form = VideoUpdateForm(data=self.base_data(), instance=card)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.non_field_errors(),
                         ['У записи нет источника: укажите файл или ссылку.'])

    def test_edit_bypasses_upload_clean(self):
        """clean() потомка вызывает super(VideoUploadForm, self) — XOR-логика загрузки
        обойдена: источник живёт в instance, и форма не требует его в POST."""
        card = self.make_card_with_file()
        form = VideoUpdateForm(data=self.base_data(), instance=card)
        self.assertTrue(form.is_valid())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UploadVideoViewTest(NavRedirectTestMixin, TestCase):
    """Тесты страницы добавления видео-карточки (UploadVideoView)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = make_user(cls.__name__.lower())
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        cls.fmt_video = FormatData.objects.create(
            format_name='Видео', format_code='video')

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse('storage_admin:upload_video') + '?formatData=video'

    def video_file(self, name='video.mp4'):
        return SimpleUploadedFile(name, b'video content', content_type='video/mp4')

    def base_data(self, with_link=False, **overrides):
        data = {
            'title': 'Видео-карточка',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        if with_link:
            data['link'] = 'https://example.com/video'
        data.update(overrides)
        return data

    # ---------- GET ----------

    def test_get_uses_correct_template_and_unbound_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storage_admin/upload_video.html')
        self.assertFalse(response.context['form'].is_bound)

    # ---------- POST: источник — файл ----------

    def test_post_with_file_creates_card_link_empty(self):
        """Загрузка файла: ссылка в БД пуста. Пробельная ссылка трактуется как пустая."""
        response = self.client.post(
            self.url, self.base_data(file=self.video_file(), link='   '))
        self.assertEqual(response.status_code, 302)
        self.assertNavRedirects(response, grade='5', subject='math', presentation='docs_cinema')


        obj = Content.objects.get(title='Видео-карточка')
        self.assertEqual(obj.formatData, self.fmt_video)
        self.assertTrue(obj.file)
        self.assertTrue(default_storage.exists(obj.file.name))
        self.assertEqual(obj.link, '')          # файл победил, ссылка стёрта


    # ---------- POST: источник — ссылка ----------

    def test_post_with_link_creates_card_without_file(self):
        response = self.client.post(self.url, self.base_data(with_link=True))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(title='Видео-карточка')
        self.assertFalse(obj.file)              # file=None безопасно сохранён
        self.assertEqual(obj.link, 'https://example.com/video')
        self.assertEqual(obj.status, 1)

    def test_post_without_any_source_shows_nonfield_error(self):
        """Ни файла, ни ссылки: пользователь видит именно long-сообщение формы,
        потому что non_field_errors() непуст."""
        response = self.client.post(self.url, self.base_data())
        self.assertEqual(response.status_code, 200)
        self.assertIn('либо выбран файл, либо должно быть заполнено поле ссылки',
                      response.context['error'])
        self.assertFalse(Content.objects.exists())

    def test_post_both_sources_rejected(self):
        response = self.client.post(
            self.url, self.base_data(with_link=True, file=self.video_file()))
        self.assertEqual(response.status_code, 200)
        self.assertIn('Допускается заполнять только одно поле!',
                      response.context['error'])
        self.assertFalse(Content.objects.exists())

    def test_post_empty_status_defaults_to_3(self):
        response = self.client.post(self.url, self.base_data(with_link=True, status=''))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Content.objects.get(title='Видео-карточка').status, 3)

    def test_post_with_unknown_format_code_shows_db_error(self):
        response = self.client.post(
            reverse('storage_admin:upload_video') + '?formatData=nope',
            self.base_data(with_link=True))
        self.assertEqual(response.status_code, 200)
        self.assertIn('Произошла ошибка при сохранении в БД', response.context['error'])


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UpdateVideoViewTest(TestCase):
    """Тесты страницы редактирования видео-карточки (UpdateVideoView)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = make_user(cls.__name__.lower())
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.other_grade = Grades.objects.create(grade_name='9 класс', grade_code='9')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        cls.fmt_video = FormatData.objects.create(
            format_name='Видео', format_code='video')

    def setUp(self):
        self.client.force_login(self.user)

    def video_file(self, name='video.mp4'):
        return SimpleUploadedFile(name, b'video content', content_type='video/mp4')

    def make_file_card(self):
        card = Content.objects.create(
            title='Карточка с файлом', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_video,
            file=self.video_file('old_video.mp4'))
        card.url = reverse('storage_admin:update_video') + f'?id={card.id}'
        return card

    def make_link_card(self):
        card = Content.objects.create(
            title='Карточка со ссылкой', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_video,
            link='https://example.com/old')
        card.url = reverse('storage_admin:update_video') + f'?id={card.id}'
        return card

    def base_data(self, **overrides):
        data = {
            'title': 'Обновлённая карточка',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        data.update(overrides)
        return data

    # ---------- GET ----------

    def test_get_renders_template_with_prefilled_form(self):
        card = self.make_file_card()
        response = self.client.get(card.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storage_admin/update_video.html')
        self.assertEqual(response.context['form'].instance.pk, card.pk)
        self.assertEqual(response.context['form'].initial.get('title'), 'Карточка с файлом')

    def test_get_without_id_redirects_with_warning(self):
        response = self.client.get(reverse('storage_admin:update_video'), follow=True)
        self.assertEqual(response.redirect_chain[-1][0], reverse('storage:index'))
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Не передан обязательный параметр: id', messages)

    def test_get_unknown_id_returns_404(self):
        response = self.client.get(
            reverse('storage_admin:update_video') + '?id=999999')
        self.assertEqual(response.status_code, 404)

    # ---------- редактирование файловой карточки ----------

    def test_post_new_upload_replaces_file_and_deletes_old(self):
        """Замена файла: старый удалён с диска, новый на месте, ссылка пуста."""
        card = self.make_file_card()
        response = self.client.post(card.url, self.base_data(file=self.video_file()))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(pk=card.pk)
        self.assertFalse(default_storage.exists(card.file.name))   # clean_old_file сработал
        self.assertTrue(default_storage.exists(obj.file.name))
        self.assertNotEqual(obj.file.name, card.file.name)
        self.assertEqual(obj.link, '')

    def test_post_without_upload_keeps_file(self):
        """Ничего не загружено и file_cleared нет — прежний файл удержан формой,
        clean_old_file его не трогает."""
        card = self.make_file_card()
        response = self.client.post(card.url, self.base_data())
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(pk=card.pk)
        self.assertEqual(obj.file.name, card.file.name)
        self.assertTrue(default_storage.exists(card.file.name))

    def test_post_invalid_keeps_old_file(self):
        card = self.make_file_card()
        response = self.client.post(card.url, self.base_data(status='abc'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['error'],
                         'Проверьте правильность заполнения формы.')
        obj = Content.objects.get(pk=card.pk)
        self.assertEqual(obj.title, 'Карточка с файлом')           # данные не перетёрлись
        self.assertTrue(default_storage.exists(card.file.name))    # файл на месте

    # ---------- редактирование карточки со ссылкой ----------

    def test_post_link_card_updates_link(self):
        card = self.make_link_card()
        response = self.client.post(card.url,
                                    self.base_data(link='https://example.com/new'))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(pk=card.pk)
        self.assertEqual(obj.link, 'https://example.com/new')
        self.assertFalse(obj.file)

    def test_post_link_card_with_empty_link_is_error(self):
        card = self.make_link_card()
        response = self.client.post(card.url, self.base_data())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['error'],
                         'Проверьте правильность заполнения формы.')

        obj = Content.objects.get(pk=card.pk)
        self.assertEqual(obj.link, 'https://example.com/old')      # прежняя ссылка цела

    def test_post_link_card_with_uploaded_file_is_ignored(self):
        """Карточку-ссылку нельзя превратить в файловую: загрузка отбрасывается
        формой (cleaned_data['file'] = None), сохранение проходит по ссылке."""
        card = self.make_link_card()
        response = self.client.post(
            card.url, self.base_data(link='https://example.com/old',
                                     file=self.video_file()))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(pk=card.pk)
        self.assertFalse(obj.file)                     # файл не сохранён
        self.assertEqual(obj.link, 'https://example.com/old')

    # ---------- прочее ----------

    def test_format_data_not_changed_on_update(self):
        """Тип карточки при редактировании не меняется даже с formatData в URL."""
        fmt_other = FormatData.objects.create(format_name='Другое', format_code='other')
        card = self.make_file_card()
        response = self.client.post(card.url + '&formatData=other', self.base_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Content.objects.get(pk=card.pk).formatData, self.fmt_video)

    def test_post_valid_sets_success_message(self):
        card = self.make_file_card()
        response = self.client.post(card.url, self.base_data(), follow=True)
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Файл успешно обновлён!', messages)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ImgFormTest(TestCase):
    """Юнит-тесты ImgForm: XOR источника при загрузке, удержание файла
    при редактировании, валидация изображения."""

    @classmethod
    def setUpTestData(cls):
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        cls.fmt_img = FormatData.objects.create(
            format_name='Изображение', format_code='img')

    def img_file(self, name='picture.png'):
        return SimpleUploadedFile(name, make_png_bytes(),
                                  content_type='image/png')

    def base_data(self, with_link=False, **overrides):
        data = {
            'title': 'Картинка',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        if with_link:
            data['link'] = 'https://example.com/picture'
        data.update(overrides)
        return data

    # ---------- загрузка ----------

    def test_upload_with_file_only_valid_link_cleared(self):
        form = ImgForm(data=self.base_data(with_link=False),
                       files={'file': self.img_file()})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['link'], '')
        self.assertIsInstance(form.cleaned_data['file'], UploadedFile)

    def test_upload_with_link_only_valid_file_none(self):
        form = ImgForm(data=self.base_data(with_link=True))
        self.assertTrue(form.is_valid())
        self.assertIsNone(form.cleaned_data['file'])
        self.assertEqual(form.cleaned_data['link'], 'https://example.com/picture')

    def test_upload_without_both_sources_three_errors(self):
        form = ImgForm(data=self.base_data())
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['file'], ['Необходимо выбрать изображение.'])
        self.assertEqual(form.errors['link'], ['Необходимо заполнить поле ссылки.'])
        self.assertIn('либо выбран файл, либо должно быть заполнено поле ссылки',
                      str(form.non_field_errors()))

    def test_upload_with_both_sources_rejected(self):
        form = ImgForm(data=self.base_data(with_link=True),
                       files={'file': self.img_file()})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.non_field_errors(),
                         ['Допускается заполнять только одно поле!'])

    def test_upload_whitespace_link_counts_as_empty(self):
        form = ImgForm(data=self.base_data(link='   '))
        self.assertFalse(form.is_valid())
        self.assertIn('Необходимо выбрать изображение.', form.errors['file'])

    def test_upload_non_image_rejected(self):
        form = ImgForm(data=self.base_data(),
                       files={'file': SimpleUploadedFile('doc.txt', b'text')})
        self.assertFalse(form.is_valid())
        self.assertTrue(form.errors['file'])

    def test_content_is_optional(self):
        """Описание картинки необязательно — пустой content не ломает валидацию."""
        form = ImgForm(data=self.base_data(with_link=True))
        self.assertTrue(form.is_valid())
        self.assertIn('content', form.fields)
        self.assertFalse(form.fields['content'].required)

    # ---------- редактирование ----------

    def make_file_card(self):
        return Content.objects.create(
            title='Старая', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_img,
            file=self.img_file('old_picture.png'))

    def make_link_card(self):
        return Content.objects.create(
            title='По ссылке', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_img,
            link='https://example.com/old')

    def test_edit_file_card_keeps_old_file_without_flag(self):
        """В отличие от VideoUpdateForm, здесь не нужен file_cleared:
        отсутствие загрузки само по себе означает «оставить файл»."""
        card = self.make_file_card()
        form = ImgForm(data=self.base_data(), instance=card)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['file'].name, card.file.name)
        self.assertNotIsInstance(form.cleaned_data['file'], UploadedFile)
        self.assertEqual(form.cleaned_data['link'], '')

    def test_edit_file_card_with_new_upload_replaces(self):
        card = self.make_file_card()
        form = ImgForm(data=self.base_data(), files={'file': self.img_file()},
                       instance=card)
        self.assertTrue(form.is_valid())
        self.assertIsInstance(form.cleaned_data['file'], UploadedFile)

    def test_edit_file_card_link_is_forced_empty(self):
        """Файловой карточке нельзя приписать ссылку — она стирается clean()."""
        card = self.make_file_card()
        form = ImgForm(data=self.base_data(with_link=True), instance=card)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['link'], '')

    def test_edit_link_card_requires_link(self):
        card = self.make_link_card()
        form = ImgForm(data=self.base_data(), instance=card)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['link'], ['Необходимо заполнить поле ссылки.'])

    def test_edit_link_card_silently_discards_upload(self):
        """Карточку-ссылку нельзя превратить в файловую: загрузка отбрасывается
        без предупреждения (cleaned_data['file'] = None)."""
        card = self.make_link_card()
        form = ImgForm(data=self.base_data(with_link=True),
                       files={'file': self.img_file()}, instance=card)
        self.assertTrue(form.is_valid())
        self.assertIsNone(form.cleaned_data['file'])

    def test_edit_record_without_source_is_error(self):
        card = Content.objects.create(
            title='Битая', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_img)
        form = ImgForm(data=self.base_data(), instance=card)
        self.assertFalse(form.is_valid())
        self.assertIn('У записи нет источника', str(form.non_field_errors()))

    def test_edit_skips_xor_check(self):
        """При редактировании XOR-ветка не применяется: источник живёт в instance,
        а не в POST, и форма не требует его в данных."""
        card = self.make_file_card()
        form = ImgForm(data=self.base_data(), instance=card)
        self.assertTrue(form.is_valid())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UploadImgViewTest(NavRedirectTestMixin, TestCase):
    """Тесты страницы добавления изображения (UploadImgView)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = make_user(cls.__name__.lower())
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        cls.fmt_img = FormatData.objects.create(
            format_name='Изображение', format_code='img')

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse('storage_admin:upload_img') + '?formatData=img'

    def img_file(self, name='picture.png'):
        return SimpleUploadedFile(name, make_png_bytes(),
                                  content_type='image/png')

    def base_data(self, with_link=False, **overrides):
        data = {
            'title': 'Картинка-карточка',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        if with_link:
            data['link'] = 'https://example.com/picture'
        data.update(overrides)
        return data

    # ---------- GET ----------

    def test_get_uses_correct_template_and_unbound_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storage_admin/upload_img.html')
        self.assertFalse(response.context['form'].is_bound)

    # ---------- POST: источник — файл ----------

    def test_post_with_file_creates_card(self):
        response = self.client.post(self.url, self.base_data(file=self.img_file()))
        self.assertEqual(response.status_code, 302)
        self.assertNavRedirects(response, grade='5', subject='math', presentation='docs_cinema')

        obj = Content.objects.get(title='Картинка-карточка')
        self.assertEqual(obj.formatData, self.fmt_img)
        self.assertTrue(obj.file)
        self.assertTrue(default_storage.exists(obj.file.name))
        self.assertEqual(obj.status, 1)

    # ---------- POST: источник — ссылка ----------

    def test_post_with_link_creates_card_without_file(self):
        response = self.client.post(self.url, self.base_data(with_link=True))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(title='Картинка-карточка')
        self.assertFalse(obj.file)
        self.assertEqual(obj.link, 'https://example.com/picture')

    # ---------- POST: ошибки ----------

    def test_post_without_any_source_is_rejected(self):
        """Ни файла, ни ссылки — форма не даёт создать пустую карточку."""
        response = self.client.post(self.url, self.base_data())
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Content.objects.exists())

    def test_post_with_both_sources_rejected(self):
        response = self.client.post(
            self.url, self.base_data(with_link=True, file=self.img_file()))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Content.objects.exists())

    def test_post_empty_status_defaults_to_3(self):
        """Источник указываем ссылкой — без него форма невалидна."""
        response = self.client.post(self.url, self.base_data(with_link=True, status=''))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Content.objects.get(title='Картинка-карточка').status, 3)

    def test_post_with_unknown_format_code_shows_db_error(self):
        response = self.client.post(
            reverse('storage_admin:upload_img') + '?formatData=nope',
            self.base_data(with_link=True))
        self.assertEqual(response.status_code, 200)
        self.assertIn('Произошла ошибка при сохранении в БД', response.context['error'])
        self.assertFalse(Content.objects.exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UpdateImgViewTest(TestCase):
    """Тесты страницы редактирования изображения (UpdateImgView)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = make_user(cls.__name__.lower())
        cls.grade = Grades.objects.create(grade_name='5 класс', grade_code='5')
        cls.other_grade = Grades.objects.create(grade_name='9 класс', grade_code='9')
        cls.subject = Subjects.objects.create(subject_name='Математика', subject_code='math')
        cls.presentation = Presentation.objects.create(
            presentation_name='Документальное кино', presentation_code='docs_cinema')
        cls.fmt_img = FormatData.objects.create(
            format_name='Изображение', format_code='img')

    def setUp(self):
        self.client.force_login(self.user)

    def img_file(self, name='picture.png'):
        return SimpleUploadedFile(name, make_png_bytes(),
                                  content_type='image/png')

    def make_file_card(self):
        card = Content.objects.create(
            title='Старая картинка', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_img,
            file=self.img_file('old_picture.png'))
        card.url = reverse('storage_admin:update_img') + f'?id={card.id}'
        return card

    def make_link_card(self):
        card = Content.objects.create(
            title='Картинка по ссылке', status=1,
            grade=self.grade, subject=self.subject,
            presentation=self.presentation, formatData=self.fmt_img,
            link='https://example.com/old')
        card.url = reverse('storage_admin:update_img') + f'?id={card.id}'
        return card

    def base_data(self, with_link=False, **overrides):
        data = {
            'title': 'Обновлённая картинка',
            'status': 1,
            'grade': self.grade.grade_code,
            'subject': self.subject.subject_code,
            'presentation': self.presentation.presentation_code,
        }
        if with_link:
            data['link'] = 'https://example.com/new'
        data.update(overrides)
        return data

    # ---------- GET ----------

    def test_get_renders_template_with_prefilled_form(self):
        card = self.make_file_card()
        response = self.client.get(card.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'storage_admin/update_img.html')
        self.assertEqual(response.context['form'].instance.pk, card.pk)
        self.assertEqual(response.context['form'].initial.get('title'), 'Старая картинка')

    def test_get_without_id_redirects_with_warning(self):
        response = self.client.get(reverse('storage_admin:update_img'), follow=True)
        self.assertEqual(response.redirect_chain[-1][0], reverse('storage:index'))
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Не передан обязательный параметр: id', messages)

    def test_get_unknown_id_returns_404(self):
        response = self.client.get(
            reverse('storage_admin:update_img') + '?id=999999')
        self.assertEqual(response.status_code, 404)

    # ---------- редактирование файловой карточки ----------

    def test_post_without_upload_keeps_file(self):
        """Пустое поле файла при редактировании сохраняет старый файл:
        ImgForm.clean() удерживает old_file, clean_old_file его не трогает."""
        card = self.make_file_card()
        response = self.client.post(card.url, self.base_data())
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(pk=card.pk)
        self.assertEqual(obj.file.name, card.file.name)
        self.assertTrue(default_storage.exists(card.file.name))

    def test_post_with_new_upload_replaces_file(self):
        card = self.make_file_card()
        response = self.client.post(card.url, self.base_data(file=self.img_file()))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(pk=card.pk)
        self.assertFalse(default_storage.exists(card.file.name))   # clean_old_file
        self.assertTrue(default_storage.exists(obj.file.name))
        self.assertNotEqual(obj.file.name, card.file.name)

    def test_post_invalid_keeps_old_file(self):
        card = self.make_file_card()
        response = self.client.post(card.url, self.base_data(status='abc'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['error'],
                         'Проверьте правильность заполнения формы.')
        self.assertTrue(default_storage.exists(card.file.name))

    # ---------- редактирование карточки со ссылкой ----------

    def test_post_link_card_updates_link(self):
        card = self.make_link_card()
        response = self.client.post(card.url, self.base_data(with_link=True))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(pk=card.pk)
        self.assertEqual(obj.link, 'https://example.com/new')
        self.assertFalse(obj.file)

    def test_post_valid_sets_success_message(self):
        card = self.make_link_card()
        response = self.client.post(card.url, self.base_data(with_link=True), follow=True)
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Картинка успешно обновлена!', messages)

    def test_post_link_card_with_uploaded_file_is_ignored(self):
        """Карточку-ссылку нельзя превратить в файловую: загрузка отбрасывается,
        но сама ссылка из POST сохраняется — её менять можно."""
        card = self.make_link_card()
        response = self.client.post(
            card.url, self.base_data(with_link=True, file=self.img_file()))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(pk=card.pk)
        self.assertFalse(obj.file)                              # файл не сохранён
        self.assertEqual(obj.link, 'https://example.com/new')   # ссылка обновилась


    # ---------- прочее ----------

    def test_format_data_not_changed_on_update(self):
        """Тип карточки не меняется даже с formatData в URL."""
        fmt_other = FormatData.objects.create(format_name='Другое', format_code='other')
        card = self.make_file_card()
        response = self.client.post(card.url + '&formatData=other', self.base_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Content.objects.get(pk=card.pk).formatData, self.fmt_img)

    def test_post_link_card_file_upload_does_not_affect_link(self):
        """Загрузка файла у ссылочной карточки не влияет на ссылку:
        файл отброшен, прежняя ссылка сохранена без изменений."""
        card = self.make_link_card()
        response = self.client.post(
            card.url, self.base_data(link='https://example.com/old',
                                     file=self.img_file()))
        self.assertEqual(response.status_code, 302)

        obj = Content.objects.get(pk=card.pk)
        self.assertFalse(obj.file)
        self.assertEqual(obj.link, 'https://example.com/old')


class ContentUrlsAuthTest(TestCase):
    """Все обёртки views.py закрыты login_required:
    анонимный пользователь отправляется на логин, а не на страницу формы."""

    def make_urls(self):
        return [
            reverse('storage_admin:upload') + '?formatData=pdf',
            reverse('storage_admin:upload_text'),
            reverse('storage_admin:update_text'),
            reverse('storage_admin:upload_pdf') + '?formatData=pdf',
            reverse('storage_admin:update_pdf'),
            reverse('storage_admin:upload_video') + '?formatData=video',
            reverse('storage_admin:update_video'),
            reverse('storage_admin:upload_img') + '?formatData=img',
            reverse('storage_admin:update_img'),
        ]

    def test_anonymous_redirects_to_login(self):
        for url in self.make_urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(settings.LOGIN_URL, response['Location'])

    def test_authenticated_reaches_dispatch(self):
        """Авторизованный пользователь доходит до вьюх: upload-страницы рендерятся,
        update-страницы без id дают фабричный редирект (не редирект на логин)."""
        user = make_user('auth_urls')
        self.client.force_login(user)

        for url in self.make_urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                # 200 — форма; 302 — фабричный редирект (нет id / нет formatData);
                # главное — не редирект на страницу логина
                self.assertNotIn(settings.LOGIN_URL, response.get('Location', ''))
