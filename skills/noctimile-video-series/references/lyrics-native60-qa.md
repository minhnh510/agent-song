# Lyrics, native 60 FPS và QA contract

## Timing input

`scripts/build_lyrics.py` nhận JSON array hoặc object có key `lines`/`lyrics`. Mỗi item:

```json
{
  "start": 21.84,
  "end": 23.42,
  "text": "Streetlights blur",
  "type": "lyric"
}
```

`type` chỉ nhận `lyric` hoặc `signature`. Section labels phải bị loại khỏi payload trước khi build. Timestamp phải được align bằng nghe/ASR và review các vùng nối, không suy ra đều từ toàn bộ đoạn lời.

## Alignment contract

- Lưu nguyên văn user cung cấp vào `alignment/lyrics-source.txt`; đây là canonical text.
- ASR chỉ dùng để tìm timestamp. Không thay từ, rút gọn hoặc sửa grammar theo transcript model.
- Chạy `scripts/transcribe_whisper_cpp.py` trên mix trước theo
  [whisper-lyrics-alignment.md](whisper-lyrics-alignment.md). Nếu whisper vocal, radio static hoặc
  nhạc che vocal, repair theo segment với canonical prompt; nếu vẫn sai, tách vocal stem (ví dụ
  Demucs) rồi align lại trên stem.
- Reject transcript lặp, fake outro/call-to-action, text ngoài canonical source hoặc text kéo dài
  qua vùng không có vocal. Không lấy ASR confidence làm bằng chứng duy nhất.
- Review thủ công ít nhất: signature đầu/cuối, line đầu mỗi section, hai transition gần nhau, chorus đầu/cuối và outro.
- Lưu kết quả ở `alignment/lyrics-timing.json`; mỗi line phải truy được về canonical text và có `start`, `end`, `text`, `type`.
- Full render chỉ pass khi mọi canonical display line xuất hiện đúng một lần và không còn vùng
  vocal chưa được map/review. Preview có thể dùng subset đại diện đã review đầy đủ.
- Smoke-check frame ở giữa line và hai phía transition khoảng 80 ms. Không kết luận timing đúng chỉ từ ASR confidence.

## Single-event lyric invariant

1. Sort theo `start`.
2. Reject `start >= end`, text trống và line source overlap.
3. Mặc định `displayStart = max(0, start - 0.04)`.
4. `displayEnd = min(end + 0.16, nextStart - 0.06)`.
5. Quantize đến centisecond ASS.
6. Quét lại event đã quantize. Điều kiện pass: `overlapCount = 0`, `maxSimultaneousLines = 1`.

Không tạo hai Dialogue event `Glow`/`Main`. Outline, shadow và fade thuộc cùng style/event.

## Title plate

`scripts/build_title_plate.py` tự tách hero word cuối. Có thể override bằng `--eyebrow` và `--hero`. Output là PNG alpha full-frame để overlay không thay đổi layout nền.

- Eyebrow: cyan→magenta, nhỏ, tracking rộng.
- Hero: white→lavender, outline cyan/magenta mảnh; mặc định readable Demi Bold Italic/controlled brush, không Black/Heavy.
- Glow: blurred alpha mask, restrained; không có duplicate sharp face.
- Glitch là accent ngoài glyph, không phá readability. Reject nếu hero không đọc rõ ở 25% preview scale.
- Dùng font local có license phù hợp; script mặc định thử Avenir Next trên macOS rồi DejaVu Sans trên Linux.

## Native-resolution compositing

- Render scene trực tiếp ở `1920x1080` hoặc `1080x1920` với `dynamicRenderScale: 1.0`.
- Logo nguồn tối thiểu `720x720`; không dùng watermark 150 px làm center logo final.
- Downscale logo một lần bằng high-quality smoothing. Giữ mặt logo sắc; glow, shockwave và spectrum ở layer riêng.
- Proxy half-resolution chỉ được dùng để kiểm tra timing, không dùng làm final hoặc duyệt sharpness.

## Native 30 QA contract

Nếu manifest ghi `frameGeneration: native-render` ở 30 FPS, mỗi frame phải được sample tại `frameIndex / 30`, CFR `30/1`, frame count trong tolerance một frame và `adjacentRepeatCount = 0`. Chạy repeat scan mặc định của `qa_video.py`, nhưng không dùng `--require-native-motion`; flag đó hiện kiểm tra riêng claim `60/1`.

## Native 60 render contract

Một video chỉ được ghi `frameGeneration: native-render` khi:

- analyzer được sample/render tại `frameIndex / 60`, không render 30 rồi nhân đôi/interpolate;
- motion/background/particles/timer cũng nhận timestamp 60 Hz;
- CFR `60/1`, frame count `round(duration*60)` trong tolerance một frame;
- full decode pass và `adjacentRepeatCount = 0` từ frame hash scan;
- manifest ghi engine, analysis FPS, render FPS và frame generation rõ ràng.

Browser `captureStream`/MediaRecorder có thể giữ timeline real-time nhưng không phải bằng chứng native60. Pipeline hiện tại của `build_pack.py` cố ý ghi `minterpolate-blend` khi delivery là 60 FPS.

## Neon Energy Ring defaults

```json
{
  "bands": 192,
  "frequencyHz": {"bass": [35, 180], "main": [120, 6500], "treble": [3500, 15000]},
  "temporalBlendFrames": 3,
  "spatialAverageBands": 4,
  "logoGapPx": [12, 16],
  "horizontalPeakPx": [90, 105],
  "verticalPeakPx": [55, 65],
  "bassScale": [1.0, 1.08],
  "layers": ["core", "hot-edge", "trail", "shockwave"]
}
```

## Required smoke frames

- Ba vùng nhạc có energy khác nhau: groove/build, break/low energy, final drive/drop.
- Mỗi layout: trước transition 80 ms, giữa line và sau transition 80 ms cho ít nhất hai cặp lyric liền nhau.
- Start, midpoint, outro và last decoded frame.

Kiểm tra trực quan analyzer/title/lyrics/progress, sau đó chạy metadata/decode/frame-count/repeat QA. QR là QA riêng sau encode.

## Approved-master lyrics retrofit

Dùng khi visual master đã được duyệt và mục tiêu là thêm lyrics mà không thay đổi motion/effect:

1. Giữ master gốc và tạo output mới; không overwrite.
2. Burn một ASS duy nhất chứa replacement header và single-event lyrics.
3. Nếu master ghi `OFFICIAL AUDIO`, đo chính xác vùng glyph trên frame gốc. `drawbox`/mask chỉ phủ glyph với 2–4 px padding; cấu hình landscape và portrait riêng. Frame test phải chứng minh title không bị crop và mask không tạo panel đen quá cỡ.
4. Encode video một lần ở native dimensions, H.264 High, `yuv420p`, CFR; dùng `-c:a copy` và `+faststart`.
5. Ghi ra file tạm `.rendering.mp4`. Chỉ rename final sau visual QA, full decode, frame count và audio hash pass.
6. So elementary audio hash bằng `ffmpeg -map 0:a:0 -c copy -f hash -hash md5 -`; input/output phải trùng.
7. QR detector phải trả rỗng ở midpoint landscape, đúng URL ở outro landscape và rỗng ở outro portrait.

Nếu source renderer còn đầy đủ và cần thay đổi bố cục, render lại từ source thay vì retrofit để tránh thêm một thế hệ encode video.

## Manifest schema 3.2 minimum

```json
{
  "schemaVersion": "3.2",
  "status": "pass",
  "contentMode": "noctimile-night-drive",
  "designRevision": "V4-final-lyrics",
  "render": {
    "engine": "native-frame-renderer",
    "analysisFps": 30,
    "renderFps": 30,
    "frameGeneration": "native-render",
    "dynamicRenderScale": 1.0,
    "interpolation": false,
    "analyzerPreset": "Neon Energy Ring - Strong Cinematic",
    "titlePreset": "Brush Glitch Neon - Readable Demi Italic",
    "progressPreset": "Neon Telemetry - Label Free"
  },
  "lyrics": {
    "mode": "single-line-synced",
    "sectionLabelsDisplayed": false,
    "overlapCount": 0,
    "maxSimultaneousLines": 1,
    "timingSource": "/absolute/project/alignment/lyrics-timing.json",
    "qaReport": "/absolute/project/alignment/lyrics-qa.json"
  },
  "qrPolicy": {
    "landscapeFullTrack": "outro-only",
    "portraitFullTrack": "removed",
    "shorts": "removed"
  }
}
```

Manifest thực tế phải bổ sung `lineCount` bằng số line canonical của bài, không dùng một giá trị cố định giữa các release.
