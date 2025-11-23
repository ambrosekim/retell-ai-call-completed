from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

# For demo: ensure we have a folder to store audio
os.makedirs("call_recordings", exist_ok=True)

@app.route("/retell/webhook", methods=["POST"])
def retell_webhook():
    print("Received Retell webhook request")
    print(f"Request headers: {request.headers}")
    print(f"Request body: {request.get_data(as_text=True)}")
    print(f"Request JSON: {request.get_json()}")
    """
    Webhook to handle Retell 'call_ended' event.
    """
    data = request.get_json(force=True, silent=True) or {}
    event_type = data.get("event") or data.get("type")  # adapt to Retell's actual field

    print(f"Received Retell webhook: {data}")

    print(f"Received Retell event: {event_type}")

    # Optional: verify Retell signature header here
    # signature = request.headers.get("X-Retell-Signature")

    if event_type == "call_ended":
        try:
            call_id = data.get("call_id") or data.get("id")
            # Adjust key according to Retell's schema:
            # e.g. data["recording"]["audio_url"] or similar
            audio_url = (
                data.get("audio_url")
                or data.get("recording", {}).get("url")
                or data.get("recording_url")
            )

            if not audio_url:
                return jsonify({"error": "audio_url not provided in payload"}), 400

            # Download audio file
            audio_bytes = download_audio(audio_url)

            # Decide filename & path
            filename = f"{call_id or 'unknown_call'}.wav"
            filepath = os.path.join("call_recordings", filename)

            with open(filepath, "wb") as f:
                f.write(audio_bytes)

            # TODO: Your processing here (STT, analysis, etc.)
            # process_audio(filepath)

            return jsonify({"status": "ok", "saved_as": filepath}), 200

        except Exception as e:
            # Log error properly in production
            return jsonify({"error": str(e)}), 500

    # You can handle other Retell events if needed
    return jsonify({"status": "ignored", "reason": "unsupported event type"}), 200


def download_audio(url: str) -> bytes:
    """
    Download audio file from given URL (Retell recording URL).
    If Retell requires auth, include headers / tokens here.
    """
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    return resp.content


if __name__ == "__main__":
    # For local dev only – behind ngrok or similar for Retell webhooks
    app.run(host="0.0.0.0", port=5000, debug=True)
