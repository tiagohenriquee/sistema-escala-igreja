from sqlalchemy.orm import Session

from app.core.ministries import DEFAULT_MINISTRY


class BaseRepository:
    """Todo acesso a dados acontece dentro de um ministério.

    Guardar o slug aqui garante que nenhuma consulta escape do escopo do
    responsável que está logado.
    """

    def __init__(self, db: Session, ministry: str = DEFAULT_MINISTRY) -> None:
        self.db = db
        self.ministry = ministry
