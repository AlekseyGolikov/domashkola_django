#domshkola/views.py
from django.shortcuts import render

def custom_page_not_found(request, exception):
    # exception может быть None, если 404 вызван не через raise Http404, а по URL
    return render(request, 'index/404.html', status=404)
