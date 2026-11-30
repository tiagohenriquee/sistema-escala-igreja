from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _strip_required(value: str, message: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError(message)
    return value


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("username")
    @classmethod
    def _strip_username(cls, value: str) -> str:
        return _strip_required(value, "Informe o usuário")


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    # Segundos até o token expirar — o painel usa para encerrar a sessão no horário.
    expires_in: int
    # Ministério do usuário autenticado — o painel usa para se identificar.
    ministry: str
    ministry_label: str
    name: str
    username: str


class SessionOut(BaseModel):
    user_id: int
    username: str
    name: str
    ministry: str
    ministry_label: str
    expires_at: int


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=1, max_length=256)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    name: str
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime | None = None


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=128, pattern=r"^\s*[A-Za-z0-9._-]+\s*$")
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        return _strip_required(value, "Informe o nome")


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    is_active: bool | None = None
    # Redefinir a senha de outro responsável (ele precisará entrar com a nova).
    password: str | None = Field(default=None, min_length=1, max_length=256)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str | None) -> str | None:
        return None if value is None else _strip_required(value, "Informe o nome")
