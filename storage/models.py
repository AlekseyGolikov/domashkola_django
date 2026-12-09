from django.db import models
from django.utils import timezone
import textwrap


class Grades(models.Model):
    grade_name = models.CharField(max_length=50)
    grade_code = models.CharField(max_length=20, unique=True)

    def __str__(self):
        # return str(self.id)+' | '+self.grade_code+' | '+self.grade_name+'\n'
        return self.grade_name


class Subjects(models.Model):
    subject_name = models.CharField(max_length=50)
    subject_code = models.CharField(max_length=20, unique=True)
    def __str__(self):
        return self.subject_name


class Presentation(models.Model):
    presentation_name = models.CharField(max_length=50)
    presentation_code = models.CharField(max_length=20, unique=True)
    def __str__(self):
        return self.presentation_name


class FormatData(models.Model):
    format_name = models.CharField(max_length=50)
    format_code = models.CharField(max_length=20, unique=True)
    def __str__(self):
        return self.format_name


class Content(models.Model):
    # варианты уровня доступа
    STATUS_CHOICES = [
        (1, 'Уровень базовый'),  # вместо текстов подставьте свои названия
        (2, 'Уровень 2'),
        (3, 'Уровень 3'),
    ]
    title = models.TextField(null=True, blank=True, default="", verbose_name="Заголовок карточки")    # null=True blank=True - поле необязательно для заполнения в БД и необязательно при валидации форм
    content = models.TextField(null=True, blank=True, default="", verbose_name="Текст материала")
    link = models.TextField(null=True, blank=True, default="", verbose_name="Ссылка на материал")
    timestamp = models.DateTimeField(auto_now_add=True)     #auto_now_add=True - автоматически записать текущую дату и время при первом создании объекта — и больше никогда не менять
    file = models.FileField(upload_to='files/', null=True, blank=True, verbose_name='Файл', default=None)
    status = models.IntegerField(choices=STATUS_CHOICES, null=False, blank=True, default=3, verbose_name='Уровень доступа')
        # status = 1 - запись доступна только пользователям с полем status=1
        # status = 2 - запись доступна только пользователям с полем status=2
        # status = 3 - запись доступна только пользователям с полем status=3
        # назначить default самый максимальный приоритет, это самое большое число

    grade = models.ForeignKey(Grades, on_delete=models.SET_NULL, null=True, to_field='grade_code', verbose_name="Возрастная категория")
    subject = models.ForeignKey(Subjects, on_delete=models.SET_NULL, null=True, to_field='subject_code', verbose_name="Предмет")
    presentation = models.ForeignKey(Presentation, on_delete=models.SET_NULL, null=True, to_field='presentation_code', verbose_name="Категория")
    formatData = models.ForeignKey(FormatData, on_delete=models.SET_NULL, null=True, to_field='format_code')
    def __str__(self):
        return str(self.id)+' | '+str(self.grade_id)+' | '+str(self.subject_id)+' | '+str(self.presentation_id)+' | '+str(self.formatData_id)+' | '+str(self.timestamp)+' | '+textwrap.shorten(self.content, width=20, placeholder="...")+'\n'
