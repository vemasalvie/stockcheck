from django.contrib.auth.hashers import BCryptSHA256PasswordHasher


class FastBCryptSHA256PasswordHasher(BCryptSHA256PasswordHasher):
    """Reduce work factor only inside the test suite; still exercise bcrypt."""

    rounds = 4
