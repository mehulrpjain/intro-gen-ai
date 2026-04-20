#!/usr/bin/env bash
# Test each chapter's code against the live Gemini API.
set -u
BOOK="/Users/mehul1/Documents/Personal/website/personal-website/books/intro-gen-ai-2e"
cd "$BOOK"
source .venv/bin/activate
set -a; source .env; set +a

PASS=0
FAIL=0
SKIP=0
log() { printf "%-30s %s\n" "$1" "$2"; }

# Ensure deps installed
pip install -q pydantic pillow requests beautifulsoup4 fastapi uvicorn python-multipart 2>&1 | tail -1

# Ch 2
cd code/ch02-setup
python3 hello_gemini.py > /tmp/ch2-hello.out 2>&1 && log "ch2/hello_gemini" "PASS" && PASS=$((PASS+1)) || { log "ch2/hello_gemini" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch2-hello.out | tail -5; }
python3 list_models.py > /tmp/ch2-list.out 2>&1 && log "ch2/list_models" "PASS" && PASS=$((PASS+1)) || { log "ch2/list_models" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch2-list.out | tail -5; }

# Ch 3
cd "$BOOK/code/ch03-text"
echo "The quick brown fox jumps over the lazy dog. This classic pangram is used to showcase fonts." | python3 writer.py summarize --no-stream > /tmp/ch3-sum.out 2>&1 && log "ch3/summarize" "PASS" && PASS=$((PASS+1)) || { log "ch3/summarize" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch3-sum.out | tail -5; }
echo "Hello, how are you today?" | python3 writer.py translate --to Spanish --no-stream > /tmp/ch3-tr.out 2>&1 && log "ch3/translate" "PASS" && PASS=$((PASS+1)) || { log "ch3/translate" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch3-tr.out | tail -5; }
echo "hey, thx for the update!" | python3 writer.py rewrite --style formal --no-stream > /tmp/ch3-rw.out 2>&1 && log "ch3/rewrite" "PASS" && PASS=$((PASS+1)) || { log "ch3/rewrite" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch3-rw.out | tail -5; }

# Ch 4
cd "$BOOK/code/ch04-structured"
echo "John Smith, Senior Engineer. Email: john@example.com, Phone: +1 555 1234." | python3 extract.py --schema contacts > /tmp/ch4-ex.out 2>&1 && log "ch4/extract contacts" "PASS" && PASS=$((PASS+1)) || { log "ch4/extract contacts" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch4-ex.out | tail -5; }
python3 ask.py "What's the weather in Tokyo?" > /tmp/ch4-ask.out 2>&1 && log "ch4/ask tool-use" "PASS" && PASS=$((PASS+1)) || { log "ch4/ask tool-use" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch4-ask.out | tail -5; }

# Ch 5
cd "$BOOK/code/ch05-images"
rm -f /tmp/ch5-test.png
python3 imagegen.py generate "A small red teapot on a wooden table, editorial illustration" --out /tmp/ch5-test.png > /tmp/ch5-gen.out 2>&1 && [ -f /tmp/ch5-test.png ] && log "ch5/generate image" "PASS" && PASS=$((PASS+1)) || { log "ch5/generate image" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch5-gen.out | tail -8; }
if [ -f /tmp/ch5-test.png ]; then
  python3 imagegen.py describe --in /tmp/ch5-test.png > /tmp/ch5-desc.out 2>&1 && log "ch5/describe" "PASS" && PASS=$((PASS+1)) || { log "ch5/describe" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch5-desc.out | tail -5; }
fi

# Ch 6 TTS
cd "$BOOK/code/ch06-audio"
python3 podcastcli.py narrate --text "Hello from Chapter six, just testing text-to-speech." --out /tmp/ch6-test.wav > /tmp/ch6-tts.out 2>&1 && [ -f /tmp/ch6-test.wav ] && log "ch6/narrate TTS" "PASS" && PASS=$((PASS+1)) || { log "ch6/narrate TTS" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch6-tts.out | tail -8; }

# Ch 7 video - SKIP full gen (slow, expensive); test video analyze would need input
log "ch7/video gen" "SKIP (slow)"; SKIP=$((SKIP+1))

# Ch 8 agent
cd "$BOOK/code/ch08-agents"
timeout 90 python3 cli.py "What is the capital of Japan?" --mode auto > /tmp/ch8.out 2>&1 && log "ch8/agent auto" "PASS" && PASS=$((PASS+1)) || { log "ch8/agent auto" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch8.out | tail -8; }

# Ch 9 pipeline needs an input image — skip full; just import-test
cd "$BOOK/code/ch09-assembly"
python3 -c "import pipeline, server, modal_app" > /tmp/ch9-import.out 2>&1 && log "ch9/imports" "PASS" && PASS=$((PASS+1)) || { log "ch9/imports" "FAIL"; FAIL=$((FAIL+1)); cat /tmp/ch9-import.out | tail -5; }

echo ""
echo "Results: PASS=$PASS FAIL=$FAIL SKIP=$SKIP"
