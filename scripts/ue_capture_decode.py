"""ue_capture_decode.py — turn an Unreal MCP CaptureViewport / CaptureAssetImage / CaptureEditorImage result into a PNG.

The capture tools return the image as a ~3 MB base64 string, which Claude Code saves to a tool-results text file instead
of showing. Usage:
    python scripts/ue_capture_decode.py <tool-results .txt> <out.png>
Prints the camera pose stored in the result (CaptureViewport only) so the view can be reproduced.
"""
import sys, json, base64

src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()
d = json.loads(s[s.index("{"):])
rv = d.get("returnValue", d)
img = rv["image"] if isinstance(rv, dict) and "image" in rv else rv
data = base64.b64decode(img["data"])
open(out, "wb").write(data)
print(out, len(data), "bytes", img.get("mimeType"))
if isinstance(rv, dict) and "cameraLocation" in rv:
    print("camera", rv["cameraLocation"], rv["cameraRotation"], "fov", rv.get("cameraFOV"))
