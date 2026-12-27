"""YouTube Video Monetization Checker: a small local MCP server. Read-only on your videos; posts nothing."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("youtube-video-monetization-checker")

GATES = ["inauthentic_content", "reused_content", "original_point", "facts", "rights",
         "advertiser_friendly", "ai_disclosure", "made_for_kids"]


def _run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, errors="replace")


@mcp.tool()
def get_checklist() -> str:
    """The full pre-post checklist (watch, monetization gate, looks-AI, creative, audio, captions, frames, packaging)."""
    return (Path(__file__).parent / "SKILL.md").read_text(encoding="utf-8")


@mcp.tool()
def check_video(path: str) -> dict:
    """Measure a local video: duration, size, Short or long-form, loudness, true peak, silences, and a contact sheet."""
    video = Path(path)
    if not video.is_file():
        return {"error": f"File not found: {path}"}
    probe = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                  "-of", "json", str(video)])
    info = json.loads(probe.stdout or "{}")
    streams = info.get("streams", [])
    pic = next((s for s in streams if s.get("codec_type") == "video"), None)
    if pic is None:
        return {"error": "No video stream found."}
    duration = float(info.get("format", {}).get("duration", 0))
    w, h = pic.get("width", 0), pic.get("height", 0)
    out = {"duration_s": round(duration, 2), "width": w, "height": h,
           "type": "Short" if h >= w and duration <= 180 else "long-form", "warnings": []}

    if any(s.get("codec_type") == "audio" for s in streams):
        log = _run(["ffmpeg", "-hide_banner", "-i", str(video), "-vn", "-af",
                    "ebur128=peak=true,silencedetect=n=-45dB:d=0.7", "-f", "null", "-"]).stderr
        loud = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
        peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)
        out["loudness_lufs"] = float(loud[-1]) if loud else None
        out["true_peak_dbtp"] = float(peak[-1]) if peak else None
        out["silences_s"] = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
        if out["loudness_lufs"] is not None and abs(out["loudness_lufs"] + 14) > 2:
            out["warnings"].append("Loudness is more than 2 LU away from -14 LUFS.")
        if out["true_peak_dbtp"] is not None and out["true_peak_dbtp"] > -1:
            out["warnings"].append("True peak is above -1 dBTP.")
    else:
        out["warnings"].append("No audio stream.")

    sheet = Path(tempfile.mkdtemp(prefix="ytcheck_")) / "contact_sheet.jpg"
    step = max(duration / 24, 0.1)
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"fps=1/{step:.3f},scale=320:-2,tile=4x6",
          "-frames:v", "1", str(sheet)])
    if sheet.is_file():
        out["contact_sheet"] = str(sheet)
    out["not_checked"] = "Meaning, facts, rights, captions and how it sounds. A person or model must review those."
    return out


@mcp.tool()
def check_packaging(title: str, description: str, hashtags_expected: int = 3) -> dict:
    """Check a title and description before upload."""
    problems = []
    if not title.strip():
        problems.append("Title is empty.")
    if len(title) > 100:
        problems.append(f"Title has {len(title)} characters; YouTube allows 100.")
    if any(c in title + description for c in "<>"):
        problems.append("Angle brackets are not allowed in titles or descriptions.")
    if len(description.encode("utf-8")) > 5000:
        problems.append("Description is over 5,000 bytes.")
    if "?" not in description:
        problems.append("No comment question found.")
    tags = re.findall(r"#\w+", description)
    if len(tags) < hashtags_expected:
        problems.append(f"Fewer than {hashtags_expected} hashtags.")
    return {"ok": not problems, "problems": problems, "title_length": len(title), "hashtags": tags}


@mcp.tool()
def verdict(rating: float, gates: dict[str, bool], visible_fault: bool = False) -> dict:
    """POST / FIX / DO NOT POST from your review. gates: pass/fail for each monetization gate."""
    missing = [g for g in GATES if g not in gates]
    failed = [g for g in GATES if gates.get(g) is False]
    score = min(rating, 4.0) if visible_fault else rating
    if failed:
        result = "DO NOT POST"
    elif missing or score < 4.3:
        result = "FIX"
    else:
        result = "POST"
    return {"verdict": result, "rating": score, "failed_gates": failed, "unchecked_gates": missing,
            "note": "A pass does not guarantee monetization or views."}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
