import os
import sys
from typing import Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

# Config
VIDEO_PATH = "/workspace/gorilla_jump.mp4"
TITLE = "Gorilla Jump Animation"
DESCRIPTION = (
    "A short stylized cartoon animation of a gorilla jumping, generated via Python "
    "(Pillow + imageio)."
)
TAGS = ["gorilla", "animation", "cartoon", "python", "imageio", "pillow"]
PRIVACY_STATUS = "unlisted"  # "private", "public", or "unlisted"
CHUNK_SIZE = 8 * 1024 * 1024  # 8MB

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
TOKEN_CACHE_PATH = "/workspace/youtube_token.json"
CLIENT_SECRET_PATH = "/workspace/client_secret.json"  # optional fallback if env vars not set


def get_credentials() -> Credentials:
    """Obtain Google OAuth credentials for YouTube upload.

    Preferred: read YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN from env
    and refresh non-interactively.

    Fallback: use installed-app flow with client_secret.json (requires one-time console interaction).
    """
    client_id = os.getenv("YOUTUBE_CLIENT_ID")
    client_secret = os.getenv("YOUTUBE_CLIENT_SECRET")
    refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN")

    if client_id and client_secret and refresh_token:
        creds = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret,
            scopes=SCOPES,
        )
        # Refresh access token now
        request = Request()
        creds.refresh(request)
        return creds

    # Fallback to installed-app flow (console). This requires google-auth-oauthlib.
    # We import lazily so environments without oauthlib for non-interactive case still work.
    from google_auth_oauthlib.flow import InstalledAppFlow

    if os.path.exists(TOKEN_CACHE_PATH):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_CACHE_PATH, SCOPES)
            if creds and creds.valid:
                return creds
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
                return creds
        except Exception:
            pass

    if not os.path.exists(CLIENT_SECRET_PATH):
        raise RuntimeError(
            "Missing OAuth credentials. Provide env vars YOUTUBE_CLIENT_ID, "
            "YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN for non-interactive upload, "
            "or place client_secret.json at /workspace/client_secret.json to run the console flow."
        )

    flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_PATH, SCOPES)
    # Console flow (prints a URL and asks for code). One-time.
    creds = flow.run_console()

    # Cache for future runs
    with open(TOKEN_CACHE_PATH, "w") as f:
        f.write(creds.to_json())

    return creds


def upload_video(youtube, video_path: str, title: str, description: str, tags: list, privacy_status: str) -> Optional[str]:
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "24",  # Entertainment
        },
        "status": {
            "privacyStatus": privacy_status,
        },
    }

    media = MediaFileUpload(video_path, chunksize=CHUNK_SIZE, resumable=True, mimetype="video/mp4")

    request = youtube.videos().insert(part=",".join(body.keys()), body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%", flush=True)

    video_id = response.get("id")
    return video_id


def main():
    try:
        creds = get_credentials()
        youtube = build("youtube", "v3", credentials=creds)

        video_id = upload_video(
            youtube,
            VIDEO_PATH,
            TITLE,
            DESCRIPTION,
            TAGS,
            PRIVACY_STATUS,
        )
        if video_id:
            print(f"Uploaded successfully. Video ID: {video_id}")
            print(f"Watch: https://youtu.be/{video_id}")
        else:
            print("Upload finished but did not receive a video ID.")
    except HttpError as e:
        print(f"YouTube API error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()