#!/usr/bin/env python3
"""Serve the Pathwise pilot and optionally connect the Tutor to OpenAI."""

import json
import os
import time
import urllib.error
import urllib.request
from collections import deque
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock


ROOT = Path(__file__).resolve().parent
API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
MODEL = os.environ.get("OPENAI_MODEL", "gpt-5.4-mini").strip()
MAX_BODY = 16_000
TUTOR_REQUESTS_PER_HOUR = int(os.environ.get("TUTOR_REQUESTS_PER_HOUR", "100"))
TUTOR_REQUEST_TIMES = deque()
TUTOR_REQUEST_LOCK = Lock()


def tutor_capacity_available():
    now = time.monotonic()
    with TUTOR_REQUEST_LOCK:
        while TUTOR_REQUEST_TIMES and now - TUTOR_REQUEST_TIMES[0] >= 3600:
            TUTOR_REQUEST_TIMES.popleft()
        if len(TUTOR_REQUEST_TIMES) >= TUTOR_REQUESTS_PER_HOUR:
            return False
        TUTOR_REQUEST_TIMES.append(now)
        return True


def openai_request(endpoint, payload):
    request = urllib.request.Request(
        "https://api.openai.com/v1/" + endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + API_KEY,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def response_text(payload):
    parts = []
    for item in payload.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text" and content.get("text"):
                parts.append(content["text"])
    return "\n".join(parts).strip()


class PilotHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, status, payload):
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        if self.path == "/api/health":
            self.send_json(200, {"ok": True, "ai": bool(API_KEY), "model": MODEL if API_KEY else None})
            return
        super().do_GET()

    def do_POST(self):
        if self.path != "/api/tutor":
            self.send_json(404, {"error": "Not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY:
            self.send_json(400, {"error": "Invalid request size"})
            return
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Invalid JSON"})
            return

        message = str(data.get("message", "")).strip()[:600]
        mode = str(data.get("mode", "hint"))
        subject = str(data.get("subject", "auto"))
        year = str(data.get("year", "Year 9"))
        if not message:
            self.send_json(400, {"error": "A question is required"})
            return
        if not API_KEY:
            self.send_json(503, {"error": "AI connection is not configured"})
            return
        if not tutor_capacity_available():
            self.send_json(429, {"error": "The pilot Tutor has reached its hourly limit"})
            return

        try:
            moderation = openai_request(
                "moderations",
                {"model": "omni-moderation-latest", "input": message},
            )
            if moderation.get("results", [{}])[0].get("flagged"):
                self.send_json(
                    200,
                    {"reply": "I cannot help with that request. Please return to a school subject question or speak with a trusted adult if something is worrying you."},
                )
                return

            recent = data.get("history", [])[-6:]
            transcript = []
            for turn in recent:
                role = "Student" if turn.get("role") == "student" else "Tutor"
                content = str(turn.get("content", ""))[:800]
                transcript.append(role + ": " + content)

            instructions = (
                "You are Pathwise Study Tutor for UK students in Years 8 to 11. "
                "Stay within Maths, English, Science, Geography and GCSE subject-choice guidance. "
                "Use accurate British English and age-appropriate language. Do not claim certainty about admissions or careers. "
                "Never ask for personal information. Do not form an emotional relationship or imply that you are human. "
                "For hint mode, give one useful hint and ask the learner to attempt the next step; do not reveal the final answer by default. "
                "For steps mode, explain in short numbered steps and include a final understanding check. "
                "For quiz mode, ask one question without revealing its answer. "
                "If the request concerns distress, self-harm, abuse or danger, direct the student to a trusted adult and appropriate local help. "
                "Keep the response under 170 words."
            )
            prompt = (
                f"Year group: {year}\nSubject context: {subject}\nTutor mode: {mode}\n"
                + ("Recent conversation:\n" + "\n".join(transcript) + "\n" if transcript else "")
                + "Current student question: "
                + message
            )
            result = openai_request(
                "responses",
                {
                    "model": MODEL,
                    "instructions": instructions,
                    "input": prompt,
                    "max_output_tokens": 350,
                },
            )
            reply = response_text(result)
            if not reply:
                raise ValueError("The model returned no text")
            self.send_json(200, {"reply": reply})
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError) as error:
            print("Tutor API error:", error)
            self.send_json(503, {"error": "The AI service is temporarily unavailable"})


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5175"))
    server = ThreadingHTTPServer((host, port), PilotHandler)
    print(f"Pathwise pilot: http://{host}:{port}")
    print("Tutor:", "connected" if API_KEY else "curated offline mode")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
