from pydantic import BaseModel, ConfigDict, Field

# Teto defensivo: evita que um erro de digitação crie centenas de vagas.
MAX_ROLE_QUANTITY = 20


class SlotRoleRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    # Quantas pessoas essa função precisa neste dia.
    quantity: int = 1


class SlotRoleInput(BaseModel):
    role_id: int
    quantity: int = Field(default=1, ge=1, le=MAX_ROLE_QUANTITY)


class SlotBase(BaseModel):
    label: str
    day_of_week: int | None = None
    order: int = 0
    is_active: bool = True


class SlotCreate(SlotBase):
    roles: list[SlotRoleInput] = []


class SlotUpdate(BaseModel):
    label: str | None = None
    day_of_week: int | None = None
    order: int | None = None
    is_active: bool | None = None
    roles: list[SlotRoleInput] | None = None


class SlotOut(SlotBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    roles: list[SlotRoleRef] = []


class SlotDeleteOut(BaseModel):
    deleted: bool
    # True quando o dia já tinha sido usado em escalas e foi só desativado.
    deactivated: bool
