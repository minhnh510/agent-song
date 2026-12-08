---
name: noctimile-video-series
description: Tạo Hot Master từ audio nguồn, đồng bộ lyric và dựng music video full track 16:9/9:16 theo workflow NOCTIMILE. Dùng khi người dùng muốn làm master từ WAV hoặc FLAC, dựng MV nhạc có lời hoặc audio visualizer, xem preview, hoặc chuẩn bị gói phát hành.
---

# NOCTIMILE Video Series

Tạo Hot Master, preview nghe và nhìn, hai MP4 full track, cùng các tệp cần để phát hành. Dùng audio, logo và hình nền người dùng cung cấp hoặc cho phép dùng. Phần hướng dẫn Suno là tùy chọn khi dự án bắt đầu từ ý tưởng.

## Đầu vào và master

- Nhận tên bài, audio WAV/FLAC, lời đã chốt nếu có, tên nghệ sĩ, nền 16:9 và 9:16, cùng logo vuông từ 720 × 720 px. Dùng một thư mục riêng cho bài đang làm.
- Giữ audio nguồn. Dùng `scripts/create_hot_master.py` để đo đầu vào, tăng hoặc giảm gain và giới hạn đỉnh nhẹ. Giao WAV stereo 24-bit ở 48 kHz và báo cáo đo đầu ra. Mặc định −9 LUFS ±0,7, true peak ≤ −0,9 dBTP. Nếu báo cáo fail, đọc số đo và kiểm lại nguồn trước khi thay gain.
- Nếu người dùng cần prompt Suno, xem [hướng dẫn viết Styles](references/suno-style-prompt.md). Giao Lyrics và Styles riêng. Chỉ tải hoặc tạo bài trong tài khoản khi yêu cầu cho phép và công cụ có quyền truy cập.

## Canh lời và dựng

1. **Tạo project.** Chạy `scripts/create_project.py` với đúng bản Hot Master, nền từng tỷ lệ và logo nghệ sĩ. Watermark và QR outro là tùy chọn, dùng hình của người dùng. Xem [hệ hình ảnh](references/visual-system.md) và [quy trình footage/Fusion/Live2D](references/hybrid-background-pipeline.md) khi cần dựng nền nâng cao.
2. **Đồng bộ lời.** Với lyric video, giữ nguyên lời đã duyệt. Dùng [Whisper.cpp](references/whisper-lyrics-alignment.md) làm bằng chứng thời gian, rà lại những câu khó, rồi dùng `scripts/build_lyrics.py` để xuất ASS cho cả hai tỷ lệ. Xem [schema và kiểm tra lyric](references/lyrics-native60-qa.md). Với video chỉ nhạc, chọn `OFFICIAL AUDIO`.
3. **Giao preview.** Dùng `scripts/build_preview_pack.py` để xuất bản nghe và hai đoạn xem. Chọn đoạn có đủ chữ, chuyển động và một điểm nhấn music. Ghi nhận duyệt đúng bản trong manifest theo [quy trình duyệt](references/approval-release-workflow.md). Chạy `scripts/approval_gate.py … check` trước khi dựng full track.
4. **Dựng bản đầy đủ.** Dùng `scripts/build_pack.py --full-portrait --no-shorts` để xuất 1920 × 1080 và 1080 × 1920. Truyền hai tệp ASS và báo cáo lyric khi có. Mặc định 30 fps, H.264 và AAC stereo. Chỉ cắt Discovery Shorts khi được yêu cầu. Bản 60 fps do script này xuất là nội suy. [Thông số kiểm tra FPS](references/lyrics-native60-qa.md)
5. **Rà tệp và hoàn thiện gói.** Chạy `scripts/qa_video.py` trên từng MP4, mở khung đầu, giữa và gần cuối từ tệp xuất. Rà lời, độ đọc, bố cục và đúng bản âm thanh. Nếu cần thumbnail, cover và metadata, dùng [quy trình gói phát hành](references/release-artwork-metadata.md).

Khi giao, nêu tệp master nào được dùng, tỷ lệ video, FPS và phần đã kiểm. Chỉ đăng lên kênh khi người dùng yêu cầu.
