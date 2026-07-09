# retell-ai-call-completed
Flask app implementation to handle call completed event from Retell and post it to Zoho CRM to the corresponding contact record

## What it does

Exposes a webhook (`POST /retell/webhook`) that listens for Retell's `call_ended` event and:

1. Downloads the call recording from the `audio_url` in the payload.
2. Saves it locally to `call_recordings/<call_id>.wav`.
3. Transcribes the recording with a local Whisper model.
4. POSTs the transcript (plus call metadata) to a configured webhook URL, e.g. for Zoho CRM.

Other event types are acknowledged but ignored.

## Configuration

Environment variables (loaded via `.env`):

- `WHISPER_MODEL_NAME` — Whisper model size to load (`tiny`/`base`/`small`/`medium`/`large`); defaults to `small`.
- `TRANSCRIPT_WEBHOOK_URL` — URL the transcript is POSTed to; defaults to a placeholder example URL.

## Running locally

```bash
python app.py
```

Runs a Flask dev server on `0.0.0.0:5000`. Use ngrok (or similar) to expose it so Retell can reach the webhook.
