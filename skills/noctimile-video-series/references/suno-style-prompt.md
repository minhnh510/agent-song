# Suno style-prompt contract

Use this contract whenever drafting or revising a NOCTIMILE Suno style prompt.

- Limit the style prompt to **1,000 characters or fewer**, counted exactly as submitted:
  spaces, punctuation, line breaks, and Unicode characters all count.
- Target 550–950 characters (the proven NOCTIMILE songs sit at 570–810) and stay under 1,000 so
  a last edit cannot push the prompt over the limit.
- Draft lyrics from the user's premise and hook. Keep the canonical lyrics in a separate file.
  Refine the style prompt after listening to the same passage across candidate versions.
- Keep lyrics outside the style prompt. State genre, tempo, key, arrangement, vocal treatment,
  mix priorities, dynamics, transitions, outro, and concise exclusions.
- Describe original musical ideas. Do not request preservation of a named track's melody, rhythm,
  arrangement, or recording.
- For NOCTIMILE car playback, prefer controlled mono sub, punchy mid-bass, intelligible lead vocal,
  and high-frequency detail without harshness. Avoid a constant wall of sound.
- Before handoff, count the exact final string and report the count. Do not send or approve a
  prompt over the limit.

```bash
python3 "<skill-dir>/scripts/count_prompt_chars.py" --text "Exact final prompt"
```

If multiline formatting is intentional, count it through stdin so newline characters are included:

```bash
printf '%s' "Exact final prompt" | python3 "<skill-dir>/scripts/count_prompt_chars.py"
```
