from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.forms import (
    UserCreationForm,
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
)
from django.core.exceptions import ValidationError

from .models import User


class LoginForm(AuthenticationForm):
    username = forms.EmailField(
        label='Электронная почта',
        max_length=254,
        widget=forms.EmailInput(attrs={'class': 'form-control',
                                       'placeholder': 'Электронная почта'}),
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )


class SignUpForm(UserCreationForm):
    username = forms.CharField(
        label='Имя пользователя',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    first_name = forms.CharField(
        label='Имя',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    last_name = forms.CharField(
        label='Фамилия',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    phone_number = forms.CharField(
        label='Телефон',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    password1 = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    password2 = forms.CharField(
        label='Подтверждение пароля',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    email = forms.EmailField(
        max_length=254,
        help_text='Введите действующий email.',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = get_user_model()
        # password1/password2 — поля формы, а не модели: в fields их не указываем
        fields = ['username', 'email', 'first_name', 'last_name', 'phone_number']

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Такой E-mail уже существует!')
        return email

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        # обращаемся через .get(): если password1 не прошла валидацию,
        # её в cleaned_data уже нет, и прямой доступ даст KeyError
        if not password1:
            return password2
        if password1 != password2:
            raise forms.ValidationError('Пароли не совпадают!')
        try:
            # вручную объявленные поля не наследуют валидаторы UserCreationForm
            password_validation.validate_password(password2)
        except ValidationError as e:
            self.add_error('password2', e)
        return password2


class CustomPasswordChangeForm(PasswordChangeForm):
    old_password = forms.CharField(
        label='Старый пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    new_password1 = forms.CharField(
        label='Новый пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    new_password2 = forms.CharField(
        label='Подтвердите новый пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    field_order = ['old_password', 'new_password1', 'new_password2']
    # clean_old_password и clean_password2 не переопределяем:
    # базовый PasswordChangeForm уже проверяет и старый пароль, и совпадение нового


class CustomPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(
        label='Адрес электронной почты:',
        max_length=254,
        widget=forms.EmailInput(attrs={'class': 'form-control',
                                       'autocomplete': 'email'}),
    )


class CustomFirst_nameChangeForm(forms.ModelForm):
    # required=True: модельное blank=True делает поле необязательным,
    # и пустой POST затирал бы имя пустой строкой
    first_name = forms.CharField(
        label='Имя',
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control fw-semibold fc-black',
                                      'aria-describedby': 'basic-addon2',
                                      'placeholder': 'Имя'}),
    )

    class Meta:
        model = get_user_model()
        fields = ['first_name']


class CustomSetPasswordForm(SetPasswordForm):
    new_password1 = forms.CharField(
        label='Новый пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    new_password2 = forms.CharField(
        label='Повтор нового пароля',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
