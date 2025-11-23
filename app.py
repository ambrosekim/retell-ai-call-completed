from flask import Flask, request, jsonify
import requests
import os
import whisper
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# For demo: ensure we have a folder to store audio
os.makedirs("call_recordings", exist_ok=True)

# Load Whisper model once at startup (choose: tiny / base / small / medium / large)
WHISPER_MODEL_NAME = os.environ.get("WHISPER_MODEL_NAME", "small")
whisper_model = whisper.load_model(WHISPER_MODEL_NAME)

# Webhook URL where we'll POST the transcript
TRANSCRIPT_WEBHOOK_URL = os.environ.get(
    "TRANSCRIPT_WEBHOOK_URL",
    "https://example.com/transcript-webhook"
)


@app.route("/retell/webhook", methods=["POST"])
def retell_webhook():
    """
    Webhook to handle Retell 'on_call_completed' event.
    """
    data = request.get_json(force=True, silent=True) or {}
    event_type = data.get("event") or data.get("type")  # adapt to actual Retell payload

    # Optional: verify Retell signature header here
    # signature = request.headers.get("X-Retell-Signature")

    if event_type == "call_ended":
        try:
            # Adapt these keys to match Retell's payload exactly
            call_id = data.get("call_id") or data.get("id")
            audio_url = (
                data.get("audio_url")
                or data.get("recording", {}).get("url")
                or data.get("recording_url")
            )

            if not audio_url:
                return jsonify({"error": "audio_url not provided in payload"}), 400

            # 1) Download audio file
            audio_bytes = download_audio(audio_url)

            # 2) Save audio locally
            filename = f"{call_id or 'unknown_call'}.wav"  # change extension if needed
            filepath = os.path.join("call_recordings", filename)

            with open(filepath, "wb") as f:
                f.write(audio_bytes)

            # 3) Transcribe using local Whisper
            transcript_text = transcribe_with_whisper(filepath)

            # 4) Send transcript to your webhook
            if TRANSCRIPT_WEBHOOK_URL:
                post_transcript(
                    webhook_url=TRANSCRIPT_WEBHOOK_URL,
                    call_id=call_id,
                    transcript=transcript_text,
                    extra={
                        "audio_url": audio_url,
                        "audio_path": filepath,
                        "raw_payload": data,
                    },
                )

            return jsonify({
                "status": "ok",
                "saved_as": filepath,
                "transcript_sent_to": TRANSCRIPT_WEBHOOK_URL,
                "model": WHISPER_MODEL_NAME,
            }), 200

        except Exception as e:
            # Log properly in production
            return jsonify({"error": str(e)}), 500

    # Other Retell events can be handled here
    return jsonify({"status": "ignored", "reason": "unsupported event type"}), 200


def download_audio(url: str) -> bytes:
    """
    Download audio file from Retell recording URL.
    Add headers/auth here if Retell requires it.
    """
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    return resp.content


def transcribe_with_whisper(filepath: str) -> str:
    """
    Transcribe audio file using local Whisper model.
    """
    # You can add language="en" or other options if you want
    result = whisper_model.transcribe(filepath)  # e.g. whisper_model.transcribe(filepath, language="en")
    return result.get("text", "").strip()


def post_transcript(webhook_url: str, call_id: str, transcript: str, extra: dict | None = None):
    """
    POST transcript and metadata to a webhook URL.
    """
    payload = {
        "call_id": call_id,
        "transcript": transcript,
    }
    if extra:
        payload["meta"] = extra

    try:
        resp = requests.post(webhook_url, json=payload, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        # In production, log instead of print
        print(f"Error posting transcript: {e}")


if __name__ == "__main__":
    # For local dev only – expose via ngrok for Retell to hit
    app.run(host="0.0.0.0", port=5000, debug=True)
