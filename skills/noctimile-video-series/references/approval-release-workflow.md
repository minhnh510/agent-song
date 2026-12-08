# Approval-Gated Release Workflow

Áp dụng cho mọi yêu cầu “sản xuất trọn gói”, “video tiếp theo” hoặc khi user yêu cầu xem trước.
Không xem lời khen, “tiếp tục”, hoặc duyệt một artifact là phê duyệt artifact khác.

## 1. Chốt brief

Ghi rõ:

- track, lyrics canonical, city/theme, background và logo;
- FPS đích và claim `native-30`, `native-60` hoặc `interpolated-60`;
- YouTube `full-landscape-16x9`;
- vai trò 9:16: `full-portrait-9x16` hay `discovery-short-9x16`.

Nếu user nói “TikTok/Short” nhưng không nói full track hay hook cut, giữ mặc định hiện tại là
full portrait và nêu rõ trong preview handoff. Chỉ tạo discovery Short khi user duyệt hook/duration.

## 2. Gate A — duyệt audio

### Audio user đã cung cấp

1. Giữ file nguồn bất biến; probe codec, duration, sample rate, channels và loudness.
2. Chọn đoạn đại diện có vocal/hook/analyzer activity rõ.
3. Xuất `audio-preview.m4a` 30–45 giây để nghe nhanh; đây là audition copy, không phải master.
4. Giao file nghe được và QA facts. Chỉ khóa Gate A khi user duyệt rõ audio/revision đó.
5. Ghi artifact path và SHA-256 bằng `scripts/approval_gate.py`.

### Audio cần tạo bằng Suno

1. Giao title, lyrics và style prompt trước. Đọc [suno-style-prompt.md](suno-style-prompt.md), đếm
   exact final string bằng `scripts/count_prompt_chars.py`, báo số ký tự; prompt style tối đa 1.000
   ký tự và target 850–950 ký tự.
2. Không bấm Create cho tới khi user duyệt prompt và xác nhận rõ việc dùng credit.
3. Tải đủ hai WAV lossless, giữ bất biến, probe và giao cả hai để nghe.
4. Không tự chọn thay user. Gate A chỉ pass khi user chỉ rõ version được duyệt.

Approval audio không đồng nghĩa lyrics đã duyệt. Với lyrics video, Gate lyrics phải khóa riêng bằng
`lyrics-source.txt` hoặc artifact canonical tương đương. Whisper/ASR không được thay canonical
wording. Trước full render, Gate lyrics còn phải có timing coverage đã review cho 100% display
lines; xem [whisper-lyrics-alignment.md](whisper-lyrics-alignment.md).

## 3. Gate V — duyệt visual

Chỉ dựng visual bằng audio đã duyệt để analyzer phản ứng đúng track:

1. Render hai MP4 cùng đoạn đại diện, mặc định 15 giây:
   - 16:9 có đúng title, logo, Neon Energy Ring, lyrics, progress, watermark và QR policy.
   - 9:16 có đúng mobile safe zone và vai trò platform đã chốt.
2. Preview dùng đúng FPS đích; có thể giảm bitrate nhưng không giảm temporal fidelity hoặc render
   half-resolution rồi upscale.
3. Giao hai MP4, hai poster, hai contact sheet và `preview-qa.json`.
4. Nếu user sửa, xuất folder `preview-vN`; giữ revision cũ bất biến và quay lại Gate V.
5. Khóa `visualLandscape` và `visualPortrait` riêng. Một layout được duyệt không tự duyệt layout kia.

Lệnh chuẩn:

```bash
python3 "<skill-dir>/scripts/build_preview_pack.py" \
  --project "/absolute/render-project" \
  --start 42.5 --video-duration 15 --audio-duration 45 \
  --lyrics-landscape "/absolute/render-project/alignment/lyrics-16x9.ass" \
  --lyrics-portrait "/absolute/render-project/alignment/lyrics-9x16.ass" \
  --out "/absolute/render-project/previews/preview-v1"
```

Ghi approval chỉ sau câu xác nhận rõ:

```bash
python3 "<skill-dir>/scripts/approval_gate.py" \
  --manifest "/absolute/render-project/approval-manifest.json" \
  approve --gate audio --artifact "/absolute/preview-v1/audio-preview.m4a" \
  --note "User explicitly approved this audio revision"
```

Lặp cho `lyrics`, `visualLandscape`, `visualPortrait`, rồi chạy `check`.

## 4. Full build

Chỉ bắt đầu khi `approval_gate.py ... check` pass. Full render không được dùng background, audio,
lyrics hoặc layout khác artifact đã duyệt nếu chưa quay lại gate liên quan.

Tạo:

- YouTube full 16:9 lyrics master;
- 9:16 master theo role đã duyệt;
- ImageGen thumbnail `1280x720` và test `256x144`;
- ImageGen cover art vuông `3000x3000` ở PNG + JPEG;
- transcript/subtitle source;
- manifest, visual/technical/artwork QA, checksums;
- upload package: title chính + hai biến thể, description, hashtags, tags, pinned comment,
  platform caption, playlist/Category `Music`/language/audience và upload checklist.

ImageGen chỉ tạo hero artwork sạch không chữ/logo/UI; ghép typography và logo deterministic từ
asset đã duyệt. Không dùng crop thumbnail làm cover vuông. Tags không quá 500 ký tự và không trộn
với hashtags. Chi tiết nằm trong [release-artwork-metadata.md](release-artwork-metadata.md).

## 5. QA và handoff

- Decode full file; xác nhận duration, resolution, FPS, frame count, video/audio duration và black tail.
- Mở bằng mắt frame intro, hook, lyric transition, bridge/final chorus và outro ở cả hai layout.
- Xác nhận lyrics không double/overlap; logo/title không răng cưa; analyzer không che text.
- QR chỉ ở 15 giây outro landscape; không QR trong portrait/Short.
- Thumbnail đọc rõ ở `256x144`, JPG dưới `2 MB`; cover đúng `3000x3000`.
- Category là `Music`; Tags có 15–25 mục, tổng không quá 500 ký tự.
- Giao release folder với đường dẫn tuyệt đối và nói rõ chưa upload.
- Chỉ upload/schedule/publish khi user yêu cầu rõ; dừng nếu CAPTCHA, 2FA, consent hoặc UI mơ hồ.
