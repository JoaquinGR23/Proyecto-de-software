"""Servicio aislado de verificación de id_token de Google.

No importa Flask ni usa api_error. Lanza excepciones propias para que el
handler las traduzca a respuestas HTTP.
"""

from google.oauth2 import id_token as google_id_token
from google.auth.transport import requests as google_requests
from google.auth.exceptions import TransportError, GoogleAuthError


class TokenGoogleInvalido(Exception):
    """El id_token es inválido, vencido, tiene audiencia incorrecta o falla la validación."""
    pass


class GoogleNoDisponible(Exception):
    """No se pudo contactar a Google para verificar el token."""
    pass


def verificar_id_token(id_token_str: str, client_id: str) -> dict:
    """Valida un id_token de Google y devuelve los claims.

    Args:
        id_token_str: Token JWT recibido del cliente.
        client_id: GOOGLE_CLIENT_ID de la aplicación.

    Returns:
        dict con los claims verificados.

    Raises:
        TokenGoogleInvalido: Token inválido, vencido o audiencia incorrecta.
        GoogleNoDisponible: Error de red o imposibilidad de contactar a Google.
    """
    try:
        # verify_oauth2_token valida firma, emisor, audiencia y vencimiento
        claims = google_id_token.verify_oauth2_token(
            id_token_str,
            google_requests.Request(),
            client_id,
            clock_skew_in_seconds=10,
        )
        return claims
    except TransportError:
        # TransportError es subclase de GoogleAuthError, capturarlo primero
        raise GoogleNoDisponible("No se pudo contactar a Google para verificar el token.")
    except (ValueError, GoogleAuthError):
        raise TokenGoogleInvalido("Token de Google inválido o vencido.")