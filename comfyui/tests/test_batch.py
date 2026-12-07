"""Run with:  python -m unittest discover -s tests   (from the comfyui folder)

A fake ComfyUI server stands in for the real one.
"""

import json
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import batch  # noqa: E402
from comfy_client import ComfyClient, ComfyError, load_workflow, set_input  # noqa: E402


class FakeComfy(BaseHTTPRequestHandler):
    prompts: dict = {}
    uploads: list = []
    fail_class: str | None = None

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path == "/prompt":
            wf = json.loads(body)["prompt"]
            if any(n["class_type"] == self.fail_class for n in wf.values()):
                return self._send(400, {"error": {"message": "Prompt outputs failed validation"},
                                        "node_errors": {"1": {"class_type": self.fail_class,
                                                              "errors": [{"message": "Value not in list",
                                                                          "details": "unet_name"}]}}})
            pid = f"p{len(self.prompts)}"
            self.prompts[pid] = wf
            return self._send(200, {"prompt_id": pid, "number": 0, "node_errors": {}})
        if self.path == "/upload/image":
            name = body.split(b'filename="')[1].split(b'"')[0].decode()
            self.uploads.append(name)
            return self._send(200, {"name": name, "subfolder": "", "type": "input"})
        self._send(404, {})

    def do_GET(self):
        if self.path.startswith("/history/"):
            pid = self.path.rsplit("/", 1)[1]
            wf = self.prompts[pid]
            prefix = next(n["inputs"]["filename_prefix"] for n in wf.values()
                          if n["class_type"] == "SaveVideo")
            name = prefix.split("/")[-1] + "_00001_.mp4"
            return self._send(200, {pid: {
                "status": {"status_str": "success", "completed": True, "messages": []},
                "outputs": {"11": {"images": [{"filename": name, "subfolder": "channel-studio",
                                               "type": "output"}], "animated": [True]},
                            "12": {"images": [{"filename": "preview.png", "subfolder": "",
                                               "type": "temp"}]}}}})
        if self.path.startswith("/view"):
            return self._send(200, b"FAKEVIDEO", "video/mp4")
        self._send(404, {})


class BatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeComfy)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        FakeComfy.prompts.clear()
        FakeComfy.uploads.clear()
        FakeComfy.fail_class = None
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(HERE / "workflows", self.tmp / "workflows")
        # a v2v workflow: the t2v one plus a titled video loader
        wf = load_workflow(HERE / "workflows" / "wan_t2v_api.json")
        wf["20"] = {"class_type": "VHS_LoadVideo", "_meta": {"title": "INPUT_VIDEO"},
                    "inputs": {"video": "x.mp4", "force_rate": 0, "frame_load_cap": 0,
                               "skip_first_frames": 0, "custom_width": 0, "custom_height": 0}}
        (self.tmp / "workflows" / "v2v.json").write_text(json.dumps(wf))
        (self.tmp / "clip.mp4").write_bytes(b"VIDEO")
        self.scenes = self.tmp / "scenes.json"
        self.scenes.write_text(json.dumps({
            "defaults": {"frames": 81, "fps": 16, "frame_multiple": 4, "width": 832, "height": 480},
            "workflows": {"t2v": "workflows/wan_t2v_api.json", "v2v": "workflows/v2v.json"},
            "negative": "blurry",
            "scenes": [
                {"id": "s01", "prompt": "desert", "seed": 7, "frames": 50},
                {"id": "s02", "mode": "v2v", "prompt": "knight", "video": "clip.mp4",
                 "overrides": {"Shift": {"shift": 5}}},
            ],
        }))

    def run_batch(self, *extra):
        return batch.main([str(self.scenes), "--server", self.url, "--no-concat", *extra])

    def test_renders_all_scenes_with_values_applied(self):
        self.assertEqual(self.run_batch(), 0)
        s01, s02 = FakeComfy.prompts["p0"], FakeComfy.prompts["p1"]
        self.assertEqual(s01["5"]["inputs"]["text"], "desert")
        self.assertEqual(s01["6"]["inputs"]["text"], "blurry")
        self.assertEqual(s01["8"]["inputs"]["seed"], 7)
        self.assertEqual(s01["7"]["inputs"]["length"], 49)      # 50 -> 4n+1
        self.assertEqual(s01["10"]["inputs"]["fps"], 16)
        self.assertEqual(s01["11"]["inputs"]["filename_prefix"], "channel-studio/s01")
        self.assertEqual(s01["8"]["inputs"]["model"], ["4", 0])  # links untouched
        self.assertEqual(s02["20"]["inputs"]["video"], "clip.mp4")
        self.assertEqual(s02["20"]["inputs"]["frame_load_cap"], 81)
        self.assertEqual(s02["20"]["inputs"]["force_rate"], 16)
        self.assertEqual(s02["4"]["inputs"]["shift"], 5)
        self.assertEqual(FakeComfy.uploads, ["clip.mp4"])
        out = self.tmp / "renders" / "s01" / "s01_00001_.mp4"
        self.assertEqual(out.read_bytes(), b"FAKEVIDEO")
        self.assertFalse((self.tmp / "renders" / "s01" / "preview.png").exists())

    def test_finished_scenes_are_skipped(self):
        self.run_batch()
        self.run_batch()
        self.assertEqual(len(FakeComfy.prompts), 2)
        self.run_batch("--force", "--only", "s01")
        self.assertEqual(len(FakeComfy.prompts), 3)

    def test_dry_run_writes_api_json(self):
        self.assertEqual(batch.main([str(self.scenes), "--dry-run"]), 0)
        wf = json.loads((self.tmp / "renders" / "s02" / "s02_api.json").read_text())
        self.assertEqual(wf["5"]["inputs"]["text"], "knight")
        self.assertEqual(FakeComfy.prompts, {})

    def test_validation_error_is_readable(self):
        FakeComfy.fail_class = "UNETLoader"
        with self.assertRaises(ComfyError) as ctx:
            ComfyClient(self.url).queue(load_workflow(HERE / "workflows" / "wan_t2v_api.json"))
        self.assertIn("Value not in list", str(ctx.exception))
        self.assertIn("unet_name", str(ctx.exception))
        self.assertEqual(self.run_batch(), 1)

    def test_ui_workflow_is_refused(self):
        p = self.tmp / "ui.json"
        p.write_text(json.dumps({"nodes": [], "links": []}))
        with self.assertRaises(ComfyError):
            load_workflow(p)

    def test_server_down(self):
        with self.assertRaises(ComfyError) as ctx:
            ComfyClient("http://127.0.0.1:1").queue({})
        self.assertIn("Is ComfyUI running", str(ctx.exception))

    def test_set_input_never_overwrites_links(self):
        wf = {"1": {"_meta": {"title": "T"}, "inputs": {"a": ["2", 0], "b": 1}}}
        self.assertFalse(set_input(wf, "T", ["a"], 5))
        self.assertTrue(set_input(wf, "T", ["a", "b"], 5))
        self.assertEqual(wf["1"]["inputs"], {"a": ["2", 0], "b": 5})


if __name__ == "__main__":
    unittest.main()
