from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import require_auth
from app.api.routers import auth, availabilities, health, members, public, roles, schedules, slots, users
from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()
configure_logging()
# Em produção derruba o boot se senhas/segredo estiverem no padrão.
settings.validate_security()

# Documentação interativa só fora de produção — não expõe o mapa da API.
_docs = {} if not settings.is_production else {"docs_url": None, "redoc_url": None, "openapi_url": None}
app = FastAPI(title=settings.app_name, **_docs)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    # A autenticação é por header Bearer, não por cookie — não precisa de credentials.
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    # Respostas da API (escalas, integrantes, tokens) não devem ficar em cache.
    if request.url.path.startswith(("/auth", "/public")) or "authorization" in request.headers:
        response.headers.setdefault("Cache-Control", "no-store")
    return response


# Public routers
app.include_router(health.router)
app.include_router(auth.router)
# Sem login: o acesso é pelo token aleatório do link pessoal do integrante.
app.include_router(public.router)

# Protected routers — require a valid bearer token
protected = [Depends(require_auth)]
app.include_router(members.router, dependencies=protected)
app.include_router(roles.router, dependencies=protected)
app.include_router(slots.router, dependencies=protected)
app.include_router(availabilities.router, dependencies=protected)
app.include_router(schedules.router, dependencies=protected)
app.include_router(users.router, dependencies=protected)
