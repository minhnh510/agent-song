# NOCTIMILE visual system

## North star

Video phải có cảm giác lái xe đêm điện ảnh, nhận ra ngay khi lướt feed. Chuyển động phục vụ bài nhạc, không biến thành demo spectrum hoặc festival visual.

## Phạm vi

- NOCTIMILE: skyline/road/night city, logo trung tâm, analyzer và music UI.
- Không dùng phòng ngủ, nhân vật, mèo, cây đung đưa, tuyết ngoài cửa sổ hoặc loop ambience của Cozy Cities.
- Background sạch: không chữ, logo, waveform, equalizer, player UI hoặc border được bake vào ảnh.

## Palette và chiều sâu

- Nền navy gần đen `#02030c`, tránh black phẳng.
- Trái cyan `#00dcff` → electric blue `#246dff`.
- Phải hot magenta `#ff3fc8` → violet `#a32cff`.
- Title trắng → lavender; điểm nhấn coral/pink.
- Chiều sâu: sky → skyline → reflections/road → logo/analyzer → typography/lyrics → progress/watermark/QR.

## Background

- Landscape `16:9`: upper 38–42% tối và thoáng; skyline ngang; vanishing point gần giữa.
- Portrait `9:16`: upper 40–44% thoáng; skyline ở vùng giữa; giữ một vùng trống cho logo/analyzer và một vùng riêng cho lyrics.
- Background không tự chứa vòng tròn/portal lớn phía sau logo. Analyzer phải là vòng duy nhất người xem đọc như một chủ thể.
- Với lyrics/full-track cinematic, không chạy road dashes hoặc hiệu ứng trượt trên mặt đường mặc định. Background drift dưới `0.2%`, scale tối đa khoảng `1.006`.
- Dùng ảnh nền do người dùng cung cấp, với layout riêng cho khung ngang và dọc.

Prompt khung:

> Original premium synthwave night-drive background for the NOCTIMILE music series, [CITY] skyline, dark navy night sky, cyan lighting on the left and magenta lighting on the right, wet reflective surfaces, cinematic depth, crisp architecture, sophisticated album-art finish. Leave the upper [40%] and central analyzer zone clean. No text, logo, circle, portal, waveform, equalizer, player UI, or border.

## Typography

- Eyebrow: `NOCTIMILE • OFFICIAL AUDIO|LYRICS • NIGHT DRIVE SERIES`, uppercase, tracking rộng.
- Title mặc định là plate hai tầng nếu tên có từ hai từ trở lên: phần trước nhỏ hơn/tracking rộng; hero word cuối lớn, trắng-lavender, neon outline rất mảnh.
- Preset mặc định: `Brush Glitch Neon - Readable Demi Italic`. Dùng Demi Bold Italic hoặc brush có lòng chữ mở, silhouette rõ; không dùng Black/Heavy khiến `CITIES`, `MILE` hoặc chữ hẹp dính thành khối.
- Glitch chỉ là accent line/particle ở ngoài hoặc sau glyph. Không cắt, smear hoặc nhân đôi mặt chữ chính.
- Outline ở Full HD khoảng 1–2 px; glow mềm, alpha thấp. Ở preview scale 25%, hero word vẫn phải đọc ngay, không cần phóng to.
- Glow title tạo từ một alpha mask bị blur. Không render hai event/text layer sắc nét cùng nội dung.
- Title tối đa hai dòng portrait khi có thể, luôn nằm ở nửa trên và cách analyzer tối thiểu 24–32 px.
- Subtitle/city: magenta, tracking rộng. Genre line tối đa ba nhãn ngắn.
- Collapse whitespace trước khi đo. Tracking áp dụng trong từ; word gap đo riêng khoảng 20–25% bề rộng `M`, không dùng double-space.
- Khi vẽ từng glyph, tạm đặt `textAlign=left`; không center từng ký tự. Quy tắc này tránh lỗi khoảng cách quanh chữ hẹp như `I`.

## Neon Energy Ring

- 192 bands quanh logo; analyzer cách viền logo 12–16 px.
- Logo nominal: 340 px landscape, 360 px portrait.
- Peak trái/phải 90–105 px; peak trên/dưới 55–65 px để không chạm title/lyrics.
- Bốn lớp:
  1. crisp spectrum core cyan–magenta;
  2. white/violet hot-edge theo treble;
  3. glow trail trễ nhẹ, alpha thấp;
  4. bass shockwave bung ra rồi fade nhanh theo kick.
- Bass 35–180 Hz scale cả cụm 6–8%; mid điều khiển bar; treble điều khiển hot-edge/shimmer.
- Temporal blend ba frame; spatial averaging khoảng bốn band. Bar phải thay đổi thật, không chỉ tăng glow.
- Không phục hồi portal hoặc vòng tròn ngoài cỡ lớn. Logo là tâm duy nhất.
- Strong Cinematic: sáng, rõ nhịp, không flash trắng hoặc bloom cháy.

## Render fidelity

- Canvas/scene compositing phải đúng kích thước delivery: `1920x1080` hoặc `1080x1920`, `dynamicRenderScale: 1.0`.
- Không render title/logo/analyzer ở half-resolution rồi upscale. Nếu cần proxy nhanh, chỉ dùng cho timing smoke test và không dùng để duyệt độ nét.
- Logo trung tâm là raster vuông tối thiểu `720x720` cho target 340–360 px; ưu tiên nguồn 2x–4x, giữ aspect ratio và crop bằng circular mask ở native canvas.
- Bật image smoothing chất lượng cao khi downscale. Không blur logo để giả glow; glow/analyzer nằm ở layer riêng, mặt logo phải giữ cạnh sắc và chi tiết nội bộ rõ.
- QA độ nét bằng crop 100% của logo, đường chéo chữ `N`, vòng neon và title; reject nếu có răng cưa, halo đục hoặc resampling blur.

## Lyrics

- Không hiện `[Intro]`, `[Build]`, tên vocalist hoặc chỉ dẫn biểu diễn.
- Mỗi thời điểm tối đa một lyric line nhìn thấy. Không tạo `LyricGlow` và `LyricMain` cùng text; dùng outline/shadow trong cùng style/event.
- Default window: start `-40 ms`, end `+160 ms`, clamp trước line sau `60 ms`. Sau rounding ASS vẫn phải có gap và `maxSimultaneousLines=1`.
- Landscape bottom margin khoảng 170 px; portrait khoảng 330 px, sau đó tinh chỉnh theo progress bar/background.
- Lyric phải cách title, analyzer và progress tối thiểu 24–32 px ở mọi transition frame.
- Với retrofit từ master đã duyệt, replacement mask cho eyebrow phải bám đúng bounding box chữ cũ với 2–4 px padding. Landscape/portrait đo riêng; reject nếu mask chạm title hoặc đọc như một panel đen mới.

## Progress timer

- Preset mặc định: `Neon Telemetry - Label Free`; panel tối trong suốt, viền cyan–magenta tinh tế, bar mảnh và marker diamond/hot point.
- Thanh nền có tương phản đủ trên road/reflection nhưng không thành hộp đen nặng.
- Ba tín hiệu số bắt buộc: `0:00` cố định ở đầu, chip `m:ss / total` bám marker, total cố định ở cuối.
- Không in literal `START`, `END`, `CURRENT`; ý nghĩa phải tự rõ từ vị trí và số thời gian.
- Clamp chip trong hai đầu bar; marker và chip phải bám timestamp thật, không che số đầu/cuối ở 0% hoặc 100%.
- Landscape baseline khoảng 91–92% chiều cao; portrait khoảng 90–91%, nhưng không đi vào native mobile UI zone.
- Marker/chip chuyển động từ timestamp thực; không nhảy theo frame decode hoặc duration làm tròn sai.

## Branding và safe zones

- Nội dung quan trọng trong 80% chiều ngang portrait; không đặt text sát 8% mép trên/dưới.
- Watermark góc trên-phải: 72–90 px landscape, 80–96 px portrait tùy layout.
- QR signature: chỉ 15 giây outro landscape, fade nhẹ, ở trên progress bar và quét đúng URL sau encode.
- Full portrait và Shorts không QR.

## QA checklist

- Title đọc rõ ở thumbnail; `NOCTIMILE` đúng chính tả.
- Hero word không quá dày, không bị glitch phá nét; logo/analyzer sắc ở crop 100%, không upscale từ half-resolution.
- Analyzer không che title/logo/lyrics; bar phản ứng rõ giữa low/high beat.
- Không double lyric, overlap, flicker, banding, clipping hoặc bloom cháy trắng.
- Progress đọc được `0:00`, `m:ss / total` và total ở đầu, giữa, cuối; không có chữ `START`, `END`, `CURRENT`.
- Full/portrait/Shorts dùng cùng font, palette, background language và progress style.
- MP4 H.264 High, `yuv420p`, AAC stereo 48 kHz, CFR đúng FPS.
- Full đúng duration; Short đúng 20 giây.
- Native 60: frame count xấp xỉ `round(duration*60)`, không adjacent repeats; không dùng nội suy rồi gắn nhãn native.
- QR detector: giữa landscape không QR; outro landscape đúng URL; portrait và Shorts không QR.
- Retrofit lyrics: canonical text giữ nguyên, header cũ không bleed, title không bị mask cắt, audio elementary-stream MD5 trùng master và output final không còn hậu tố `.rendering`.
