# YouTube Video Monetization Checker

A Claude skill that tests a YouTube video or Short before you post it: monetization risk, looks-AI, hook and pacing, audio, captions, frames and packaging, with one rating and POST / FIX / DO NOT POST.

It comes as an MCP server (server.py) and as a skill (SKILL.md). For deeper audio checks it works with EARS: https://github.com/kingyuri/ears-audio-qc-mcp

## MCP server

Needs Python 3.10+ and ffmpeg on PATH.

    pip install -r requirements.txt
    claude mcp add yt-checker -- python /full/path/server.py

Tools: get_checklist, check_video, check_packaging, verdict. It reads your video and posts nothing.

## Skill

Or copy SKILL.md to ~/.claude/skills/youtube-video-monetization-checker/SKILL.md, or add it as a skill in Claude.

A pass does not guarantee monetization or views. YouTube rules change; the skill says to re-check them.