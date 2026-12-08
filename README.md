# NOCTIMILE Video Series

Skill tạo **Hot Master và music video full track**, dựa trên quy trình sản xuất của NOCTIMILE. Đưa vào audio gốc, lời, logo và hình nền của bạn để tạo WAV master, canh lời, xem preview rồi xuất MV ngang 16:9 và dọc 9:16.

**Video tham khảo** · [I Do Me](https://www.youtube.com/watch?v=X3oANA3RrvA) · [What You Need](https://www.youtube.com/watch?v=dy1-aaVKcYM)

## Bắt đầu với Codex, Claude Code hoặc Gemini CLI

Tải repo bằng **Code → Download ZIP** hoặc dùng Git.

```bash
git clone https://github.com/minhnh510/agent-song.git
```

Sao chép cả thư mục [`skills/noctimile-video-series`](skills/noctimile-video-series/) vào thư mục skill của công cụ bạn dùng. Giữ nguyên cấu trúc bên trong.

| Công cụ | Thư mục skill cá nhân | Cách gọi |
| --- | --- | --- |
| Codex | `~/.agents/skills/` | `$noctimile-video-series` |
| Claude Code | `~/.claude/skills/` | `/noctimile-video-series` |
| Gemini CLI | `~/.gemini/skills/` | Yêu cầu dùng skill `noctimile-video-series` |

[Tài liệu Codex](https://developers.openai.com/api/reference/cli#use-the-cli-from-a-coding-agent) · [Claude Code](https://code.claude.com/docs/en/skills) · [Gemini CLI](https://geminicli.com/docs/cli/using-agent-skills/)

Trong giao diện chat Claude hoặc Gemini, bạn có thể đưa [SKILL.md](skills/noctimile-video-series/SKILL.md) và repository cho agent đọc. Các bước render chạy ở môi trường có đủ công cụ bên dưới.

### Prompt dùng thử

> Dùng skill noctimile-video-series với WAV, lời bài hát, logo và ảnh nền mình gửi. Tạo Hot Master, canh lyric rồi cho mình xem preview ngang và dọc trước khi render full track 16:9 và 9:16.

### Công cụ cần có

- Python 3.10+, Node.js 22.12+ và npm.
- FFmpeg có `libx264`, `libvpx-vp9` và `ffprobe` trên PATH. Lyric video cần bản FFmpeg có filter `ass` của libass. Có thể kiểm tra bằng `ffmpeg -filters`.
- Chrome hoặc Chromium. Dùng biến `CHROME_PATH` để chỉ đường dẫn executable nếu browser cài ở vị trí khác.
- Tùy chọn theo nhu cầu. Whisper.cpp cho canh lời từ audio, Pillow cho title plate và OpenCV Python để quét kiểm tra QR outro.

## Luồng chạy

| Bước | Script |
| --- | --- |
| Đo nguồn và xuất Hot Master 24-bit | [create_hot_master.py](skills/noctimile-video-series/scripts/create_hot_master.py) |
| Tạo project và cấu hình logo, nền, tên nghệ sĩ | [create_project.py](skills/noctimile-video-series/scripts/create_project.py) |
| Từ timing JSON sang phụ đề cho hai tỷ lệ | [build_lyrics.py](skills/noctimile-video-series/scripts/build_lyrics.py) |
| Xuất preview nghe và nhìn | [build_preview_pack.py](skills/noctimile-video-series/scripts/build_preview_pack.py) |
| Ghi và kiểm tra xác nhận duyệt | [approval_gate.py](skills/noctimile-video-series/scripts/approval_gate.py) |
| Dựng hai MV full track và xuất báo cáo | [build_pack.py](skills/noctimile-video-series/scripts/build_pack.py) |

Bắt đầu từ [SKILL.md](skills/noctimile-video-series/SKILL.md) hoặc [hướng dẫn chạy bằng terminal](skills/noctimile-video-series/references/quickstart.md). Repo cung cấp công cụ và tài liệu. Bạn cung cấp nhạc nguồn và hình ảnh cho bài của mình.
