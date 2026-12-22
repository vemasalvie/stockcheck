from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication


class VersionedJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        # Compare against the database on every request, so logout revokes all
        # older tokens and role/status changes take effect immediately.
        if validated_token.get("token_version") != user.token_version:
            raise AuthenticationFailed("This session has ended. Please log in again.")
        return user
