from django.shortcuts import render, redirect, HttpResponse
from django.http import JsonResponse
from .models import Content, Grades, Subjects, Presentation, FormatData
# from django.views.generic.list import ListView
from django.contrib.auth.decorators import login_required
from accounts.models import User
from . import views


@login_required
def index(request):
	user_id = request.session.get('_auth_user_id')
	user_is_staff = User.objects.get(id = int(user_id)).is_staff

	return render(request, 'storage/index.html', {'user_is_staff': user_is_staff})


def menujson(request):
	res = {}
	user_id = request.session.get('_auth_user_id')
	user_is_authenticated = False
	if user_id is not None:
		user_status = User.objects.get(id = int(user_id)).status
		user_is_authenticated = True
	else:
		return redirect('storage:index')	# если вдруг произошёл разрыв сессии, то загружаем на главную страницу сайта

	if request.method == 'GET':
		# raise Exception('тест')
		try:
			resp1 = Grades.objects.values('grade_name', 'grade_code').order_by('id')
			resp2 = Subjects.objects.values('subject_name', 'subject_code').order_by('id')
			resp3 = Presentation.objects.values('presentation_name', 'presentation_code').order_by('id')
			resp4 = FormatData.objects.values('format_name', 'format_code').order_by('id')

			if user_status == 1:
				resp5 = Content.objects.exclude(status=3).exclude(status=2).values('id','grade_id', 'subject_id', 'presentation_id', 'formatData_id', 'title', 'content', 'link', 'file').order_by('id')
			if user_status == 2:
				resp5 = Content.objects.exclude(status=3).values('id','grade_id', 'subject_id', 'presentation_id', 'formatData_id', 'title', 'content', 'link', 'file').order_by('id')
			if user_status == 3:
				resp5 = Content.objects.values('id','grade_id', 'subject_id', 'presentation_id', 'formatData_id', 'title', 'content', 'link', 'file').order_by('id')

			res1 = [item for item in resp1]
			res2 = [item for item in resp2]
			res3 = [item for item in resp3]
			res4 = [item for item in resp4]
			res5 = [item for item in resp5]
			res['grades'] = res1
			res['subjects'] = res2
			res['presentation'] = res3
			res['formatData'] = res4
			res['content'] = res5
			return JsonResponse(res, safe=False)
		except Exception as e:
			error = f'Произошла ошибка при доступе к БД: {e}'
			return render(request, 'index/error.html', {'error': error, 'user_is_authenticated': user_is_authenticated})
	else:
		return redirect('storage:index')


@login_required
def admin_view(request):
    user_id = request.session.get('_auth_user_id')
    user = User.objects.get(id=int(user_id))
    content = {'username': user.username,
               'email': user.email,
               'first_name': user.first_name,
               'last_name': user.last_name,
               'status': user.status,
               'is_active': user.is_active,
               'date_joned': user.date_joined,
               'last_login': user.last_login }
    return render(request, 'storage/admin.html', {'content': content,})
