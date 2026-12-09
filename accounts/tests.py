from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class BaseAccountTest(TestCase):
    """Общий пользователь: все nullable-поля заполнены явно,
    чтобы тесты не зависели от того, None или '' хранит пустое поле."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='existing@example.com',
            password='OldPass12345!',
            username='existing',
            first_name='Старое',
            last_name='Имя',
            phone_number='+70000000000',
        )

    def login(self):
        self.client.force_login(self.user)


# ---------------------------------------------------------------- модель
class UserModelTest(BaseAccountTest):
    def test_create_user_hashes_password(self):
        user = User.objects.create_user(
            email='u1@example.com', password='StrongPass123!', username='u1')
        self.assertTrue(user.check_password('StrongPass123!'))
        self.assertNotEqual(user.password, 'StrongPass123!')

    def test_create_user_nullable_fields_are_none_or_empty(self):
        user = User.objects.create_user(
            email='u2@example.com', password='StrongPass123!', username='u2')
        self.assertIn(user.last_name, (None, ''))
        self.assertIn(user.phone_number, (None, ''))

    def test_create_superuser_flags(self):
        user = User.objects.create_superuser(
            email='admin@example.com', password='StrongPass123!', username='admin')
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_username_unique(self):
        User.objects.create_user(
            email='a@example.com', password='StrongPass123!', username='dup')
        with self.assertRaises(Exception):
            User.objects.create_user(
                email='b@example.com', password='StrongPass123!', username='dup')

    def test_str_returns_email(self):
        self.assertEqual(str(self.user), 'existing@example.com')

    def test_get_full_name_with_filled_fields(self):
        self.assertEqual(self.user.get_full_name(), 'Старое Имя')

    def test_get_full_name_with_none_fields_returns_email(self):
        user = User.objects.create_user(
            email='none@example.com', password='StrongPass123!', username='none')
        self.assertEqual(user.get_full_name(), 'none@example.com')

    def test_get_short_name_with_none_first_name_returns_email(self):
        user = User.objects.create_user(
            email='none@example.com', password='StrongPass123!', username='none')
        self.assertEqual(user.get_short_name(), 'none@example.com')


# ---------------------------------------------------------------- сессия
# Требует маршрута: path('session_info/', views.get_session_info, name='session_info')
# Если эндпоинт не нужен — удалите этот класс целиком.
class SessionInfoTest(BaseAccountTest):
    def test_anonymous_returns_zero_id(self):
        response = self.client.get(reverse('accounts:session_info'))
        data = response.json()
        self.assertEqual(data['user_id'], 0)
        self.assertIsNone(data['username'])
        self.assertIsNone(data['is_staff'])

    def test_authenticated_returns_user_data(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('accounts:session_info'))
        data = response.json()
        self.assertEqual(data['user_id'], self.user.id)
        self.assertEqual(data['username'], self.user.username)
        self.assertFalse(data['is_staff'])


# ---------------------------------------------------------------- регистрация
class SignupViewTest(TestCase):
    def setUp(self):
        self.url = reverse('accounts:signup')

    def data(self, **overrides):
        base = {
            'username': 'newuser',
            'email': 'new@example.com',
            'first_name': 'Иван',
            'last_name': 'Иванов',
            'phone_number': '+79990001122',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        }
        base.update(overrides)
        return base

    def test_get_renders_signup(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/signup.html')

    def test_post_valid_creates_user_with_hashed_password(self):
        response = self.client.post(self.url, self.data())
        self.assertEqual(User.objects.filter(email='new@example.com').count(), 1)
        user = User.objects.get(email='new@example.com')
        self.assertTrue(user.check_password('StrongPass123!'))
        self.assertNotEqual(user.password, 'StrongPass123!')

    def test_post_duplicate_email_rejected(self):
        User.objects.create_user(
            email='taken@example.com', password='StrongPass123!', username='taken')
        response = self.client.post(self.url, self.data(email='taken@example.com'))
        self.assertFalse(
            User.objects.filter(username='newuser').exists())
        self.assertContains(response, 'Такой E-mail уже существует!')

    def test_post_duplicate_username_rejected(self):
        User.objects.create_user(
            email='other@example.com', password='StrongPass123!', username='newuser')
        response = self.client.post(self.url, self.data())
        self.assertFalse(
            User.objects.filter(email='new@example.com').exists())
        self.assertTrue(response.context['form'].errors)

    def test_post_mismatched_passwords_rejected(self):
        response = self.client.post(
            self.url, self.data(password2='OtherPass12345!'))
        self.assertFalse(
            User.objects.filter(email='new@example.com').exists())
        self.assertTrue(response.context['form'].errors)

    def test_post_weak_password_rejected(self):
        """Слишком короткий пароль не проходит AUTH_PASSWORD_VALIDATORS."""
        response = self.client.post(
            self.url, self.data(password1='abc', password2='abc'))
        self.assertFalse(
            User.objects.filter(email='new@example.com').exists())

    def test_post_optional_fields_empty_ok(self):
        """first_name/last_name/phone_number необязательны."""
        response = self.client.post(self.url, self.data(
            first_name='', last_name='', phone_number=''))
        user = User.objects.get(email='new@example.com')
        self.assertIn(user.first_name, (None, ''))
        self.assertIn(user.last_name, (None, ''))


# ---------------------------------------------------------------- вход
class LoginViewTest(BaseAccountTest):
    def setUp(self):
        self.url = reverse('accounts:login')

    def test_get_renders_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/login.html')

    def test_post_valid_login_redirects(self):
        response = self.client.post(self.url, {
            'username': 'existing@example.com',
            'password': 'OldPass12345!',
        })
        self.assertRedirects(response, reverse('storage:index'))

    def test_post_unknown_email_shows_error(self):
        response = self.client.post(self.url, {
            'username': 'ghost@example.com',
            'password': 'OldPass12345!',
        })
        self.assertEqual(response.context['error'], 'Ошибка авторизации!')

    def test_post_wrong_password_shows_error(self):
        response = self.client.post(self.url, {
            'username': 'existing@example.com',
            'password': 'WrongPass12345!',
        })
        self.assertEqual(response.context['error'], 'Ошибка авторизации!')

    def test_post_invalid_email_format_rejected_by_form(self):
        response = self.client.post(self.url, {
            'username': 'not-an-email',
            'password': 'OldPass12345!',
        })
        # кривой email — ошибка поля, а не «Ошибка авторизации!»
        self.assertIsNone(response.context['error'])
        self.assertTrue(response.context['form'].errors)


# ---------------------------------------------------------------- смена пароля
class PasswordChangeViewTest(BaseAccountTest):
    def setUp(self):
        self.url = reverse('accounts:password_change')

    def new_data(self, **overrides):
        base = {
            'old_password': 'OldPass12345!',
            'new_password1': 'NewStrongPass123!',
            'new_password2': 'NewStrongPass123!',
        }
        base.update(overrides)
        return base

    def test_anonymous_redirects_to_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_get_renders_cabinet(self):
        self.login()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/cabinet_view.html')

    def test_post_valid_changes_password_and_keeps_session(self):
        self.login()
        response = self.client.post(self.url, self.new_data())
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewStrongPass123!'))
        # сессия не разорвана после update_session_auth_hash
        self.assertIn('_auth_user_id', self.client.session)

    def test_post_wrong_old_password_shows_error_and_keeps_old(self):
        self.login()
        response = self.client.post(
            self.url, self.new_data(old_password='Incorrect!'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OldPass12345!'))
        self.assertTrue(response.context['customPasswordChangeForm'].errors)


# ---------------------------------------------------------------- смена имени
class FirstNameChangeTest(BaseAccountTest):
    def setUp(self):
        self.url = reverse('accounts:first_name_change')

    def test_get_renders_cabinet(self):
        self.login()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['customFirst_nameChangeForm'].is_bound)

    def test_post_valid_updates_first_name_only(self):
        self.login()
        response = self.client.post(self.url, {'first_name': 'Новое'})
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Новое')
        self.assertEqual(self.user.last_name, 'Имя')     # прочие поля не тронуты
        self.assertEqual(self.user.phone_number, '+70000000000')

    def test_post_missing_field_does_not_crash(self):
        """first_name — required=True в форме: пустой POST не ломает вьюху."""
        self.login()
        response = self.client.post(self.url, {})
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Старое')
