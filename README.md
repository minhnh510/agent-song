# Agent Song Tutorial

Skill mình dùng để lên ý tưởng, viết lời và chuẩn bị prompt Styles cho Suno. Bạn có thể đưa ý tưởng của mình vào, tạo vài bản thử, rồi dùng phản hồi ở từng đoạn để sửa lời hoặc cách phối.

## Cài trong Codex

Clone repo vào thư mục skill của bạn.

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/minhnh510/agent-song-tutorial.git ~/.agents/skills/agent-song-tutorial
```

Nếu dùng **Code → Download ZIP** trên GitHub, giải nén và đặt thư mục `agent-song-tutorial` vào `~/.agents/skills/`. Thư mục cần có `SKILL.md` ngay bên trong. Codex đọc skill cá nhân từ `~/.agents/skills/`. [Hướng dẫn cài skill của OpenAI](https://developers.openai.com/api/reference/cli#use-the-cli-from-a-coding-agent)

## Thử với một ý tưởng

Mở Codex rồi gửi prompt này. Thay chủ đề và thể loại bằng ý tưởng của bạn.

> Dùng $agent-song-tutorial để viết lời tiếng Anh cho một bài slap house về chuyện ai nói gì cứ nói, mình lo việc của mình. Giữ hook “DO YOU! I DO ME!”. Trả riêng Lyrics và Styles để mình dán vào Suno.

Sau khi nghe bản thử, gửi lại nhận xét cụ thể. Ví dụ, “Ở 0:32, giọng dày quá. Giữ nguyên lời và nhịp, chỉ sửa Styles để giọng gần mic hơn.”

Bạn có thể đưa [SKILL.md](SKILL.md) cùng [các tài liệu mẫu](references/) cho Claude hoặc Gemini đọc để áp dụng quy trình tương tự.

## Có gì trong repo

- [Quy trình dùng agent làm nhạc](SKILL.md)
- [Mẫu brief, prompt và phản hồi sau khi nghe](references/prompts.md)
- [Hướng dẫn dựng motion graphic](references/motion-video.md) và [script nối đoạn nhạc vào cuối video](scripts/append-showcase.py)

Phần viết prompt dùng được ngay. Script nối video cần Python 3, FFmpeg và ffprobe.
