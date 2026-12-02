from django.contrib import admin
from django.contrib.auth.decorators import login_required
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve

from visitors.views import home

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('accounts/', include('accounts.urls')),
    path('', include('visitors.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    urlpatterns.insert(0, path(
        'media/profile_images/<path:path>',
        login_required(serve),
        {'document_root': settings.MEDIA_ROOT / 'profile_images'},
        name='profile_image_media',
    ))
