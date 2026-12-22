from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker


def database_available(factory: sessionmaker[Session] | None) -> bool:
    if factory is None:
        return False

    try:
        with factory() as session:
            result: int | None = session.scalar(select(1))
            return result == 1
    except SQLAlchemyError:
        return False
