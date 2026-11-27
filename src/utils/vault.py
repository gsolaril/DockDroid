"""Hashicorp Vault: the one place a secret is allowed to live.

The harness needs exactly one secret, the key its model server expects. A key
pasted into `.env` works on a laptop and fails the moment the run moves to a
machine someone else can read. Vault KV v2 is the answer here, so this module
is the only part of the tree that knows Vault's HTTP shape.

Both classes speak plain `urllib`: reading one path is a GET with a token
header, and a client library would be a dependency bought for two calls.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .logger import Log


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class VaultError(RuntimeError):
    """
    A Vault call that never produced data.

    Inputs:
    - message: what went wrong, worded so it can be logged as it is.
    Intent:
    - reading a secret fails loudly at the call site; the caller decides
      whether a missing key is fatal or a warning.
    """


#▄▄▄▄▄▄▄▄▄▄▄
class Vault:
    """
    A read-only view of one KV v2 mount.

    Inputs:
    - addr: the server's base URL, e.g. https://vault.example:8200.
    - token: the token whose policy allows reading the mount.
    - mount: the KV v2 mount name, `secret` by default.
    - namespace: an Enterprise namespace, or None for the default.
    - timeout: seconds before one read is abandoned.
    Outputs:
    - `read()`: a whole path's fields, or one field of it.
    Intent:
    - one GET per path, cached for the process, because a run asks for the
      same key on every step and the mount does not change mid-run.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(
        self,
        addr: str,
        token: str,
        mount: str = "secret",
        namespace: str | None = None,
        timeout: float = 10.0,
    ) -> None:
        """
        Remember where the server is and how to authenticate to it.

        Inputs:
        - addr: the base URL, with or without a trailing slash.
        - token: the token sent in `X-Vault-Token`.
        - mount: the KV v2 mount name.
        - namespace: the namespace header value, or None.
        - timeout: seconds per request.
        """

        self.addr = addr.rstrip("/")
        self.token = token
        self.mount = mount
        self.namespace = namespace
        self.timeout = timeout
        self._cache: dict[str, dict[str, object]] = {}

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def from_env(cls) -> Vault | None:
        """
        Build a client from the variables the Vault CLI already sets.

        Outputs:
        - the client, or None when `VAULT_ADDR` or `VAULT_TOKEN` is empty.
        Intent:
        - a machine without Vault runs the offline suite unchanged, so a
          missing configuration is a disabled feature, not an error.
        """

        addr = os.getenv("VAULT_ADDR", "").strip()
        token = os.getenv("VAULT_TOKEN", "").strip()
        if not (addr) or not (token):
            Log.debug("[vault] VAULT_ADDR/VAULT_TOKEN not set; Vault disabled")
            return None

        return cls(
            addr = addr,
            token = token,
            mount = os.getenv("VAULT_KV_MOUNT", "secret"),
            namespace = os.getenv("VAULT_NAMESPACE") or None,
        )

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def read(
        self, path: str, key: str | None = None, refresh: bool = False
    ) -> object:
        """
        Read one KV v2 path, or one field of it.

        Inputs:
        - path: the path inside the mount, e.g. `dockdroid/model`.
        - key: the field to return, or None for every field.
        - refresh: skip the cache and ask the server again.
        Outputs:
        - the field's value, or the whole field map.
        Intent:
        - the rotation case is `refresh = True`; everything else is one GET.
        """

        if (refresh) or (path not in self._cache):
            self._cache[path] = self._fetch(path)

        data = self._cache[path]
        if key is None:
            return data

        if key not in data:
            raise VaultError(
                f"{path} has no field {key!r}; it has {sorted(data)}"
            )

        return data[key]

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _fetch(self, path: str) -> dict[str, object]:
        """
        GET one path and unwrap the KV v2 envelope.

        Inputs:
        - path: the path inside the mount.
        Outputs:
        - the `data.data` map, which is where KV v2 hides the fields.
        Intent:
        - the envelope is the one thing everybody gets wrong once, so it is
          unwrapped and validated in a single place.
        """

        url = f"{self.addr}/v1/{self.mount}/data/{path.strip('/')}"
        request = urllib.request.Request(url, method = "GET")
        request.add_header("X-Vault-Token", self.token)
        if self.namespace:
            request.add_header("X-Vault-Namespace", self.namespace)

        try:
            with urllib.request.urlopen(request, timeout = self.timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:200]
            raise VaultError(f"GET {url} -> {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise VaultError(f"GET {url} failed: {exc.reason}") from exc
        except ValueError as exc:
            raise VaultError(f"GET {url} returned no JSON") from exc

        data = (payload.get("data") or {}).get("data")
        if not isinstance(data, dict):
            raise VaultError(f"{path} is not a KV v2 path; read the mount first")

        # Names and count only: the values are the secret.
        Log.debug(f"[vault] read {path} ({len(data)} field(s))")
        return data


#███████████████████████████████████████████████████████████████████████████████████████████████
#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀


#▄▄▄▄▄▄▄▄▄▄▄▄▄
class Secrets:
    """
    Where the model key comes from, in the order the shell wins.

    Inputs:
    - ENV: the variable checked first, so one run can override the machine.
    - PATH: the Vault path read when that variable is empty.
    - FIELD: the field inside that path.
    Outputs:
    - `api_key()`: the key, or None when neither source has one.
    Intent:
    - the environment wins because it is the operator's explicit choice for
      this process; Vault is the default the machine carries between runs.
    """

    ENV = "DOCKDROID_API_KEY"
    PATH = os.getenv("DOCKDROID_VAULT_PATH", "dockdroid/model")
    FIELD = "api_key"

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def api_key(cls, vault: Vault | None = None) -> str | None:
        """
        Resolve the key the model server expects, without printing it.

        Inputs:
        - vault: a client to use, or None to build one from the environment.
        Outputs:
        - the key, or None when the variable is empty and Vault is unusable.
        Intent:
        - both failures are ordinary here: a local vLLM started without
          `--api-key` needs no key at all, so neither path may raise.
        """

        value = os.getenv(cls.ENV, "").strip()
        if value:
            Log.debug(f"[secrets] {cls.ENV} read from the environment")
            return value

        if vault is None:
            vault = Vault.from_env()
        if vault is None:
            return None

        try:
            resolved = vault.read(cls.PATH, cls.FIELD)
        except VaultError as exc:
            Log.warning(f"[secrets] Vault: {exc}")
            return None

        Log.debug(f"[secrets] {cls.ENV} read from Vault {cls.PATH}")
        return str(resolved)
