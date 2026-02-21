from fastapi import Header, HTTPException, status, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import secrets

from app.core.config import get_settings

basic = HTTPBasic()

def _unauthorized():
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unauthorized",
        headers={"WWW-Authenticate": "Basic"},
    )

def require_admin(
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
    creds: HTTPBasicCredentials = Depends(basic),
) -> None:
    """
    Поддерживаем 2 способа:
    1) X-Admin-Key: <ADMIN_API_KEY> (для API-клиентов)
    2) Basic Auth: username=admin, password=<ADMIN_API_KEY> (для браузера /admin/ui)
    """
    settings = get_settings()
    admin_key = settings.ADMIN_API_KEY

    # 1) Header key
    if x_admin_key and secrets.compare_digest(x_admin_key, admin_key):
        return

    # 2) Basic auth
    if creds:
        ok_user = secrets.compare_digest(creds.username or "", "admin")
        ok_pass = secrets.compare_digest(creds.password or "", admin_key)
        if ok_user and ok_pass:
            return

    _unauthorized()
