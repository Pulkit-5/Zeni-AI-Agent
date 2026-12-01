import requests
from agno.tools import Toolkit

from spotify_auth import SpotifyError, get_access_token

API_URL = "https://api.spotify.com/v1"


def _describe_error(response, path):

    try:
        message = response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = response.reason

    status = response.status_code
    player = path.startswith("/me/player")

    if status == 401:
        return (
            "Spotify rejected the login. "
            "The user needs to disconnect and connect again."
        )

    if status == 403:
        hint = " Playback control requires Spotify Premium." if player else ""
        return f"Spotify refused the request: {message}.{hint}"

    if status == 404:
        hint = " Check that Spotify is open on a device." if player else ""
        return f"Spotify couldn't find that: {message}.{hint}"

    if status == 429:
        wait = response.headers.get("Retry-After", "a few")
        return f"Spotify rate limit reached. Try again in {wait} seconds."

    return f"Spotify error {status}: {message}"


class SpotifyTools(Toolkit):

    def __init__(self, token):
        self.token = token

        super().__init__(
            name="spotify",
            tools=[
                self.search_track,
                self.search_album,
                self.search_artist,

                self.play_track,
                self.pause_playback,
                self.resume_playback,
                self.next_track,
                self.previous_track,

                self.set_volume,
                self.set_shuffle,
                self.set_repeat,

                self.get_currently_playing,
                self.get_playback_state,

                self.add_to_queue,
                self.get_queue,

                self.get_my_playlists,
                self.create_playlist,
                self.add_to_playlist,
                self.remove_from_playlist,
                self.update_playlist,
            ],
        )

    # =========================
    # REQUESTS
    # =========================

    def _request(self, method: str, path: str, **kwargs):
        """Call the Spotify API. Raises SpotifyError on any failure."""

        # A second attempt happens only after a 401, with a fresh token.
        # Nothing else is retried, so actions are never repeated.
        for force_refresh in (False, True):

            access_token = get_access_token(self.token, force_refresh)

            try:
                response = requests.request(
                    method,
                    API_URL + path,
                    headers={"Authorization": f"Bearer {access_token}"},
                    timeout=10,
                    **kwargs,
                )
            except requests.Timeout as e:
                raise SpotifyError(
                    "Spotify took too long to respond. "
                    "The action may or may not have happened."
                ) from e
            except requests.RequestException as e:
                raise SpotifyError("Couldn't reach Spotify.") from e

            if response.status_code != 401:
                break

        if not response.ok:
            raise SpotifyError(_describe_error(response, path))

        return response

    # =========================
    # SEARCH
    # =========================

    def search_track(self, query: str) -> str:
        """Search Spotify for a track."""

        response = self._request(
            "GET",
            "/search",
            params={
                "q": query,
                "type": "track",
                "limit": 5,
            },
        )

        tracks = response.json()["tracks"]["items"]

        if not tracks:
            return "No tracks found."

        return "\n".join(
            f"{i + 1}. {track['name']} - "
            f"{track['artists'][0]['name']} | {track['uri']}"
            for i, track in enumerate(tracks)
        )

    def search_album(self, query: str) -> str:
        """Search Spotify for an album."""

        response = self._request(
            "GET",
            "/search",
            params={
                "q": query,
                "type": "album",
                "limit": 5,
            },
        )

        albums = response.json()["albums"]["items"]

        if not albums:
            return "No albums found."

        return "\n".join(
            f"{i + 1}. {album['name']} - "
            f"{album['artists'][0]['name']} | {album['uri']}"
            for i, album in enumerate(albums)
        )

    def search_artist(self, query: str) -> str:
        """Search Spotify for an artist."""

        response = self._request(
            "GET",
            "/search",
            params={
                "q": query,
                "type": "artist",
                "limit": 5,
            },
        )

        artists = response.json()["artists"]["items"]

        if not artists:
            return "No artists found."

        return "\n".join(
            f"{i + 1}. {artist['name']} | {artist['uri']}"
            for i, artist in enumerate(artists)
        )

    # =========================
    # PLAYBACK
    # =========================

    def _get_active_device(self):

        response = self._request(
            "GET",
            "/me/player/devices",
        )

        devices = response.json()["devices"]

        if not devices:
            return None

        active_device = next(
            (
                device
                for device in devices
                if device["is_active"]
            ),
            devices[0],
        )

        return active_device

    def play_track(self, track_uri: str) -> str:
        """Play a Spotify track."""

        active_device = self._get_active_device()

        if not active_device:
            return (
                "No active Spotify devices found. "
                "Open Spotify on a device first."
            )

        response = self._request(
            "PUT",
            "/me/player/play",
            params={
                "device_id": active_device["id"]
            },
            json={
                "uris": [track_uri]
            },
        )

        return f"Playing on {active_device['name']}."

    def pause_playback(self) -> str:
        """Pause Spotify playback."""

        active_device = self._get_active_device()

        if not active_device:
            return "No active Spotify device found."

        response = self._request(
            "PUT",
            "/me/player/pause",
            params={
                "device_id": active_device["id"]
            },
        )

        return "Playback paused."

    def resume_playback(self) -> str:
        """Resume Spotify playback."""

        active_device = self._get_active_device()

        if not active_device:
            return "No active Spotify device found."

        response = self._request(
            "PUT",
            "/me/player/play",
            params={
                "device_id": active_device["id"]
            },
        )

        return "Playback resumed."

    def next_track(self) -> str:
        """Skip to the next Spotify track."""

        active_device = self._get_active_device()

        if not active_device:
            return "No active Spotify device found."

        response = self._request(
            "POST",
            "/me/player/next",
            params={
                "device_id": active_device["id"]
            },
        )

        return "Skipped to the next track."

    def previous_track(self) -> str:
        """Go to the previous Spotify track."""

        active_device = self._get_active_device()

        if not active_device:
            return "No active Spotify device found."

        response = self._request(
            "POST",
            "/me/player/previous",
            params={
                "device_id": active_device["id"]
            },
        )

        return "Skipped to the previous track."

    # =========================
    # VOLUME
    # =========================

    def set_volume(self, volume: int) -> str:
        """Set Spotify volume from 0 to 100."""

        volume = max(0, min(100, volume))

        active_device = self._get_active_device()

        if not active_device:
            return "No active Spotify device found."

        response = self._request(
            "PUT",
            "/me/player/volume",
            params={
                "volume_percent": volume,
                "device_id": active_device["id"],
            },
        )

        return f"Volume set to {volume}%."

    # =========================
    # SHUFFLE / REPEAT
    # =========================

    def set_shuffle(self, enabled: bool) -> str:
        """Turn Spotify shuffle on or off."""

        active_device = self._get_active_device()

        if not active_device:
            return "No active Spotify device found."

        response = self._request(
            "PUT",
            "/me/player/shuffle",
            params={
                "state": str(enabled).lower(),
                "device_id": active_device["id"],
            },
        )

        if enabled:
            return "Shuffle enabled."

        return "Shuffle disabled."

    def set_repeat(self, mode: str) -> str:
        """Set Spotify repeat mode: off, track, or context."""

        mode = mode.lower()

        if mode not in ["off", "track", "context"]:
            return (
                "Invalid repeat mode. "
                "Use off, track, or context."
            )

        active_device = self._get_active_device()

        if not active_device:
            return "No active Spotify device found."

        response = self._request(
            "PUT",
            "/me/player/repeat",
            params={
                "state": mode,
                "device_id": active_device["id"],
            },
        )

        return f"Repeat mode set to {mode}."

    # =========================
    # CURRENT PLAYBACK
    # =========================

    def get_currently_playing(self) -> str:
        """Get the currently playing Spotify track."""

        response = self._request(
            "GET",
            "/me/player/currently-playing",
        )

        if response.status_code == 204:
            return "Nothing is currently playing."

        data = response.json()

        track = data.get("item")

        if not track:
            return "Nothing is currently playing."

        artists = ", ".join(
            artist["name"]
            for artist in track["artists"]
        )

        status = (
            "Playing"
            if data.get("is_playing")
            else "Paused"
        )

        return (
            f"{status}: {track['name']} - {artists}"
        )

    def get_playback_state(self) -> str:
        """Get Spotify playback state."""

        response = self._request(
            "GET",
            "/me/player",
        )

        if response.status_code == 204:
            return "No Spotify playback state available."

        data = response.json()

        track = data.get("item")
        device = data.get("device")

        if not track:
            return "Nothing is currently playing."

        artists = ", ".join(
            artist["name"]
            for artist in track["artists"]
        )

        status = (
            "Playing"
            if data.get("is_playing")
            else "Paused"
        )

        return (
            f"Track: {track['name']}\n"
            f"Artist: {artists}\n"
            f"Status: {status}\n"
            f"Device: {device['name'] if device else 'Unknown'}\n"
            f"Volume: "
            f"{device['volume_percent'] if device else 'Unknown'}%\n"
            f"Shuffle: {data.get('shuffle_state')}\n"
            f"Repeat: {data.get('repeat_state')}"
        )

    # =========================
    # QUEUE
    # =========================

    def add_to_queue(self, track_uri: str) -> str:
        """Add a Spotify track to the queue."""

        response = self._request(
            "POST",
            "/me/player/queue",
            params={
                "uri": track_uri
            },
        )

        return "Track added to the queue."

    def get_queue(self) -> str:
        """Get the current Spotify queue."""

        response = self._request(
            "GET",
            "/me/player/queue",
        )

        queue = response.json().get("queue", [])

        if not queue:
            return "The Spotify queue is empty."

        result = []

        for i, track in enumerate(queue, 1):

            artists = ", ".join(
                artist["name"]
                for artist in track["artists"]
            )

            result.append(
                f"{i}. {track['name']} - {artists}"
            )

        return "\n".join(result)

    # =========================
    # PLAYLISTS
    # =========================

    def get_my_playlists(self) -> str:
        """Get the user's Spotify playlists."""

        response = self._request(
            "GET",
            "/me/playlists",
            params={
                "limit": 20
            },
        )

        playlists = response.json()["items"]

        if not playlists:
            return "No playlists found."

        return "\n".join(
            f"{i + 1}. {playlist['name']} | "
            f"{playlist['id']}"
            for i, playlist in enumerate(playlists)
        )

    def create_playlist(
        self,
        name: str,
        description: str = "",
        public: bool = False,
    ) -> str:
        """Create a Spotify playlist."""

        user_response = self._request(
            "GET",
            "/me",
        )

        user_id = user_response.json()["id"]

        response = self._request(
            "POST",
            f"/users/{user_id}/playlists",
            json={
                "name": name,
                "description": description,
                "public": public,
            },
        )

        playlist = response.json()

        return (
            f"Playlist '{playlist['name']}' created.\n"
            f"Playlist ID: {playlist['id']}"
        )

    def add_to_playlist(
        self,
        playlist_id: str,
        track_uri: str,
    ) -> str:
        """Add a track to a Spotify playlist."""

        response = self._request(
            "POST",
            f"/playlists/"
            f"{playlist_id}/items",
            json={
                "uris": [track_uri]
            },
        )

        return "Track added to playlist."

    def remove_from_playlist(
        self,
        playlist_id: str,
        track_uri: str,
    ) -> str:
        """Remove a track from a Spotify playlist."""

        response = self._request(
            "DELETE",
            f"/playlists/"
            f"{playlist_id}/items",
            json={
                "items": [
                    {
                        "uri": track_uri
                    }
                ]
            },
        )

        return "Track removed from playlist."

    def update_playlist(
        self,
        playlist_id: str,
        name: str = None,
        description: str = None,
        public: bool = None,
    ) -> str:
        """Update Spotify playlist details."""

        data = {}

        if name is not None:
            data["name"] = name

        if description is not None:
            data["description"] = description

        if public is not None:
            data["public"] = public

        if not data:
            return "No playlist changes provided."

        response = self._request(
            "PUT",
            f"/playlists/"
            f"{playlist_id}",
            json=data,
        )

        return "Playlist updated successfully."