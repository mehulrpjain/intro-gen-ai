# Chapter 6 — Audio

A small CLI that turns a podcast episode into a structured summary and
narrates text back as a `.wav` file using Gemini.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY="your-key-here"
```

Or create a `.env` file with `GEMINI_API_KEY=your-key-here` in this
folder. The script loads it automatically.

## Get A Sample Episode

No audio is committed to this repo. Drop any `.mp3`, `.wav`, `.m4a`, or
`.ogg` into `samples/` and point the CLI at it. Two quick ways to get a
public sample:

```bash
# A short creative-commons clip with curl.
curl -L -o samples/episode.mp3 "https://file-examples.com/storage/fe5948eb5c68e5a5e4b2f4a/2017/11/file_example_MP3_700KB.mp3"

# Or grab the audio of a YouTube talk with yt-dlp.
yt-dlp -x --audio-format mp3 -o "samples/talk.%(ext)s" "https://www.youtube.com/watch?v=VIDEO_ID"
```

## Summarize

```bash
python podcastcli.py summarize --audio samples/episode.mp3
python podcastcli.py summarize --audio samples/episode.mp3 --out summary.json
```

The output is a `PodcastSummary` as JSON, with:

- `episode_title`
- `one_line_summary`
- `key_takeaways` (a list)
- `guest_quote` (nullable)

## Narrate

```bash
python podcastcli.py narrate --text "Welcome to the show." --out hello.wav
python podcastcli.py narrate --file summary.txt --out summary.wav
python podcastcli.py narrate --text "Try a different voice" --voice Puck --out puck.wav
```

## Pipeline

Summarize an episode, then narrate the one-line summary.

```bash
python podcastcli.py pipeline --audio samples/episode.mp3
```

This writes `summary.json` and `narration.wav` next to the input file.

## Files

- `podcastcli.py` — the CLI.
- `schemas.py` — the `PodcastSummary` Pydantic model.
- `requirements.txt` — dependencies.
- `samples/README.md` — where to drop audio samples.

## Troubleshooting

- `No audio was returned`: the TTS model may have refused unusual input.
  Try shorter text and a different voice.
- `GEMINI_API_KEY is not set`: put it in `.env` or `export` it.
- Long audio (>20 MB) is uploaded through the Files API automatically.
  First run includes the upload cost in wall-clock time.
