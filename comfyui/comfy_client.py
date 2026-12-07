"""Minimal ComfyUI API client (standard library only).

Talks to a running ComfyUI server: queue an API-format workflow, wait for it,
upload input images/videos and download the outputs.

Nodes are found by their title (the name you give a node in the ComfyUI
interface, saved as ``_meta.title`` in the API export), so the scripts keep
working when node ids change after you edit a workflow.
"""

from __future__ import annotations

import copy
import json
import mimetypes
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

DEFAULT_SERVER = "http://127.0.0.1:8188"
VIDEO_EXTS = {".mp4", ".webm", ".mov", ".mkv", ".gif", ".webp"}


class ComfyError(RuntimeError):
    pass


# ---------------------------------------------------------------- workflows

def load_workflow(path: str | Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if "nodes" in data and "links" in data:
        raise ComfyError(
            f"{path} is a UI workflow, not an API workflow. "
            "In ComfyUI use Workflow > Export (API) and save that file instead."
        )
    return data


def nodes_by_title(workflow: dict, title: str) -> list[str]:
    return [nid for nid, node in workflow.items()
            if node.get("_meta", {}).get("title") == title]


def set_input(workflow: dict, title: str, names: list[str], value) -> bool:
    """Set the first matching input on every node with this title.

    Inputs wired to another node (a ``[node_id, slot]`` list) are never
    overwritten. Returns True if at least one node was changed.
    """
    changed = False
    for nid in nodes_by_title(workflow, title):
        inputs = workflow[nid].setdefault("inputs", {})
        for name in names:
            if name in inputs and not isinstance(inputs[name], list):
                inputs[name] = value
                changed = True
                break
    return changed


def clone(workflow: dict) -> dict:
    return copy.deepcopy(workflow)


# ------------------------------------------------------------------- client

class ComfyClient:
    def __init__(self, server: str = DEFAULT_SERVER, timeout: float = 30):
        self.server = server.rstrip("/")
        self.timeout = timeout
        self.client_id = str(uuid.uuid4())

    # low-level ----------------------------------------------------------
    def _request(self, path: str, data: bytes | None = None,
                 headers: dict | None = None) -> bytes:
        req = urllib.request.Request(self.server + path, data=data,
                                     headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            raise ComfyError(f"{path} -> HTTP {e.code}: {_explain(body)}") from None
        except urllib.error.URLError as e:
            raise ComfyError(
                f"Cannot reach ComfyUI at {self.server} ({e.reason}). "
                "Is ComfyUI running?"
            ) from None

    def _json(self, path: str, payload: dict | None = None):
        data = headers = None
        if payload is not None:
            data = json.dumps(payload).encode()
            headers = {"Content-Type": "application/json"}
        return json.loads(self._request(path, data, headers))

    # api ----------------------------------------------------------------
    def queue(self, workflow: dict) -> str:
        res = self._json("/prompt", {"prompt": workflow, "client_id": self.client_id})
        if res.get("node_errors"):
            raise ComfyError(f"Workflow rejected: {_explain(json.dumps(res))}")
        return res["prompt_id"]

    def wait(self, prompt_id: str, poll: float = 2, timeout: float = 3 * 3600,
             on_tick=None) -> dict:
        start = time.time()
        while True:
            hist = self._json(f"/history/{prompt_id}")
            if prompt_id in hist:
                entry = hist[prompt_id]
                status = entry.get("status", {})
                if status.get("status_str") == "error":
                    raise ComfyError(f"Generation failed: {_status_error(status)}")
                return entry.get("outputs", {})
            if time.time() - start > timeout:
                raise ComfyError(f"Timed out waiting for {prompt_id}")
            if on_tick:
                on_tick(time.time() - start)
            time.sleep(poll)

    def upload(self, path: str | Path, subfolder: str = "") -> str:
        """Upload an image or video to ComfyUI's input folder; returns its name."""
        path = Path(path)
        boundary = uuid.uuid4().hex
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        parts = []
        for key, val in (("overwrite", "true"), ("subfolder", subfolder)):
            parts.append(
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{val}\r\n".encode()
            )
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; "
            f"filename=\"{path.name}\"\r\nContent-Type: {mime}\r\n\r\n".encode()
            + path.read_bytes() + b"\r\n"
        )
        parts.append(f"--{boundary}--\r\n".encode())
        res = json.loads(self._request(
            "/upload/image", b"".join(parts),
            {"Content-Type": f"multipart/form-data; boundary={boundary}"},
        ))
        return f"{res['subfolder']}/{res['name']}" if res.get("subfolder") else res["name"]

    def download(self, outputs: dict, out_dir: str | Path) -> list[Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        saved = []
        for files in _output_files(outputs):
            q = urllib.parse.urlencode({
                "filename": files["filename"],
                "subfolder": files.get("subfolder", ""),
                "type": files.get("type", "output"),
            })
            dest = out_dir / Path(files["filename"]).name
            dest.write_bytes(self._request(f"/view?{q}"))
            saved.append(dest)
        return saved

    def run(self, workflow: dict, out_dir: str | Path, **wait_kw) -> list[Path]:
        return self.download(self.wait(self.queue(workflow), **wait_kw), out_dir)


# ------------------------------------------------------------------ helpers

def _output_files(outputs: dict):
    """Yield every file entry of a history 'outputs' block.

    Save nodes report files under different keys (images, gifs, videos,
    audio...), so take any list of dicts that carry a filename, but skip
    temporary previews.
    """
    for node_out in outputs.values():
        for value in node_out.values():
            if not isinstance(value, list):
                continue
            for item in value:
                if isinstance(item, dict) and "filename" in item \
                        and item.get("type", "output") == "output":
                    yield item


def _explain(body: str) -> str:
    try:
        data = json.loads(body)
    except ValueError:
        return body[:500]
    msgs = []
    err = data.get("error")
    if isinstance(err, dict):
        msgs.append(err.get("message", "") + (": " + err["details"] if err.get("details") else ""))
    elif err:
        msgs.append(str(err))
    for nid, ne in (data.get("node_errors") or {}).items():
        for e in ne.get("errors", []):
            msgs.append(f"node {nid} ({ne.get('class_type', '?')}): "
                        f"{e.get('message', '')} {e.get('details', '')}".strip())
    return "; ".join(m for m in msgs if m) or body[:500]


def _status_error(status: dict) -> str:
    for kind, info in status.get("messages", []):
        if kind == "execution_error":
            return f"{info.get('node_type', '?')}: {info.get('exception_message', '').strip()}"
    return "unknown error (see the ComfyUI console)"
