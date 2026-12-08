"""Use the same pencil engine as the CLI on an in-memory SVG in the browser worker."""
import io
import json
from types import SimpleNamespace

from pencil_strokes import render_svg


def render_payload(request):
    data = json.loads(request)
    svg = data["svg"]
    if "<!entity" in svg.lower():
        raise ValueError("请先将 XML 实体展开为普通静态 SVG。")
    source = svg.encode("utf-8")
    if len(source) > 20 * 1024 * 1024:
        raise ValueError("请导入 20 MB 以内的 SVG。")
    args = SimpleNamespace(
        id=data["ids"], color=data["color"], width=data["width"],
        path_color=[f"{key}={value}" for key, value in data["colors"].items()],
        strands=data["strands"], convergence=data["convergence"],
        bend_pull=data["bendPull"], sharpness=data["sharpness"],
        seed=data["seed"], unit=data.get("unit"),
    )
    return render_svg(io.BytesIO(source), args).decode("utf-8")
