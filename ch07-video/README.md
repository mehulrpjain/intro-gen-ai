# Chapter 7 — Video

A small CLI that generates short video clips from a text prompt (with
an optional image as the first frame) and answers questions about
existing videos using Gemini/Veo.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY="your-key-here"
```

Or create a `.env` file with `GEMINI_API_KEY=your-key-here` in this
folder. The script loads it automatically.

## Generate

```bash
# Text-to-video.
python videocli.py generate "A slow 5-second handheld shot of steam rising from a coffee mug on a wooden table, soft morning light, cinematic." --out coffee.mp4

# Image-to-video. Pass a still as the first frame.
python videocli.py generate "Animate this scene with a gentle camera pan from left to right." --from product.png --out demo.mp4

# Duration hint (respected within the model's supported range).
python videocli.py generate "A fast, snappy 3-second shot of a skateboard flipping" --duration 3 --out skate.mp4
```

Generation is async. The CLI submits a job, prints a dot every five
seconds while it polls, and downloads the result when the operation is
done. Expect anywhere from thirty seconds to a couple of minutes for a
short clip.

## Analyze

```bash
# Default: two-sentence description.
python videocli.py analyze --in coffee.mp4

# Ask a specific question.
python videocli.py analyze --in talk.mp4 --question "Transcribe the spoken dialogue with speaker labels."
python videocli.py analyze --in demo.mp4 --question "What object is featured in the video?"
python videocli.py analyze --in meeting.mp4 --question "Summarize the meeting in three bullets and list action items."
```

The answer prints to stdout so you can pipe it to a file or another
command.

## Files

- `videocli.py` — the CLI.
- `requirements.txt` — dependencies.
- `samples/README.md` — where to drop video samples.

## Cost Note

Video generation is the most expensive mode in this book. The free
tier gives you a handful of short clips per day. A paid-tier clip is
in the pennies-to-dollars range depending on length and model. Put a
hard cap on calls per hour before wiring `generate` into any cron or
loop.

## Troubleshooting

- `Video generation timed out`: the job polled past five minutes. Try
  a simpler prompt or a shorter clip. Raise `MAX_WAIT_SECONDS` in
  `videocli.py` if you know the job takes longer.
- `No video was returned`: usually a safety refusal. Avoid named real
  people, explicit violence, or sexual content. Rephrase and retry.
- `GEMINI_API_KEY is not set`: put it in `.env` or `export` it.
- Long uploads for `analyze`: the CLI waits on server-side processing.
  A minute is normal for clips longer than a minute. Raise
  `MAX_FILE_WAIT_SECONDS` for very long video.
