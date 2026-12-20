"""Zero-dependency stdio JSON-RPC 2.0 Language Server (xirang-lsp)."""
from __future__ import annotations

import json
import sys
from typing import Any


def handle_rpc(msg: dict[str, Any], catalog: dict[str, str] | None = None) -> dict[str, Any] | None:
    method = msg.get("method", "")
    req_id = msg.get("id")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "capabilities": {
                    "textDocumentSync": 1,
                    "completionProvider": {"triggerCharacters": [":", " "]},
                    "hoverProvider": True,
                }
            },
        }
    if method == "textDocument/completion":
        cat = catalog or {"uart": "L4 UART controller", "gpio": "L4 GPIO controller", "xrabi": "L1 ABI"}
        items = [{"label": k, "detail": v} for k, v in sorted(cat.items())]
        return {"jsonrpc": "2.0", "id": req_id, "result": items}
    if method == "textDocument/hover":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"contents": {"kind": "markdown", "value": "OpenXiRang v0.5.1 PriceABI & sched.sigma ready"}},
        }
    if method == "shutdown":
        return {"jsonrpc": "2.0", "id": req_id, "result": None}
    return None


def main() -> int:
    buf = sys.stdin.buffer
    while True:
        hdr = b""
        while b"\r\n\r\n" not in hdr:
            ch = buf.read(1)
            if not ch:
                return 0
            hdr += ch
        length = 0
        for line in hdr.decode("ascii", "ignore").splitlines():
            if line.lower().startswith("content-length:"):
                length = int(line.split(":", 1)[1].strip())
        body = buf.read(length)
        req = json.loads(body.decode("utf-8"))
        if req.get("method") == "exit":
            return 0
        rsp = handle_rpc(req)
        if rsp is not None:
            raw = json.dumps(rsp).encode("utf-8")
            sys.stdout.buffer.write(f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii") + raw)
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    raise SystemExit(main())
