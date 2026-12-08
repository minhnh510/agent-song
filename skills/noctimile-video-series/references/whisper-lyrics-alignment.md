# Whisper.cpp lyric alignment

Use this workflow for Vietnamese, Japanese, Korean, Chinese, English, and mixed-language
NOCTIMILE vocals. Whisper is timestamp evidence only; the user-approved lyrics remain canonical.

## First pass

Install the local engine once:

```bash
brew install whisper-cpp
```

Run a multilingual `small` model on the full mix:

```bash
python3 "<skill-dir>/scripts/transcribe_whisper_cpp.py" \
  --audio "/absolute/track.wav" \
  --language vi \
  --model-size small \
  --download-model \
  --out-prefix "/absolute/render-project/alignment/asr-full-vi-small"
```

Use ISO language codes such as `vi`, `ja`, `ko`, `zh`, or `en`. Use `auto` only when the language
is unknown or the track genuinely switches languages. Never use a `.en` model for a
non-English track. Preserve the raw JSON beside `lyrics-source.txt`; do not treat it as the
display transcript.

## Repair a difficult section

Re-run only the bad time range and seed the decoder with the canonical lines:

```bash
python3 "<skill-dir>/scripts/transcribe_whisper_cpp.py" \
  --audio "/absolute/track.wav" \
  --language vi \
  --model-size small \
  --offset 165 \
  --duration 75 \
  --prompt "Canonical bridge and final chorus excerpt" \
  --out-prefix "/absolute/render-project/alignment/asr-final-vi-small"
```

Do not paste the entire song into `--prompt`; use the local section being repaired. If a prompted
section is still unreliable, isolate a vocal stem, run the same command on the stem, then map
timestamps back to the unchanged source mix.

## Hallucination rejection

Reject ASR segments when any of these occur:

- a chorus or phrase loops beyond the sung passage;
- generated text is absent from canonical lyrics;
- fake outro, call-to-action, or unrelated words appear;
- text continues through a region with no vocal energy;
- section order or line count conflicts with the canonical source.

Do not “fix” canonical wording using ASR output. Instead, map reviewed segment/word boundaries to
the canonical lines. Manually inspect the intro signature, first line of every section, close
transitions, first and final chorus, bridge/build, whispered tag, and outro.

## Full-render gate

A visual preview may use a fully reviewed representative subset. A full render requires:

- every canonical display line represented exactly once in `lyrics-timing.json`;
- no unreviewed ASR-only wording;
- no unexplained timing gap across a vocal section;
- `build_lyrics.py` reports `overlapCount: 0` and `maxSimultaneousLines: 1`;
- visual smoke frames confirm line entry/exit around difficult transitions.
