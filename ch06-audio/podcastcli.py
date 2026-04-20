"""Podcast companion CLI: summarize audio and narrate text.

Three subcommands:

    summarize  Audio file -> structured PodcastSummary (JSON).
    narrate    Text (string or file) -> spoken .wav file.
    pipeline   Audio file -> summary.json + narration.wav.

Examples:
    python podcastcli.py summarize --audio samples/episode.mp3 --out summary.json
    python podcastcli.py narrate --text "Hello, world." --out hello.wav
    python podcastcli.py narrate --file summary.txt --out summary.wav
    python podcastcli.py pipeline --audio samples/episode.mp3
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from schemas import PodcastSummary

UNDERSTAND_MODEL = "gemini-pro-latest"
TTS_MODEL = "gemini-2.5-flash-preview-tts"
DEFAULT_VOICE = "Kore"

# Anything above this size goes through the Files API. Inline bytes are
# fine for shorter clips and avoid an upload round trip.
INLINE_SIZE_LIMIT = 20 * 1024 * 1024  # 20 MB

MIME_BY_EXT = {
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
    "m4a": "audio/m4a",
    "ogg": "audio/ogg",
    "flac": "audio/flac",
    "aac": "audio/aac",
}


def _guess_mime(path: str) -> str:
    ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
    return MIME_BY_EXT.get(ext, "audio/mpeg")


def _audio_part(client: genai.Client, path: str) -> Any:
    """Return an audio content-part appropriate for the file's size."""
    if not os.path.exists(path):
        sys.exit(f"Audio file not found: {path}")

    size = os.path.getsize(path)
    if size > INLINE_SIZE_LIMIT:
        return client.files.upload(path=path)

    with open(path, "rb") as f:
        data = f.read()
    return types.Part.from_bytes(data=data, mime_type=_guess_mime(path))


def _first_audio_part(response):
    """Return (bytes, mime_type) of the first inline audio part, or (None, None)."""
    for candidate in response.candidates or []:
        content = getattr(candidate, "content", None)
        if not content or not getattr(content, "parts", None):
            continue
        for part in content.parts:
            inline = getattr(part, "inline_data", None)
            if inline and inline.data and (inline.mime_type or "").startswith("audio/"):
                return inline.data, (inline.mime_type or "")
    return None, None


def _wrap_pcm_as_wav(pcm: bytes, sample_rate: int = 24000, channels: int = 1, sample_width: int = 2) -> bytes:
    """Wrap raw PCM bytes in a WAV header so common players can open the file.

    Gemini TTS returns 16-bit little-endian PCM at 24 kHz mono. If the mime
    type already indicates a container (e.g. audio/wav), the caller should
    skip this and save the bytes verbatim.
    """
    import io, wave
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(sample_width)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)
    return buffer.getvalue()


def _first_audio_bytes(response) -> bytes | None:
    """Return the first inline audio part's bytes as a playable WAV file.

    Wraps raw PCM in a WAV header when the model returns uncontainered audio.
    """
    data, mime = _first_audio_part(response)
    if data is None:
        return None
    if "wav" in (mime or "").lower() or data[:4] == b"RIFF":
        return data
    # Gemini TTS returns raw 16-bit PCM at 24 kHz mono.
    return _wrap_pcm_as_wav(data)


def _check_safety(response) -> None:
    if not response.candidates:
        sys.exit("Model returned no candidates. The input may have been blocked.")
    finish = getattr(response.candidates[0], "finish_reason", None)
    if finish is None:
        return
    finish_name = str(finish).upper().rsplit(".", 1)[-1].replace("FINISH_REASON_", "")
    if finish_name not in {"STOP", "MAX_TOKENS"}:
        sys.exit(f"Model finished with reason: {finish}. Try a different input.")


def summarize_audio(client: genai.Client, audio_path: str) -> PodcastSummary:
    """Send an audio file to the understanding model and return a typed summary."""
    audio = _audio_part(client, audio_path)
    response = client.models.generate_content(
        model=UNDERSTAND_MODEL,
        contents=[
            audio,
            (
                "Summarize this podcast episode into the given schema. "
                "Leave guest_quote null if the episode has no distinct guest."
            ),
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=PodcastSummary,
            temperature=0.2,
        ),
    )
    _check_safety(response)

    if response.parsed is not None:
        return response.parsed  # type: ignore[return-value]

    # Fallback: parse the JSON text if the SDK did not hydrate .parsed.
    return PodcastSummary.model_validate(json.loads(response.text or "{}"))


def narrate_text(
    client: genai.Client,
    text: str,
    out_path: str,
    voice: str = DEFAULT_VOICE,
) -> None:
    """Synthesize speech from text and write the bytes to out_path."""
    if not text.strip():
        sys.exit("Refusing to narrate empty text.")

    config = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice),
            ),
        ),
    )

    response = client.models.generate_content(
        model=TTS_MODEL,
        contents=text,
        config=config,
    )
    _check_safety(response)

    audio = _first_audio_bytes(response)
    if audio is None:
        sys.exit("No audio was returned. Try shortening the text or changing voice.")

    with open(out_path, "wb") as f:
        f.write(audio)
    print(f"Wrote {out_path} ({len(audio)} bytes)")


def cmd_summarize(args: argparse.Namespace, client: genai.Client) -> None:
    summary = summarize_audio(client, args.audio)
    payload = summary.model_dump()
    if args.out:
        with open(args.out, "w") as f:
            json.dump(payload, f, indent=2)
        print(f"Wrote {args.out}")
    else:
        print(json.dumps(payload, indent=2))


def cmd_narrate(args: argparse.Namespace, client: genai.Client) -> None:
    if not args.text and not args.file:
        sys.exit("Pass --text or --file.")
    if args.text and args.file:
        sys.exit("Pass only one of --text or --file.")

    if args.file:
        if not os.path.exists(args.file):
            sys.exit(f"Text file not found: {args.file}")
        with open(args.file, "r") as f:
            text = f.read()
    else:
        text = args.text

    narrate_text(client, text, args.out, voice=args.voice or DEFAULT_VOICE)


def cmd_pipeline(args: argparse.Namespace, client: genai.Client) -> None:
    audio_dir = os.path.dirname(os.path.abspath(args.audio)) or "."
    summary_path = os.path.join(audio_dir, "summary.json")
    narration_path = os.path.join(audio_dir, "narration.wav")

    print(f"Summarizing {args.audio} ...")
    summary = summarize_audio(client, args.audio)
    with open(summary_path, "w") as f:
        json.dump(summary.model_dump(), f, indent=2)
    print(f"Wrote {summary_path}")

    print("Narrating the one-line summary ...")
    narrate_text(
        client,
        summary.one_line_summary,
        narration_path,
        voice=args.voice or DEFAULT_VOICE,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Summarize podcasts and narrate text.")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("summarize", help="Summarize an audio file into a PodcastSummary.")
    s.add_argument("--audio", required=True, help="Path to the audio file.")
    s.add_argument("--out", help="Optional output JSON path. Prints to stdout if omitted.")

    n = sub.add_parser("narrate", help="Narrate text as a .wav file.")
    n.add_argument("--text", help="Literal text to narrate.")
    n.add_argument("--file", help="Path to a text file to narrate.")
    n.add_argument("--out", required=True, help="Output audio path, e.g. narration.wav.")
    n.add_argument("--voice", help=f"Prebuilt voice name (default: {DEFAULT_VOICE}).")

    pl = sub.add_parser("pipeline", help="Summarize audio, then narrate the one-line summary.")
    pl.add_argument("--audio", required=True, help="Path to the audio file.")
    pl.add_argument("--voice", help=f"Prebuilt voice name (default: {DEFAULT_VOICE}).")

    return p


def main() -> None:
    load_dotenv()
    args = build_parser().parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        sys.exit("GEMINI_API_KEY is not set. Add it to your environment or a .env file.")

    client = genai.Client(api_key=api_key)

    if args.cmd == "summarize":
        cmd_summarize(args, client)
    elif args.cmd == "narrate":
        cmd_narrate(args, client)
    elif args.cmd == "pipeline":
        cmd_pipeline(args, client)


if __name__ == "__main__":
    main()
