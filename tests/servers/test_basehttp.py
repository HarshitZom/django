from io import BytesIO

from django.core.handlers.wsgi import WSGIRequest
from django.core.servers.basehttp import ServerHandler, WSGIRequestHandler, WSGIServer
from django.test import SimpleTestCase
from django.test.client import RequestFactory
from django.test.utils import captured_stderr


class Stub:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)

    def sendall(self, data):
        self.makefile("wb").write(data)

    def log_request(self, *args, **kwargs):
        """Mock log_request method for testing."""
        pass


class WSGIRequestHandlerTestCase(SimpleTestCase):
    request_factory = RequestFactory()

    def test_log_message(self):
        request = WSGIRequest(self.request_factory.get("/").environ)
        request.makefile = lambda *args, **kwargs: BytesIO()
        handler = WSGIRequestHandler(request, "192.168.0.2", None)
        level_status_codes = {
            "info": [200, 301, 304],
            "warning": [400, 403, 404],
            "error": [500, 503],
        }
        for level, status_codes in level_status_codes.items():
            for status_code in status_codes:
                # The correct level gets the message.
                with self.assertLogs("django.server", level.upper()) as cm:
                    handler.log_message("GET %s %s", "A", str(status_code))
                self.assertIn("GET A %d" % status_code, cm.output[0])
                # Incorrect levels don't have any messages.
                for wrong_level in level_status_codes:
                    if wrong_level != level:
                        with self.assertLogs("django.server", "INFO") as cm:
                            handler.log_message("GET %s %s", "A", str(status_code))
                        self.assertNotEqual(
                            cm.records[0].levelname, wrong_level.upper()
                        )

    def test_https(self):
        request = WSGIRequest(self.request_factory.get("/").environ)
        request.makefile = lambda *args, **kwargs: BytesIO()

        handler = WSGIRequestHandler(request, "192.168.0.2", None)

        with self.assertLogs("django.server", "ERROR") as cm:
            handler.log_message("GET %s %s", "\x16\x03", "4")
        self.assertEqual(
            "You're accessing the development server over HTTPS, "
            "but it only supports HTTP.",
            cm.records[0].getMessage(),
        )

    def test_strips_underscore_headers(self):
        """WSGIRequestHandler ignores headers containing underscores.

        This follows the lead of nginx and Apache 2.4, and is to avoid
        ambiguity between dashes and underscores in mapping to WSGI environ,
        which can have security implications.
        """

        def test_app(environ, start_response):
            """A WSGI app that just reflects its HTTP environ."""
            start_response("200 OK", [])
            http_environ_items = sorted(
                "%s:%s" % (k, v) for k, v in environ.items() if k.startswith("HTTP_")
            )
            yield (",".join(http_environ_items)).encode()

        rfile = BytesIO()
        rfile.write(b"GET / HTTP/1.0\r\n")
        rfile.write(b"Some-Header: good\r\n")
        rfile.write(b"Some_Header: bad\r\n")
        rfile.write(b"Other_Header: bad\r\n")
        rfile.seek(0)

        # WSGIRequestHandler closes the output file; we need to make this a
        # no-op so we can still read its contents.
        class UnclosableBytesIO(BytesIO):
            def close(self):
                pass

        wfile = UnclosableBytesIO()

        def makefile(mode, *a, **kw):
            if mode == "rb":
                return rfile
            elif mode == "wb":
                return wfile

        request = Stub(makefile=makefile)
        server = Stub(base_environ={}, get_app=lambda: test_app)

        # Prevent logging from appearing in test output.
        with self.assertLogs("django.server", "INFO"):
            # instantiating a handler runs the request as side effect
            WSGIRequestHandler(request, "192.168.0.2", server)

        wfile.seek(0)
        body = list(wfile.readlines())[-1]

        self.assertEqual(body, b"HTTP_SOME_HEADER:good")


class ServerHandlerTestCase(SimpleTestCase):
    request_factory = RequestFactory()

    def test_head_request_no_body(self):
        """
        ServerHandler strips response body for HEAD requests per RFC 2616.
        This prevents "Broken pipe" errors when compliant clients terminate
        the connection after receiving headers.
        """

        def test_app(environ, start_response):
            """A WSGI app that returns a response with a body."""
            status = "200 OK"
            response_headers = [("Content-Type", "text/html")]
            start_response(status, response_headers)
            return [b"<html><body>Hello World</body></html>"]

        # Test HEAD request
        rfile = BytesIO()

        # ServerHandler closes the output file; we need to make this a
        # no-op so we can still read its contents.
        class UnclosableBytesIO(BytesIO):
            def close(self):
                pass

        wfile = UnclosableBytesIO()

        environ = self.request_factory.head("/").environ.copy()
        # Ensure REQUEST_METHOD is HEAD
        environ["REQUEST_METHOD"] = "HEAD"
        environ["SERVER_NAME"] = "testserver"
        environ["SERVER_PORT"] = "80"

        handler = ServerHandler(rfile, wfile, BytesIO(), environ)
        # Create a minimal request_handler mock to satisfy cleanup_headers
        handler.request_handler = Stub(server=Stub())
        handler.run(test_app)

        wfile.seek(0)
        response = wfile.read()
        response_str = response.decode("iso-8859-1")

        # Verify headers are present
        self.assertIn("HTTP/1.1 200 OK", response_str)
        self.assertIn("Content-Type: text/html", response_str)

        # Verify body is NOT present (RFC 2616 compliance)
        self.assertNotIn("<html>", response_str)
        self.assertNotIn("Hello World", response_str)

    def test_get_request_with_body(self):
        """
        ServerHandler includes response body for GET requests.
        """

        def test_app(environ, start_response):
            """A WSGI app that returns a response with a body."""
            status = "200 OK"
            response_headers = [("Content-Type", "text/html")]
            start_response(status, response_headers)
            return [b"<html><body>Hello World</body></html>"]

        # Test GET request
        rfile = BytesIO()

        # ServerHandler closes the output file; we need to make this a
        # no-op so we can still read its contents.
        class UnclosableBytesIO(BytesIO):
            def close(self):
                pass

        wfile = UnclosableBytesIO()

        environ = self.request_factory.get("/").environ.copy()
        # Ensure REQUEST_METHOD is GET
        environ["REQUEST_METHOD"] = "GET"
        environ["SERVER_NAME"] = "testserver"
        environ["SERVER_PORT"] = "80"

        handler = ServerHandler(rfile, wfile, BytesIO(), environ)
        # Create a minimal request_handler mock to satisfy cleanup_headers
        handler.request_handler = Stub(server=Stub())
        handler.run(test_app)

        wfile.seek(0)
        response = wfile.read().decode("iso-8859-1")

        # Verify headers are present
        self.assertIn("HTTP/1.1 200 OK", response)
        self.assertIn("Content-Type: text/html", response)

        # Verify body IS present for GET requests
        self.assertIn("<html><body>Hello World</body></html>", response)


class WSGIServerTestCase(SimpleTestCase):
    request_factory = RequestFactory()

    def test_broken_pipe_errors(self):
        """WSGIServer handles broken pipe errors."""
        request = WSGIRequest(self.request_factory.get("/").environ)
        client_address = ("192.168.2.0", 8080)
        msg = f"- Broken pipe from {client_address}"
        tests = [
            BrokenPipeError,
            ConnectionAbortedError,
            ConnectionResetError,
        ]
        for exception in tests:
            with self.subTest(exception=exception):
                try:
                    server = WSGIServer(("localhost", 0), WSGIRequestHandler)
                    try:
                        raise exception()
                    except Exception:
                        with captured_stderr() as err:
                            with self.assertLogs("django.server", "INFO") as cm:
                                server.handle_error(request, client_address)
                        self.assertEqual(err.getvalue(), "")
                        self.assertEqual(cm.records[0].getMessage(), msg)
                finally:
                    server.server_close()
