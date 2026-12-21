"""Local launcher: initialize private .env, then run Django commands."""
import os
import secrets
import subprocess
import sys
from pathlib import Path

from config.environment import load_environment


def initialize_environment(backend):
    path = backend / ".env"
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print("Existing backend/.env kept unchanged.")
        return
    values = {
        "DJANGO_SECRET_KEY": secrets.token_urlsafe(64),
        "DEBUG": "True", "ALLOW_DEMO_SEED": "1",
        "DEMO_ADMIN_EMAIL": "demo-admin@example.test",
        "DEMO_ADMIN_NAME": "Demo administrator",
        "DEMO_ADMIN_PASSWORD": secrets.token_urlsafe(24),
    }
    # A private course ZIP may carry its demo login only in this README. Public
    # source/Git never includes that file; the signing key is always new.
    submission_readme = backend.parent / "SUBMISSION_README.md"
    if submission_readme.is_file():
        for line in submission_readme.read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and key in {"DEMO_ADMIN_EMAIL", "DEMO_ADMIN_PASSWORD", "DEMO_ADMIN_NAME"}:
                values[key] = value.strip()
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as environment_file:
        environment_file.write("# Private localhost demo configuration. Never commit this file.\n")
        environment_file.write("\n".join(f"{key}={value}" for key, value in values.items()) + "\n")
    print("Created backend/.env with random local credentials. Values were not printed.")


def main():
    backend = Path(__file__).resolve().parent
    if sys.argv[1:] == ["init-env"]:
        initialize_environment(backend)
        return 0
    load_environment(backend / ".env")
    if not os.environ.get("DJANGO_SECRET_KEY"):
        print("Run: python backend/dev.py init-env", file=sys.stderr)
        return 1
    return subprocess.call([sys.executable, str(backend / "manage.py"), *sys.argv[1:]], cwd=backend, env=os.environ.copy())


if __name__ == "__main__":
    raise SystemExit(main())
