import argparse
from getpass import getpass

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.session import create_db_engine, create_session_factory
from app.infrastructure.passwords import password_hasher
from app.repositories.users import DuplicateUsername, UserRepository


def parse_username(value: str) -> str:
    username = value.strip()
    if not 1 <= len(username) <= 128 or "\x00" in username:
        raise argparse.ArgumentTypeError("Use 1 to 128 characters for the username.")
    return username


def create_admin(factory: sessionmaker[Session], username: str) -> None:
    with factory() as session:
        if UserRepository(session).by_name(username) is not None:
            raise DuplicateUsername

    password = getpass("Password: ")
    if len(password) < 8:
        raise ValueError("Use at least 8 characters.")

    if password != getpass("Confirm password: "):
        raise ValueError("Passwords do not match.")

    password_hash = password_hasher.hash(password)
    with factory() as session:
        UserRepository(session).create(username, password_hash)


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an XR-DRPG administrator.")
    parser.add_argument("--username", required=True, type=parse_username)
    args = parser.parse_args()

    url = Settings().database_url
    if url is None:
        parser.error("POSTGRES_PASSWORD is required.")

    engine = create_db_engine(url)
    try:
        create_admin(create_session_factory(engine), args.username)
    except DuplicateUsername:
        parser.error("Username already exists.")
    except ValueError as exc:
        parser.error(str(exc))
    except SQLAlchemyError:
        parser.error("Could not create user. Check the database and migrations.")
    except (EOFError, KeyboardInterrupt):
        parser.error("Cancelled.")
    finally:
        engine.dispose()

    print("Administrator created.")


if __name__ == "__main__":
    main()
