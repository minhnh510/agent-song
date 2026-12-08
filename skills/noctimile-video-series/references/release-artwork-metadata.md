# Release artwork and metadata contract

Đọc reference này khi tạo hoặc audit thumbnail, cover art, Tags, Category hay upload package.

## 1. ImageGen artwork

Tạo hai hero artwork riêng bằng built-in ImageGen:

- thumbnail hero theo tỷ lệ `16:9`, bố cục mạnh ở kích thước nhỏ;
- cover hero vuông `1:1`, bố cục album độc lập, không crop mù từ thumbnail.

Dùng background/video đã duyệt làm visual anchor. Prompt phải giữ đúng track story, nhân vật,
city, xe, palette cyan–magenta và chất NOCTIMILE nhưng yêu cầu artwork sạch:

- không text, chữ, logo, watermark, QR;
- không waveform, analyzer, portal, progress/player UI hoặc border;
- chừa negative space cho title deterministic;
- giữ mặt nhân vật, chủ thể và điểm nhìn trong safe margin.

Lưu source ImageGen trong `artwork/` cùng prompt cuối. Không để asset chỉ nằm dưới
`$CODEX_HOME/generated_images`.

## 2. Deterministic compositing

Không dùng chữ do ImageGen tự viết làm final. Ghép title/logo đã duyệt bằng Pillow, FFmpeg,
Fusion hoặc compositor deterministic ở đúng kích thước delivery.

### Thumbnail

- Final bắt buộc: `thumbnail-imagegen-1280x720.jpg`.
- Lưu PNG archival khi phù hợp.
- JPEG phải dưới `2 MB`.
- Title đọc ngay tại `256x144`; hero word rõ, không dính nét, sai chữ hoặc răng cưa.
- Gương mặt/chủ thể không bị crop; logo nằm trong safe margin.
- Supporting copy chỉ giữ khi còn đọc được, không cạnh tranh với title.

### Cover art

- Final bắt buộc: `cover-art-imagegen-3000x3000.png`.
- Giao thêm JPEG `3000x3000` để tương thích nền tảng.
- Không dùng analyzer, lyric, progress, QR hoặc video UI trên cover.
- Title, brand và language/version phải đúng chính tả; kiểm tra preview `1000x1000` và icon-size.
- Không upscale nguồn thấp chất lượng đến mức mặt, tóc hoặc cạnh chữ bị mềm/răng cưa.

## 3. YouTube metadata

Category mặc định cho NOCTIMILE music release:

```text
Music
```

Tags là metadata riêng, không trộn với hashtags trong description:

- tối đa `500` ký tự tính cả dấu phẩy và khoảng trắng;
- mục tiêu `350–450` ký tự, khoảng `15–25` tags;
- xếp từ cụ thể đến rộng:
  1. artist + track + version;
  2. language/region + vocal/genre;
  3. night-drive/aesthetic/listening intent;
  4. format như official lyrics hoặc lyrics video;
- không nhồi tên nghệ sĩ/track không liên quan, không lặp biến thể vô ích;
- với bài đa ngôn ngữ, chỉ dùng language tag đúng bản phát hành.

Ví dụ cấu trúc:

```text
NOCTIMILE, <Track>, <Track Version>, NOCTIMILE <Track>, <language> song,
<language> music, <genre>, night drive music, neon night drive,
official lyrics, lyrics video
```

## 4. Package and manifest

Upload package phải ghi rõ:

- thumbnail path;
- cover PNG/JPEG paths;
- Category;
- comma-separated Tags;
- title, description, hashtags, pinned comment, platform caption;
- language, audience, playlist/category lựa chọn khi có;
- trạng thái `not-uploaded` cho tới khi user yêu cầu publish rõ.

Manifest lưu generation method, kích thước, SHA-256 và QA status của artwork. Thêm thumbnail,
cover art và các source canonical vào `CHECKSUMS.sha256`.

## 5. QA

- Mở thumbnail ở `1280x720` và `256x144`.
- Mở cover ở `3000x3000` hoặc crop 100%, rồi xem preview `1000x1000`.
- Xác nhận title/logo đúng chính tả, cạnh sắc, không halo đục.
- Xác nhận không có text giả hoặc watermark lạ từ ImageGen.
- Xác nhận thumbnail JPG dưới `2 MB`, cover đúng square `3000x3000`.
- Đếm Tags và tổng ký tự; reject nếu vượt `500`.
- Validate JSON manifest, chạy checksum verification và đọc lại metadata file trước handoff.
