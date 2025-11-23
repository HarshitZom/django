import threading
from unittest import mock

from django.db import DEFAULT_DB_ALIAS, connections
from django.test import LiveServerTestCase, TransactionTestCase
from django.test.testcases import LiveServerThread


# Use TransactionTestCase instead of TestCase to run outside of a transaction,
# otherwise closing the connection would implicitly rollback and not set the
# connection to None.
class LiveServerThreadTest(TransactionTestCase):

    available_apps = []

    def run_live_server_thread(self, connections_override=None):
        thread = LiveServerTestCase._create_server_thread(connections_override)
        thread.daemon = True
        thread.start()
        thread.is_ready.wait()
        thread.terminate()

    def test_closes_connections(self):
        conn = connections[DEFAULT_DB_ALIAS]
        # Pass a connection to the thread to check they are being closed.
        connections_override = {DEFAULT_DB_ALIAS: conn}
        # Open a connection to the database.
        conn.connect()
        conn.inc_thread_sharing()
        try:
            self.assertIsNotNone(conn.connection)
            self.run_live_server_thread(connections_override)
            self.assertIsNone(conn.connection)
        finally:
            conn.dec_thread_sharing()

    def test_server_class(self):
        class FakeServer:
            def __init__(*args, **kwargs):
                pass

        class MyServerThread(LiveServerThread):
            server_class = FakeServer

        class MyServerTestCase(LiveServerTestCase):
            server_thread_class = MyServerThread

        thread = MyServerTestCase._create_server_thread(None)
        server = thread._create_server()
        self.assertIs(type(server), FakeServer)

    def test_threaded_server_closes_connections_after_each_thread(self):
        """
        Test that ThreadedWSGIServer closes database connections after
        each thread finishes handling a request to prevent the
        "database is being accessed by other users" error.
        """
        from django.core.servers.basehttp import ThreadedWSGIServer

        # Track whether connections.close_all() is called
        close_all_called = threading.Event()

        original_close_all = connections.close_all

        def mock_close_all():
            close_all_called.set()
            return original_close_all()

        with mock.patch.object(connections, 'close_all', side_effect=mock_close_all):
            # Create a simple WSGI app that does nothing
            def simple_app(environ, start_response):
                status = '200 OK'
                response_headers = [('Content-type', 'text/plain')]
                start_response(status, response_headers)
                return [b'OK']

            # Create a ThreadedWSGIServer instance
            server = ThreadedWSGIServer(('127.0.0.1', 0), None)
            server.set_app(simple_app)

            # Simulate processing a request in a thread
            # We need to create a mock request and client address
            class MockRequest:
                def makefile(self, *args, **kwargs):
                    import io
                    return io.BytesIO(b'GET / HTTP/1.1\r\nHost: localhost\r\n\r\n')

                def sendall(self, data):
                    pass

                def close(self):
                    pass

            mock_request = MockRequest()
            mock_client_address = ('127.0.0.1', 12345)

            # Process request in a thread (this simulates what ThreadingMixIn does)
            thread = threading.Thread(
                target=server.process_request_thread,
                args=(mock_request, mock_client_address)
            )
            thread.start()
            thread.join(timeout=2)

            # Verify that close_all() was called after the thread finished
            self.assertTrue(
                close_all_called.is_set(),
                "connections.close_all() should be called after each thread finishes"
            )
