from pydantic import BaseModel, Field, field_validator


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("username")
    @classmethod
    def _strip_username(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Informe o usuário")
        return value


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    # Segundos até o token expirar — o painel usa para encerrar a sessão no horário.
    expires_in: int
    # Ministério do usuário autenticado — o painel usa para se identificar.
    ministry: str
    ministry_label: str


class SessionOut(BaseModel):
    username: str
    ministry: str
    ministry_label: str
    expires_at: int
