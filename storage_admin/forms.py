from django import forms
from storage.models import Content
from django.core.files.uploadedfile import UploadedFile  # для того чтобы не проходил валидацию уже загруженный файл при редактировании видео
from io import BytesIO    # для валидации изображений
from PIL import Image       # для валидации изображений
from .validators import validate_pdf, validate_video, validate_image

from django.core.exceptions import ValidationError

# общий словарь виджетов для всех форм Content:
# ровно один источник стилей, чтобы формы не разъезжались
CONTENT_WIDGETS = {
    "title": forms.Textarea(attrs={
        "class": "form-control",
        "placeholder": "Заголовок карточки",
        "rows": 2,
    }),
    "link": forms.Textarea(attrs={
        "class": "form-control",
        "placeholder": "Ссылка на материал",
        "rows": 2,
    }),
    "content": forms.Textarea(attrs={
        "class": "form-control",
        "placeholder": "Введите текст материала",
        "rows": 10,
    }),
    "status": forms.Select(attrs={"class": "form-select"}),
    "grade": forms.Select(attrs={"class": "form-select"}),
    "subject": forms.Select(attrs={"class": "form-select"}),
    "presentation": forms.Select(attrs={"class": "form-select"}),
}

CONTENT_LABELS = {
    "grade": "Класс",
    "subject": "Предмет",
    "presentation": "Презентация",
    "title": "Заголовок",
    "file": "Файл",
    "link": "Ссылка на материал",
    "content": "Текст материала",
    "status": "Статус",
}


class TextForm(forms.ModelForm):
    """Создание и редактирование текстовой карточки."""

    content = forms.CharField(
        required=True,
        label='Текст материала',
        error_messages={'required': 'Заполните текст карточки!'},
        widget=CONTENT_WIDGETS["content"],
    )

    class Meta:
        model = Content
        fields = ["grade", "subject", "presentation", "title", "link", "content", "status"]
        labels = CONTENT_LABELS
        widgets = CONTENT_WIDGETS


class PdfForm(forms.ModelForm):
    """Создание и редактирование pdf-карточки (FileInput, без чекбокса clear)."""

    file = forms.FileField(required=False, widget=forms.FileInput(attrs={
        "class": "form-control",
        "accept": ".pdf",
    }))

    class Meta:
        model = Content
        fields = ["grade", "subject", "presentation", "title", "file", "status"]
        labels = CONTENT_LABELS
        widgets = CONTENT_WIDGETS

    def clean_file(self):
        file = self.cleaned_data.get("file")
        if file:
            validate_pdf(file)
        return file

    def clean(self):
        cleaned_data = super().clean()
        file = cleaned_data.get("file")

        instance = self.instance
        old_file = getattr(instance, "file", None)

        if instance.pk is None:
            # загрузка: файл обязателен
            if not file:
                self.add_error("file", "Необходимо выбрать файл.")
        else:
            # редактирование: только замена — пустое поле всегда означает прежний файл
            if isinstance(file, UploadedFile):
                pass                              # замена файла на новый
            else:
                cleaned_data["file"] = old_file   # прежний файл удерживается в любом случае

        return cleaned_data


class VideoUploadForm(forms.ModelForm):
    """Создание видео: строго один источник — файл или ссылка."""

    file = forms.FileField(required=False, widget=forms.FileInput(attrs={
        "class": "form-control",
        "accept": "video/*",
    }))

    class Meta:
        model = Content
        fields = ["grade", "subject", "presentation", "title", "file", "link", "status"]

        labels = {
            "grade": "Класс",
            "subject": "Предмет",
            "presentation": "Презентация",
            "title": "Заголовок",
            "file": "Видео файл",
            "link": "Ссылка на материал",
            "status": "Статус",
        }

        widgets = {
            "grade": forms.Select(attrs={"class": "form-select"}),
            "subject": forms.Select(attrs={"class": "form-select"}),
            "presentation": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "title": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Заголовок карточки",
                "rows": 2,
            }),
            "link": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Ссылка на материал",
                "rows": 2,
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        file = cleaned_data.get("file")
        link = (cleaned_data.get("link") or "").strip()
        cleaned_data["link"] = link

        has_file = bool(file)
        has_link = bool(link)

        if not has_file and not has_link:
            self.add_error("file", "Необходимо выбрать файл.")
            self.add_error("link", "Необходимо заполнить поле ссылки.")
            raise ValidationError(
                "Для сохранения карточки должен быть либо выбран файл, "
                "либо должно быть заполнено поле ссылки!"
            )

        if has_file and has_link:
            raise ValidationError("Допускается заполнять только одно поле!")

        if has_file:
            cleaned_data["link"] = ""
        else:
            cleaned_data["file"] = None

        return cleaned_data


class VideoUpdateForm(VideoUploadForm):
    """Редактирование видео: тип источника записи не меняется,
    шаблон показывает только существующий источник."""

    def clean(self):
        cleaned_data = super(VideoUploadForm, self).clean()
        file = cleaned_data.get("file")
        link = (cleaned_data.get("link") or "").strip()
        cleaned_data["link"] = link

        instance = self.instance
        old_file = getattr(instance, "file", None)
        old_link = getattr(instance, "link", "") or ""

        new_file = isinstance(file, UploadedFile)
        cleared = self.data.get("file_cleared") == "1"

        if old_file:
            cleaned_data["link"] = ""
            if new_file:
                pass                              # замена файла на новый
            elif not cleared:
                cleaned_data["file"] = old_file   # FileInput прежний файл не возвращает
            else:
                self.add_error("file", "Необходимо выбрать файл.")
        elif old_link:
            cleaned_data["file"] = None
            if not link:
                self.add_error("link", "Необходимо заполнить поле ссылки.")
        else:
            raise ValidationError("У записи нет источника: укажите файл или ссылку.")

        return cleaned_data


class ImgForm(forms.ModelForm):
    """Создание и редактирование карточки изображения (FileInput, без чекбокса clear)."""

    file = forms.FileField(required=False, widget=forms.FileInput(attrs={
        "class": "form-control",
        "accept": "image/*",
    }))

    content = forms.CharField(
        required=False,
        label='Описание картинки',
        widget=CONTENT_WIDGETS["content"],
    )

    class Meta:
        model = Content
        fields = ["grade", "subject", "presentation", "title", "file", "link", "content", "status"]
        labels = {**CONTENT_LABELS, "file": "Изображение"}
        widgets = CONTENT_WIDGETS

    def clean_file(self):
        file = self.cleaned_data.get("file")
        if file and isinstance(file, UploadedFile):
            validate_image(file)
        return file

    def clean(self):
        cleaned_data = super().clean()
        file = cleaned_data.get("file")
        link = (cleaned_data.get("link") or "").strip()
        cleaned_data["link"] = link

        has_file = isinstance(file, UploadedFile)
        has_link = bool(link)

        if self.instance.pk is None:
            # загрузка: строго один источник
            if not has_file and not has_link:
                self.add_error("file", "Необходимо выбрать изображение.")
                self.add_error("link", "Необходимо заполнить поле ссылки.")
                raise ValidationError(
                    "Для сохранения карточки должен быть либо выбран файл, "
                    "либо должно быть заполнено поле ссылки!"
                )
            if has_file and has_link:
                raise ValidationError("Допускается заполнять только одно поле!")

            if has_file:
                cleaned_data["link"] = ""        # файл побеждает, ссылка пустая
            else:
                cleaned_data["file"] = None      # ссылка побеждает, файл пустой
        else:
            # редактирование: тип источника не меняется, файл только заменяется
            old_file = getattr(self.instance, "file", None)
            old_link = getattr(self.instance, "link", "") or ""

            if old_file:
                cleaned_data["link"] = ""
                if not has_file:
                    cleaned_data["file"] = old_file   # прежний файл удерживается
            elif old_link:
                cleaned_data["file"] = None
                if not has_link:
                    self.add_error("link", "Необходимо заполнить поле ссылки.")
            else:
                raise ValidationError("У записи нет источника: укажите файл или ссылку.")

        return cleaned_data
