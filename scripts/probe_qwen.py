"""A manual call against the self-hosted model: no phone, no harness.

    python -m scripts.probe_qwen
    python -m scripts.probe_qwen -p "Write a Python one-liner that reverses a string."
    python -m scripts.probe_qwen -u http://gpu.lan:8000/v1 -m qwen3-27b

It sits outside `tests/` on purpose: unittest discovery must never import
something that needs a GPU, a socket and a key. Run it by hand, read it by eye.

The key comes from `Secrets`: `DOCKDROID_API_KEY` wins, then Vault through
`VAULT_ADDR` and `VAULT_TOKEN`. The value is never printed, only its source.
"""

from __future__ import annotations

import argparse
import time

from src.brains import QwenBrain, QwenError
from src.utils import Config, Secrets


#▄▄▄▄▄▄▄▄▄▄▄
class Probe:
    """
    One prompt in, one answer out, with the latency the GPU actually took.

    Outputs:
    - `main()`: 0 when the model answered, 2 when it could not be reached.
    Intent:
    - the smallest check that the endpoint, the key and the model name agree,
      before a ten-task run pays for the discovery.
    """

    PROMPT = "Write a Python one-liner that reverses a string. Code only."

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def main(cls, argv: list[str] | None = None) -> int:
        """
        Parse the flags, call the model once, print what came back.

        Inputs:
        - argv: the arguments to parse, or None for the real command line.
        Outputs:
        - the process exit code: 0 for a reply, 2 for a failed call.
        """

        parser = argparse.ArgumentParser(prog = "probe_qwen")
        parser.add_argument("-p", "--prompt", default = cls.PROMPT)
        parser.add_argument("-u", "--url", default = Config().QWEN_BASE_URL)
        parser.add_argument("-m", "--model", default = Config().QWEN_MODEL)
        args = parser.parse_args(argv)

        key = Secrets.api_key()
        print(f"endpoint: {args.url}")
        print(f"model:    {args.model}")
        print(f"key:      {'resolved' if (key) else 'none, server must allow it'}")

        brain = QwenBrain(base_url = args.url, model = args.model, api_key = key)
        t0 = time.perf_counter()
        try:
            text, usage = brain.complete(args.prompt)
        except QwenError as exc:
            print(f"FAILED after {time.perf_counter() - t0:.1f}s: {exc}")
            return 2

        elapsed = time.perf_counter() - t0
        print(f"\n{text.strip()}\n")
        print(
            f"seconds: {elapsed:.1f} | tokens: "
            f"{usage['prompt_tokens']} + {usage['completion_tokens']}"
        )

        return 0


if __name__ == "__main__":
    raise SystemExit(Probe.main())
