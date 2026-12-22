"""Public bookmark icons for Gradio, including the signed-out page."""
from pathlib import Path

from starlette.datastructures import MutableHeaders
from starlette.middleware import Middleware
from starlette.responses import FileResponse
from starlette.routing import Route

ASSETS = Path(__file__).resolve().parent / "assets"
FAVICON = ASSETS / "favicon.png"
LINKS = b"""<link rel="icon" type="image/png" sizes="64x64" href="/favicon.png?v=2">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v=2">
"""


async def icon(request):
    name = "apple-touch-icon.png" if request.url.path.endswith("apple-touch-icon.png") else "favicon.png"
    return FileResponse(ASSETS / name, media_type="image/png")


class BookmarkHead:
    """Gradio normally waits for JavaScript to populate the document head."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] != "/" or scope["method"] != "GET":
            return await self.app(scope, receive, send)

        start = None

        async def with_icons(message):
            nonlocal start
            if message["type"] == "http.response.start" and message["status"] == 200:
                start = message
                return
            if start is not None:
                headers = MutableHeaders(scope=start)
                body = message.get("body", b"")
                if (headers.get("content-type", "").startswith("text/html")
                        and "content-encoding" not in headers and b"</head>" in body):
                    message["body"] = body.replace(b"</head>", LINKS + b"</head>", 1)
                    if "content-length" in headers:
                        headers["content-length"] = str(int(headers["content-length"]) + len(LINKS))
                await send(start)
                start = None
            await send(message)

        await self.app(scope, receive, with_icons)


def app_options(*extra_routes):
    return {
        "routes": [*extra_routes, Route("/favicon.png", icon), Route("/apple-touch-icon.png", icon)],
        "middleware": [Middleware(BookmarkHead)],
    }
