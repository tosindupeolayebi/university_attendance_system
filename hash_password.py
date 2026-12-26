import sys
import getpass
import bcrypt


def hash_password(plain_password: str) -> str:
    """Return a bcrypt hash (str) for the given plaintext password."""
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, stored_hash: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        stored_hash.encode("utf-8"),
    )


def _interactive():
    print("SIBAS password hasher (bcrypt)")
    print("Enter a password to hash. Leave blank and press Enter to quit.\n")
    while True:
        pwd = getpass.getpass("Password (hidden input): ")
        if pwd == "":
            print("Done.")
            break
        confirm = getpass.getpass("Confirm password: ")
        if pwd != confirm:
            print("  Passwords did not match. Try again.\n")
            continue
        print("  Hash:", hash_password(pwd), "\n")


def main():
    args = sys.argv[1:]
    if args:
        # Hash each password passed on the command line
        for pwd in args:
            print(f"{pwd!r} -> {hash_password(pwd)}")
    else:
        _interactive()


if __name__ == "__main__":
    main()
