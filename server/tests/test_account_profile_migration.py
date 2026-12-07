from sqlalchemy import create_engine

from app.account_profile_migration import migrate


def test_migration_preserves_existing_accounts_and_can_be_rerun():
    db = create_engine("sqlite://")
    with db.begin() as connection:
        connection.exec_driver_sql("CREATE TABLE user_account (id VARCHAR(36), username VARCHAR(32))")
        connection.exec_driver_sql("INSERT INTO user_account VALUES ('existing-id', 'existing-user')")

    migrate(db)
    migrate(db)

    with db.connect() as connection:
        account = connection.exec_driver_sql(
            "SELECT id, username, display_name, email, email_verified FROM user_account"
        ).one()
    assert account == ("existing-id", "existing-user", None, None, 0)
