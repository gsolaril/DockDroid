"""
Vault: one GET, one cached answer, and the order a secret is resolved in.

The failure this guards against is quiet: a key that never resolved looks
exactly like a server that rejects anonymous calls.
"""

import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import ClassVar
from unittest import mock

from src.utils import Secrets, Vault, VaultError


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class FakeVault:
    """
    A KV v2 server that answers every path and records who asked.

    Inputs:
    - DATA: the field map returned inside `data.data`.
    Outputs:
    - `addr`: the loopback URL to hand to `Vault`.
    - `paths`, `headers` and `hits`: what the client actually sent.
    """

    DATA: ClassVar[dict[str, str]] = {"api_key": "key-from-vault", "other": "x"}

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self) -> None:
        """
        Start the server on a free loopback port, in a daemon thread.
        """

        self.hits = 0
        self.paths: list[str] = []
        self.headers: list[dict[str, str]] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            """
            Answer every GET with the same KV v2 envelope.
            """

            #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
            def do_GET(self) -> None:
                """
                Count the call, then return the stored fields.
                """

                outer.hits += 1
                outer.paths.append(self.path)
                outer.headers.append(
                    {k.lower(): v for k, v in self.headers.items()}
                )
                body = json.dumps({"data": {"data": outer.DATA}}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
            def log_message(self, format: str, *args: object) -> None:
                """
                Stay quiet: a test server has nothing to say.
                """

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target = self.server.serve_forever)
        self.thread.daemon = True
        self.thread.start()

    @property
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def addr(self) -> str:
        """
        The URL the client should point at.

        Outputs:
        - `http://127.0.0.1:<port>`, with the port the OS picked.
        """

        host, port = self.server.server_address[:2]
        return f"http://{host}:{port}"

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def close(self) -> None:
        """
        Stop serving and release the socket.
        """

        self.server.shutdown()
        self.server.server_close()


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsTheVaultClient(unittest.TestCase):
    """
    Reading a path, one field, and what a missing field looks like.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def setUp(self) -> None:
        """
        Point a client at a fresh fake mount.
        """

        self.fake = FakeVault()
        self.addCleanup(self.fake.close)
        self.vault = Vault(self.fake.addr, "token-abc")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_path_read_returns_every_field(self) -> None:
        """
        The KV v2 envelope is unwrapped, not returned as it arrived.
        """

        self.assertEqual(self.vault.read("dockdroid/model"), FakeVault.DATA)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_one_field_can_be_read_on_its_own(self) -> None:
        """
        Asking for a field returns the value, not a one-item map.
        """

        self.assertEqual(
            self.vault.read("dockdroid/model", "api_key"), "key-from-vault"
        )

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_missing_field_names_what_the_path_has(self) -> None:
        """
        A typo in a field name says which fields do exist.
        """

        with self.assertRaises(VaultError) as caught:
            self.vault.read("dockdroid/model", "apikey")
        self.assertIn("api_key", str(caught.exception))

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_the_second_read_is_served_from_the_cache(self) -> None:
        """
        One run asks for the key on every step; the mount is read once.
        """

        self.vault.read("dockdroid/model")
        self.vault.read("dockdroid/model")
        self.assertEqual(self.fake.hits, 1)

        self.vault.read("dockdroid/model", refresh = True)
        self.assertEqual(self.fake.hits, 2)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_the_kv_v2_url_carries_the_mount(self) -> None:
        """
        The request goes to `/v1/<mount>/data/<path>`, as KV v2 requires.
        """

        self.vault.read("dockdroid/model")
        self.assertEqual(self.fake.paths, ["/v1/secret/data/dockdroid/model"])

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_the_token_and_namespace_travel_as_headers(self) -> None:
        """
        A namespaced Enterprise mount is addressed with its header.
        """

        vault = Vault(self.fake.addr, "token-abc", namespace = "team-a")
        vault.read("dockdroid/model")
        sent = self.fake.headers[0]
        self.assertEqual(sent.get("x-vault-token"), "token-abc")
        self.assertEqual(sent.get("x-vault-namespace"), "team-a")


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsSecretResolution(unittest.TestCase):
    """
    The shell wins over Vault, and neither present means no key at all.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def setUp(self) -> None:
        """
        Point a client at a fresh fake mount.
        """

        self.fake = FakeVault()
        self.addCleanup(self.fake.close)
        self.vault = Vault(self.fake.addr, "token-abc")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_the_environment_wins_and_vault_is_not_asked(self) -> None:
        """
        An explicit variable for this process is the operator's answer.
        """

        with mock.patch.dict(os.environ, {Secrets.ENV: "key-from-env"}):
            self.assertEqual(Secrets.api_key(self.vault), "key-from-env")
        self.assertEqual(self.fake.hits, 0)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_vault_answers_when_the_environment_is_empty(self) -> None:
        """
        With no variable, the key comes out of the KV path.
        """

        with mock.patch.dict(os.environ, {Secrets.ENV: ""}):
            self.assertEqual(Secrets.api_key(self.vault), "key-from-vault")
        self.assertEqual(self.fake.hits, 1)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_no_source_means_none(self) -> None:
        """
        No variable and no Vault configuration is None, not an error.
        """

        empty = {k: "" for k in (Secrets.ENV, "VAULT_ADDR", "VAULT_TOKEN")}
        with mock.patch.dict(os.environ, empty):
            self.assertIsNone(Secrets.api_key())

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_vault_failure_is_a_warning_not_a_crash(self) -> None:
        """
        A sealed mount leaves the key unresolved rather than ending the run.
        """

        broken = mock.Mock(spec = Vault)
        broken.read.side_effect = VaultError("sealed")
        with mock.patch.dict(os.environ, {Secrets.ENV: ""}):
            self.assertIsNone(Secrets.api_key(broken))


if __name__ == "__main__":
    unittest.main()
