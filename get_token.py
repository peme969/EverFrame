"""Run once on your own computer to let the workflow update your banner.

Opens Google sign-in in your browser and prints a refresh token to save as the
GitHub secret YOUTUBE_REFRESH_TOKEN. Needs only Python, no packages.
"""
import base64
import getpass
import hashlib
import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

SCOPE = "https://www.googleapis.com/auth/youtube"
result = {}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
        if "code" in q or "error" in q:
            result.update(q)
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Done. You can close this tab and go back to the terminal.")

    def log_message(self, *_):
        pass


def main():
    client_id = input("Client ID: ").strip()
    client_secret = getpass.getpass("Client secret (hidden while you paste): ").strip()

    server = HTTPServer(("127.0.0.1", 0), Handler)
    redirect = f"http://127.0.0.1:{server.server_port}"
    state = secrets.token_urlsafe(16)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": client_id, "redirect_uri": redirect, "response_type": "code",
        "scope": SCOPE, "access_type": "offline", "prompt": "consent",
        "state": state, "code_challenge": challenge, "code_challenge_method": "S256"})
    print("\nOpening your browser. If nothing opens, go to:\n" + url)
    webbrowser.open(url)
    while not result:
        server.handle_request()
    if result.get("state") != state or "code" not in result:
        sys.exit(f"Sign-in failed: {result.get('error', 'unexpected response')}")

    form = urllib.parse.urlencode({
        "client_id": client_id, "client_secret": client_secret,
        "code": result["code"], "code_verifier": verifier,
        "redirect_uri": redirect, "grant_type": "authorization_code"}).encode()
    try:
        with urllib.request.urlopen("https://oauth2.googleapis.com/token", form) as r:
            token = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Google refused the request:\n{e.read().decode()}")
    print("\nSave this as the GitHub secret YOUTUBE_REFRESH_TOKEN. Treat it like a password:\n")
    print(token["refresh_token"])


if __name__ == "__main__":
    main()
