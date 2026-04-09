import os
from django.core.asgi import get_asgi_application

# ⚠️ Attention : l'application Django doit être configurée AVANT d'importer routing
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ind_fuel.settings')

# Configurer d'abord l'application Django
django_asgi_app = get_asgi_application()

# Ensuite seulement importer routing (qui dépend de Django)
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from sensors import routing

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(routing.websocket_urlpatterns)
    ),
})