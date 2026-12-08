---
name: agent-song-tutorial
description: Viết brief, lời và prompt Styles cho Suno bằng Claude, Codex hoặc Gemini. Dùng khi người dùng muốn hướng dẫn làm nhạc với agent, sửa lời hoặc style qua các vòng nghe thử, hoặc dựng video motion graphic minh họa từ một bài nhạc có sẵn.
---

# Làm nhạc với agent

Bắt đầu từ mục tiêu người dùng đang cần. Nếu đã có bài hát, đọc tên bản, ghi chép và âm thanh được cung cấp trước khi mô tả quá trình. Nếu người dùng chỉ cần lời hoặc prompt, dừng khi đã giao phần đó.

## Từ ý tưởng đến bản chọn

1. **Viết brief.** Lấy chủ đề, ngôn ngữ, thể loại, cảm xúc, độ dài mong muốn và câu hook cần giữ. Một agent là đủ. Trên chat, dùng yêu cầu và tệp đính kèm. Trong dự án local, chỉ tên tệp đầu vào và đường dẫn đầu ra.
2. **Tách hai đầu vào.** Trả lời bài hát vào `lyrics.txt` và mô tả âm thanh vào `style.txt`, hoặc hai khối riêng trong chat. Lyrics có cấu trúc phù hợp với bài. Styles mô tả đặc điểm nghe được như groove, giọng, nhạc cụ, khoảng trống, cách vào điệp khúc. Bài đã có giai điệu thì giữ số tiếng và trọng âm ở những câu cần khớp.
3. **Tạo và nghe.** Dùng Custom cho bài mới, hoặc chế độ remix phù hợp nếu có bản gốc được phép sử dụng. Đối chiếu tên trường và khả năng của phiên Suno đang dùng nếu cần thao tác. Khi chưa có quyền truy cập, bàn giao hai đầu vào có thể dán. Giữ rõ tên phiên bản và ID nếu lưu lại bài đã chọn.
4. **Lặp theo nhận xét.** Nghe cùng một đoạn ở các bản. Ghi mốc, phần cần sửa, phần cần giữ và tiêu chí để nghe lại. Sửa ít yếu tố mỗi vòng để biết thay đổi nào có tác dụng. Xem [mẫu prompt và phản hồi](references/prompts.md) khi cần ví dụ.
5. **Bàn giao âm thanh theo phạm vi yêu cầu.** Tải đúng bản đã chọn khi được yêu cầu. Kiểm tra tệp mở và giải mã được, thời lượng và luồng âm thanh khớp phiên bản. Khi làm master, chọn xử lý theo bản nguồn, lưu riêng và đo loudness cùng true peak trên tệp xuất. Với đoạn A/B, lấy cùng mốc trên hai bản và cân âm lượng của chính đoạn so sánh.

## Nếu cần video hướng dẫn

Đọc [quy trình video](references/motion-video.md). Dựng motion graphic quanh một ca thật hoặc ví dụ được ghi rõ. Trình bày yêu cầu gửi agent, đầu ra sẽ chuyển sang Suno và ít nhất một vòng sửa cụ thể. Khi người dùng muốn nghe thành phẩm, để một đoạn nhạc liền mạch sau lời dẫn. Chọn đoạn nhiều thông tin về bài, thường gồm chuyển vào hook hoặc điệp khúc, và điều chỉnh thời lượng theo yêu cầu.
