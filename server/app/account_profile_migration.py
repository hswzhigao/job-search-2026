"""Migrate profile fields and enforce one account per normalized contact email."""

from sqlalchemy import inspect, text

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

        # Stop before editing anything when different accounts share a normalized address.
        rows = connection.exec_driver_sql("SELECT id, email FROM user_account WHERE email IS NOT NULL").all()
        normalized = [(uid, email, email.strip().lower() or None) for uid,email in rows]
        addresses = [value for _,_,value in normalized if value]
        if len(addresses) != len(set(addresses)):
            raise RuntimeError("存在重复联系邮箱，请先核对账号归属。迁移不会自动合并账号。")
        for uid, email, value in normalized:
            if value != email:
                connection.execute(text("UPDATE user_account SET email=:value WHERE id=:uid"),
                                   {"uid":uid,"value":value})
        schema = inspect(connection)
        if not any(key["column_names"] == ["email"] for key in schema.get_unique_constraints("user_account")) and not any(
            idx["unique"] and idx["column_names"] == ["email"] for idx in schema.get_indexes("user_account")
        ):
            connection.exec_driver_sql("CREATE UNIQUE INDEX uq_user_account_email ON user_account (email)")


if __name__ == "__main__":
    migrate()
