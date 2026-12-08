# Chạy từ audio nguồn đến hai video

Mở terminal ở thư mục làm bài hát. Sửa đường dẫn skill thành đường dẫn đã cài trên máy của bạn. Hãy chuẩn bị `source.wav`, `landscape.png`, `portrait.png` và `logo.png`.

```bash
skill="$HOME/.agents/skills/noctimile-video-series"
python3 "$skill/scripts/create_hot_master.py" \
  --input source.wav --output hot-master.wav --report master.qa.json

python3 "$skill/scripts/create_project.py" \
  --audio hot-master.wav --title "City Glow" --city "Night Drive" \
  --brand "Tên nghệ sĩ" --center-logo logo.png \
  --background-landscape landscape.png --background-portrait portrait.png \
  --official-label "OFFICIAL LYRICS" --out render-project
```

Với lyric video, canh `start` và `end` theo giây trên bản master. [Xem cách canh lời với Whisper.cpp](whisper-lyrics-alignment.md). Timing JSON có dạng sau.

```json
[
  {"start": 0.5, "end": 2.0, "text": "Night lights, keep moving"},
  {"start": 2.4, "end": 4.8, "text": "Hear the city glow"}
]
```

Lưu timing đã rà thành `lyrics-timing.json`. Dựng phụ đề và chọn mốc preview nằm trong bài.

```bash
python3 "$skill/scripts/build_lyrics.py" \
  --timing-json lyrics-timing.json --title "City Glow" \
  --landscape-out lyrics-16x9.ass --portrait-out lyrics-9x16.ass --report lyrics.qa.json

python3 "$skill/scripts/build_preview_pack.py" \
  --project render-project --start 0 --out preview \
  --lyrics-landscape lyrics-16x9.ass --lyrics-portrait lyrics-9x16.ass
```

Nghe và xem preview trước khi render. Sau khi người dùng xác nhận từng phần, ghi nhận bốn gate `audio`, `lyrics`, `visualLandscape` và `visualPortrait` theo [hướng dẫn duyệt](approval-release-workflow.md). Dùng đúng tệp đã được xem hoặc nghe làm bằng chứng.

```bash
python3 "$skill/scripts/approval_gate.py" \
  --manifest render-project/approval-manifest.json check

python3 "$skill/scripts/build_pack.py" \
  --project render-project --full-portrait --no-shorts \
  --lyrics-landscape lyrics-16x9.ass --lyrics-portrait lyrics-9x16.ass \
  --lyrics-report lyrics.qa.json --out release
```

Đầu ra gồm hai MP4 30 fps, manifest và số đo kiểm tra. Với audio visualizer, chọn `OFFICIAL AUDIO` ở bước tạo project và bỏ các tham số `--lyrics-*`. Khi muốn thêm QR vào outro ngang, đưa PNG đã tạo của bạn qua `--qr-signature` và URL mà QR phải mở qua `--youtube-url`.
