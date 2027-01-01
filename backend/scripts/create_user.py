#!/usr/bin/env python3
"""Create an account, or reset its password with --reset. There is no open sign-up.

  python scripts/create_user.py ravi
  python scripts/create_user.py officer --role admin
"""
import argparse
import getpass
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import get_engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.user import AuthToken, User  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("--role", choices=["user", "admin"], default="user")
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    name = args.username.strip().lower()
    if not re.fullmatch(r"[a-z0-9._-]{3,64}", name):
        print("Use 3-64 letters, digits, dot, underscore or hyphen.", file=sys.stderr)
        return 1
    password = getpass.getpass("Password (10 or more characters): ")
    if not 10 <= len(password) <= 128 or password != getpass.getpass("Repeat password: "):
        print("Passwords must match and be 10-128 characters.", file=sys.stderr)
        return 1
    with Session(get_engine()) as session:
        user = session.scalar(select(User).where(User.username == name))
        if user and not args.reset:
            print("That user exists. Use --reset to change the password.", file=sys.stderr)
            return 1
        if user:
            user.password_hash = hash_password(password)
            session.execute(delete(AuthToken).where(AuthToken.user_id == user.id))
        else:
            session.add(User(username=name, password_hash=hash_password(password), role=args.role))
        session.commit()
    print("Saved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
