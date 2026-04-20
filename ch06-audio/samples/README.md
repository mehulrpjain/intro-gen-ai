# Samples

Drop audio files here to feed the CLI. Supported formats: `.mp3`,
`.wav`, `.m4a`, `.ogg`, `.flac`, `.aac`.

This folder is intentionally empty in the repo. Audio clips are not
committed. Grab a public sample with `curl` or `yt-dlp` (see the
chapter `README.md` one level up), or use any recording you have on
hand.

Example runs, from the `ch06-audio` folder:

```bash
python podcastcli.py summarize --audio samples/episode.mp3
python podcastcli.py pipeline --audio samples/episode.mp3
```
