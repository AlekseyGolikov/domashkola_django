#accounts/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils import timezone


class CustomUserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Необходимо ввести адрес электронной почты')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Суперпользователь должен иметь параметр is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Суперпользователь должен иметь параметр is_superuser=True.')
        return self._create_user(email, password, **extra_fields)

class User(AbstractUser):
    username = models.CharField(max_length=30, unique=True, verbose_name='Логин')
    email = models.EmailField(unique=True, verbose_name='Электронная почта')
    first_name = models.CharField(max_length=30, blank=True, null=True, verbose_name='Имя')
    last_name = models.CharField(max_length=30, blank=True, null=True, verbose_name='Фамилия')
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    # Дополнительные поля для вашего приложения
    phone_number = models.CharField(max_length=15, blank=True, null=True, verbose_name='Телефон')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    status = models.IntegerField(default=1)
        # status = 1 - пользователь с наименьшим уровнем доступа
        # status = 2 - пользователю доступны записи с полями status=1 и 2
        # status = 3 - пользователю доступны записи с полями status=1, 2 и 3

    objects = CustomUserManager()

    USERNAME_FIELD = 'email' # Поле для аутентификации (вместо username)
    REQUIRED_FIELDS = [] # Дополнительные обязательные поля

    def __str__(self):
        return self.email

    def get_full_name(self):
        full_name = ' '.join(filter(None, [self.first_name, self.last_name]))
        return full_name or self.email

    def get_short_name(self):
        return self.first_name or self.email

