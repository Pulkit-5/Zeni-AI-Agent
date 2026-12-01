import os
import secrets
import time
import urllib.parse

import requests


CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI")

SCOPES = [
    "user-read-playback-state",
    "user-read-currently-playing",
    "user-modify-playback-state",
    "playlist-read-private",
    "playlist-modify-private",
    "playlist-modify-public",
]


TOKEN_URL = "https://accounts.spotify.com/api/token"

REAUTH_MESSAGE = (
    "The Spotify session has expired. "
    "The user needs to click Connect Spotify again."
)


class SpotifyError(Exception):
    """A Spotify problem, worded so it can be passed on to the user."""


def _add_expiry(token):
    token["expires_at"] = time.time() + token.get("expires_in", 3600)
    return token


def get_authorization_url(session_id):
    state = session_id

    params = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": " ".join(SCOPES),
        "state": state,
    }

    url = (
        "https://accounts.spotify.com/authorize?"
        + urllib.parse.urlencode(params)
    )

    return url, state


def exchange_code(code):
    response = requests.post(
        TOKEN_URL,
        data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
        },
        timeout=10,
    )

    if not response.ok:
        print("Spotify token error:", response.status_code)
        print("Spotify response:", response.text)

    response.raise_for_status()

    return _add_expiry(response.json())


def get_access_token(token, force_refresh=False):
    """Return a usable access token, refreshing `token` in place if needed.

    `token` is emptied if Spotify says it can no longer be refreshed.
    """

    if not token:
        raise SpotifyError(REAUTH_MESSAGE)

    # Refresh a minute early so a token can't expire mid-request
    if not force_refresh and time.time() < token.get("expires_at", 0) - 60:
        return token["access_token"]

    if not token.get("refresh_token"):
        token.clear()
        raise SpotifyError(REAUTH_MESSAGE)

    try:
        response = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": token["refresh_token"],
            },
            auth=(CLIENT_ID, CLIENT_SECRET),
            timeout=10,
        )

        # Expired or revoked: retrying will never work
        if (
            response.status_code == 400
            and response.json().get("error") == "invalid_grant"
        ):
            token.clear()
            raise SpotifyError(REAUTH_MESSAGE)

        response.raise_for_status()

        # Keeps the old refresh token if Spotify doesn't send a new one
        token.update(_add_expiry(response.json()))

    except (requests.RequestException, ValueError) as e:
        print("Spotify refresh failed:", e)
        raise SpotifyError(
            "Couldn't refresh the Spotify session. Try again shortly."
        ) from e

    return token["access_token"]