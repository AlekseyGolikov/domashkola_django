from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render, reverse

from .forms import (CustomFirst_nameChangeForm, CustomPasswordChangeForm,
                    LoginForm, SignUpForm)


def get_user_content(user):
    return {
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'status': user.status,
        'is_active': user.is_active,
        'date_joined': user.date_joined,
        'last_login': user.last_login,
    }


def get_session_info(request):
    res = {'user_id': 0, 'username': None, 'is_staff': None}
    user = request.user
    if user.is_authenticated:
        res['user_id'] = user.id
        res['username'] = user.username
        res['is_staff'] = user.is_staff
    return JsonResponse(res)


def login_view(request):
    error = None
    if request.method == 'POST':
        form = LoginForm(data=request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password'],
            )
            if user is not None:
                login(request, user)
                return redirect('storage:index')
            error = 'Адрес электронной почты или пароль введены не верно!'
        else:
            # non-field ошибки = неверные учётные данные;
            # ошибки полей (кривой email) не считаем ошибкой авторизации
            if form.non_field_errors():
                error = 'Ошибка авторизации!'
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form, 'error': error})

def logout_view(request):
    logout(request)
    return redirect('storage:index')


def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password1'])
            user.save()
            return render(request, 'accounts/signup_done.html')
    else:
        form = SignUpForm()
    return render(request, 'accounts/signup.html', {'form': form})


@login_required
def password_change_view(request):
    user = request.user
    content = get_user_content(user)
    first_name_form = CustomFirst_nameChangeForm(instance=user)
    if request.method == 'POST':
        password_change_form = CustomPasswordChangeForm(user, request.POST)
        if password_change_form.is_valid():
            password_change_form.save()
            update_session_auth_hash(request, user)
            return redirect(reverse('accounts:password_change_done'))
    else:
        password_change_form = CustomPasswordChangeForm(user)
    return render(request, 'accounts/cabinet_view.html', {
        'content': content,
        'customPasswordChangeForm': password_change_form,
        'customFirst_nameChangeForm': first_name_form,
    })


@login_required
def cabinet_view(request):
    user = request.user
    return render(request, 'accounts/cabinet_view.html', {
        'content': get_user_content(user),
        'customPasswordChangeForm': CustomPasswordChangeForm(user),
        'customFirst_nameChangeForm': CustomFirst_nameChangeForm(instance=user),
    })


@login_required
def first_name_change(request):
    user = request.user
    content = get_user_content(user)
    password_change_form = CustomPasswordChangeForm(user)
    if request.method == 'POST':
        first_name_form = CustomFirst_nameChangeForm(request.POST, instance=user)
        if first_name_form.is_valid():
            first_name_form.save()
    else:
        first_name_form = CustomFirst_nameChangeForm(instance=user)
    return render(request, 'accounts/cabinet_view.html', {
        'content': content,
        'customPasswordChangeForm': password_change_form,
        # ключи контекста — только латиницей: шаблон читает customFirst_nameChangeForm
        'customFirst_nameChangeForm': first_name_form,
    })
