"""Local stand-ins for arXiv, Semantic Scholar and a mail server, on real sockets."""

import json
import socketserver
import threading
from collections.abc import Callable
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from server.core.clock import utc_now

FEED = '<feed xmlns="http://www.w3.org/2005/Atom">{}</feed>'
ENTRY = (
    "<entry><id>http://arxiv.org/abs/{id}</id><title>{title}</title>"
    "<summary>First. Second. Third. Fourth.</summary><published>{published}</published>"
    '<author><name>A. Author</name></author><category term="{code}"/></entry>'
)


def _serve(server: socketserver.BaseServer) -> None:
    threading.Thread(target=server.serve_forever, daemon=True).start()


class FakeApis:
    """Answers arXiv queries from `papers` and every citation lookup with 3."""

    def __init__(self) -> None:
        self.papers: list[tuple[str, str, str]] = []  # id, title, category code
        # Return a status to fail an arXiv request with, or None to answer it.
        self.failure: Callable[[int], int | None] = lambda _start: None
        self.before_reply: Callable[[], None] = lambda: None
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        _serve(self._server)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def _feed(self, query: str, start: int, size: int) -> str:
        codes = {part.removeprefix("cat:") for part in query.split(" OR ")}
        matching = [paper for paper in self.papers if paper[2] in codes]
        published = (utc_now() - timedelta(hours=1)).isoformat()
        return FEED.format(
            "".join(
                ENTRY.format(id=id_, title=title, code=code, published=published)
                for id_, title, code in matching[start : start + size]
            )
        )

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        apis = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                url = urlparse(self.path)
                query = parse_qs(url.query)
                start = int(query["start"][0])
                apis.before_reply()
                status = apis.failure(start)
                if status is not None:
                    return self._reply(status, "")
                size = int(query["max_results"][0])
                return self._reply(200, apis._feed(query["search_query"][0], start, size))

            def do_POST(self) -> None:  # the citation batch lookup
                length = int(self.headers["Content-Length"])
                asked = json.loads(self.rfile.read(length))["ids"]
                self._reply(200, json.dumps([{"citationCount": 3} for _ in asked]))

            def _reply(self, status: int, body: str) -> None:
                self.send_response(status)
                self.end_headers()
                self.wfile.write(body.encode())

            def log_message(self, *_args: Any) -> None:
                pass

        return Handler


class MailSink:
    """Just enough SMTP to receive messages."""

    def __init__(self) -> None:
        self.messages: list[str] = []
        sink = self

        class Handler(socketserver.StreamRequestHandler):
            def handle(self) -> None:
                self.wfile.write(b"220 sink\r\n")
                for line in self.rfile:
                    command = line[:4].upper()
                    if command == b"DATA":
                        self.wfile.write(b"354 go\r\n")
                        body = iter(self.rfile.readline, b".\r\n")
                        sink.messages.append(b"".join(body).decode())
                    if command == b"QUIT":
                        self.wfile.write(b"221 bye\r\n")
                        return
                    self.wfile.write(b"250 ok\r\n")

        self._server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        _serve(self._server)

    @property
    def port(self) -> int:
        return int(self._server.server_address[1])

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
