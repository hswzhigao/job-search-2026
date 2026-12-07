"""Add Google profile columns to an existing account database."""

from sqlalchemy import inspect

from .db import engine

PROFILE_COLUMNS = {
    "display_name": "VARCHAR(120)",
    "email": "VARCHAR(254)",
    "email_verified": "BOOLEAN NOT NULL DEFAULT 0",
}


def migrate(bind=engine):
    with bind.begin() as connection:
        schema = inspect(connection)
        if not schema.has_table("user_account"):
            return
        existing = {column["name"] for column in schema.get_columns("user_account")}
        for name, definition in PROFILE_COLUMNS.items():
            if name not in existing:
                connection.exec_driver_sql(f"ALTER TABLE user_account ADD COLUMN {name} {definition}")


if __name__ == "__main__":
    migrate()
