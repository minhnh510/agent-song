# Video motion graphic hướng dẫn làm nhạc

## Dựng và rà

- Dẫn bằng một đoạn hook, sau đó minh họa brief, prompt, Lyrics/Styles, thao tác trên Suno và một lần sửa sau khi nghe. Gắn nhãn các ví dụ giả lập. Dùng đồ họa chữ, thẻ nhập và sóng âm. Dùng quay màn hình nếu người dùng yêu cầu hoặc chi tiết thao tác thực sự cần thiết.
- Viết lời dẫn nói được. Thu hoặc tổng hợp theo đoạn trọn ý để giữ nhịp câu. Tên bài và sản phẩm khó phát âm có thể hiện trên hình. Tách chỉnh nhịp đọc khỏi chỉnh cao độ. Nếu dùng giọng cá nhân, lấy đúng mẫu được cho phép và ghi rõ đó là lời thu trực tiếp hay lời tổng hợp.
- Canh phụ đề theo phần tiếng đã duyệt, chừa vùng giao diện nền tảng nếu đăng dọc. Với A/B, giữ cùng đoạn nhạc và cùng mức nghe. Cuối video có thể phát 20–30 giây master khi thời lượng chưa được chỉ định. Tránh đặt lời dẫn đè lên đoạn nghe. Nếu bài có đoạn vào điệp khúc rõ, cho nghe cả chỗ chuyển và một phần điệp khúc.
- Mở khung đầu, điểm vào đoạn nghe và khung cuối từ chính tệp đã encode. Kiểm tra phát đủ tiếng và hình, chữ đọc được, thời lượng sai lệch tối đa một khung hình ở mốc cắt, đuôi nhạc kết tự nhiên và không có khoảng đen. Khi giao, ghi mốc bắt đầu đoạn nghe để người xem tua thẳng tới đó.

## Nối đoạn nghe bằng script

Cần Python 3 và FFmpeg có `libx264` cùng `ffprobe` trong PATH. Đầu vào là MP4 hướng dẫn đã có hình và tiếng, cùng bản master. Chọn mốc tính từ đầu bản master, đơn vị giây. `--visual` nhận video minh họa riêng đã render đủ thời lượng. Khi bỏ tham số này, script giữ một khung hình cuối của phần hướng dẫn.

```bash
python3 scripts/append-showcase.py \
  --video huong-dan.mp4 --master bai-hat.flac \
  --start 32 --duration 25 --visual phan-nghe.mp4 \
  --output huong-dan-day-du.mp4
```

Chỉ dùng `--trim-end` nếu cần bỏ đoạn teaser cũ trước khi nối. Script kế thừa kích thước và FPS của video hướng dẫn, căn hình minh họa vào khung, dùng tiếng từ master trong đoạn nghe và thêm fade nhẹ ở hai đầu. Điều chỉnh `--gain-db` theo mức nghe mong muốn rồi rà lại tệp xuất. Dùng đường dẫn MP4 mới cho mỗi lần xuất.
