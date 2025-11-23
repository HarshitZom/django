from django.urls import path, re_path
from django.utils.translation import gettext_lazy as _
from django.views.generic import TemplateView

view = TemplateView.as_view(template_name='dummy.html')

app_name = 'account'
urlpatterns = [
    re_path(_(r'^register/$'), view, name='register'),
    re_path(_(r'^register-without-slash$'), view, name='register-without-slash'),
    path(_('register-as-path/'), view, name='register-as-path'),
    # URL pattern with optional named group
    re_path(_(r'^books/(?:(?P<year>\d{4})/)?$'), view, name='books'),
]
