import os
from io import BytesIO
from PIL import Image
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile  # для того чтобы не проходил валидацию уже загруженный файл при редактировании видео

STATUS_CHOICES = [
    (1, 'Уровень базовый'),
    (2, 'Уровень 2'),
    (3, 'Уровень 3')
]

# Разрешённые форматы видео (MIME-тип -> расширения)
ALLOWED_VIDEO_TYPES = {
    'video/mp4': ['.mp4'],
    'video/webm': ['.webm'],
    'video/quicktime': ['.mov'],   # MOV, часто у iPhone
    'video/x-msvideo': ['.avi'],
    'video/x-matroska': ['.mkv'],
}

MAX_FILE_SIZE_MB = 200  # лимит размера — подберите под себя

# Разрешённые форматы изображений (MIME-тип -> расширения)
ALLOWED_IMAGE_TYPES = {
    'image/jpeg': ['.jpg', '.jpeg'],
    'image/png': ['.png'],
    'image/gif': ['.gif'],
    'image/webp': ['.webp'],
    'image/svg+xml': ['.svg'],   # если SVG не нужен — уберите эту строку
}

def validate_image(file):
    """Проверяет, что загружено изображение допустимого формата и размера."""
    # 1. Размер
    if file.size > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise ValidationError(
            f'Файл слишком большой. Максимальный размер — {MAX_FILE_SIZE_MB} МБ.'
        )

    # 2. MIME-тип, который прислал браузер
    allowed_extensions = ALLOWED_IMAGE_TYPES.get(file.content_type)
    if not allowed_extensions:
        raise ValidationError('Разрешены только изображения (JPG, PNG, GIF, WebP).')

    # 3. Расширение файла должно соответствовать MIME-типу
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in allowed_extensions:
        raise ValidationError(
            f'Расширение {ext} не соответствует типу файла. '
            f'Ожидается: {", ".join(allowed_extensions)}.'
        )

    # 4. Реальная проверка содержимого через Pillow
    #    (защита от файла с «подделанным» MIME-типом)
    try:
        img = Image.open(BytesIO(file.read()))
        img.verify()   # проверяет целостность файла, не декодируя целиком
    except Exception:
        raise ValidationError('Файл повреждён или не является изображением.')
    finally:
        file.seek(0)  # вернуть указатель в начало, иначе файл не сохранится

def validate_pdf(value):
    ext = os.path.splitext(value.name)[1].lower()
    if ext != '.pdf':
        raise ValidationError('Разрешены только файлы PDF.')

def validate_video(file):
    if file.size > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise ValidationError(
            f'Файл слишком большой. Максимальный размер — {MAX_FILE_SIZE_MB} МБ.'
        )

    allowed_extensions = ALLOWED_VIDEO_TYPES.get(file.content_type)
    if not allowed_extensions:
        raise ValidationError('Разрешены только видеофайлы (MP4, WebM, MOV, AVI, MKV).')

    ext = os.path.splitext(file.name)[1].lower()
    if ext not in allowed_extensions:
        raise ValidationError(
            f'Расширение {ext} не соответствует типу файла. '
            f'Ожидается: {", ".join(allowed_extensions)}.'
        )
