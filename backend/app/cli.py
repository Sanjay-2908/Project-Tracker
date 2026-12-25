"""Create the first administrator:  python -m app.cli create-admin you@company.com "Your Name" """
import getpass
import sys

from . import auth, schemas
from .db import SessionLocal
from .models import User


def main() -> None:
    if len(sys.argv) != 4 or sys.argv[1] != "create-admin":
        sys.exit(__doc__)
    password = getpass.getpass("Password (10+ characters): ")
    data = schemas.UserIn(email=sys.argv[2], name=sys.argv[3], password=password, account_type="admin")
    with SessionLocal() as db:
        if db.query(User).filter_by(email=data.email).first():
            sys.exit("That email already has an account")
        db.add(User(email=data.email, name=data.name, account_type="admin",
                    password_hash=auth.hasher.hash(password)))
        db.commit()
    print("Administrator created")


if __name__ == "__main__":
    main()
