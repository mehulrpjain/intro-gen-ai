# Samples

No video samples are committed to this repo. Generated clips can be
tens of megabytes each, and the point of this chapter is that you
produce your own.

Two quick ways to get a sample to analyze:

```bash
# Generate one with the CLI.
python ../videocli.py generate "A slow 5-second clip of steam rising from a coffee mug" --out samples/coffee.mp4

# Or grab any short .mp4 you have, or extract audio-plus-video
# from a YouTube talk with yt-dlp.
yt-dlp -f "mp4" -o "samples/talk.%(ext)s" "https://www.youtube.com/watch?v=VIDEO_ID"
```

Then point `analyze` at it:

```bash
python ../videocli.py analyze --in samples/coffee.mp4
```
