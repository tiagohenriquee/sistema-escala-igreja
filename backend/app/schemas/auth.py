from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    # Ministério do usuário autenticado — o painel usa para se identificar.
    ministry: str
    ministry_label: str
