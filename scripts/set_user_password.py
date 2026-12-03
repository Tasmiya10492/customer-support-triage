"""Set or reset a support user's password interactively."""

import getpass

import psycopg

from app.auth import DATABASE_URL, USER_IDS, hash_password


def main():
    user_id = input(f"User ID ({', '.join(USER_IDS)}): ").strip().upper()

    if user_id not in USER_IDS:
        raise SystemExit("Unknown support user.")

    password = getpass.getpass("New password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")

    if len(password) < 12:
        raise SystemExit("Password must contain at least 12 characters.")

    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    password_hash = hash_password(password)

    with psycopg.connect(DATABASE_URL) as conn:
        result = conn.execute(
            """
            UPDATE users
            SET password_hash = %s
            WHERE user_id = %s AND active = TRUE
            RETURNING user_id;
            """,
            (password_hash, user_id),
        ).fetchone()

    if not result:
        raise SystemExit("Active user not found.")

    print(f"Password configured for {user_id}.")


if __name__ == "__main__":
    main()
