# Fusion + Live2D + Footage + FFmpeg Background Pipeline

## Mục lục

1. Khi nào dùng pipeline hybrid
2. Asset contract
3. Live2D Cubism
4. Footage thật
5. DaVinci Resolve Fusion
6. Audio-reactive background
7. FFmpeg handoff
8. Hai aspect ratio
9. Preview và QA

## 1. Khi nào dùng pipeline hybrid

Dùng `fusion-live2d-footage-plate` cho release cần background sống, có chiều sâu và footage thật.
Giữ `browser-still` khi chỉ có một ảnh, thời gian gấp hoặc không có app/asset để tách lớp sạch.

Không tuyên bố đã render Fusion/Live2D khi app chưa cài hoặc project chưa được mở và kiểm tra.
Renderer browser vẫn chịu trách nhiệm title, Neon Energy Ring, lyrics, progress, watermark và QR.
Pipeline hybrid chỉ xuất background plate sạch, không burn các lớp UI này.

## 2. Asset contract

Giữ source bất biến và tách project:

```text
background/
  source/
  masks/
  live2d/
  footage/
  fusion/
  plates/
    landscape/
    portrait/
  qa/
```

Tạo clean plate và các lớp tối thiểu: sky/far skyline, mid buildings, near foreground,
road/water/reflection và occluder. Không warp toàn ảnh để giả parallax. Vùng bị vật thể che phải
được inpaint trước khi dịch layer. Mỗi footage/SFX có source URL hoặc file, license và checksum.

## 3. Live2D Cubism

Chỉ rig phần minh họa có topology rõ:

- nhân vật/driver: breathing, blink, hair/cloth sway, head angle rất nhỏ;
- xe stylized: body roll, suspension, mirror ornament;
- biển hiệu hoặc foreground graphic có ArtMesh riêng.

Không dùng Live2D cho skyline, đường, mưa hay toàn background. Các phần đó thuộc Fusion/footage.
Tạo parameter có biên độ nhỏ, loop nguyên chu kỳ và bake physics trước khi export khi cần
determinism. Motion-sync chỉ dùng khi có chủ thể hát/nói chủ đích; không map vocal vào camera zoom.

Handoff ưu tiên image sequence có alpha đã kiểm tra hoặc video mezzanine giữ alpha. Giữ project
`.cmo3/.can3`, model/runtime exports và motion/physics files trong `live2d/`; plate cuối không phụ
thuộc runtime Cubism.

## 4. Footage thật

Ưu tiên footage 4K, cùng hoặc cao hơn FPS đích:

- rain/snow/fog/cloud, windshield droplets;
- traffic/bokeh/headlight passes;
- wet-road/water reflection, haze và light leak có nguồn vật lý.

Ổn định và deflicker trước compositing. Track footage theo mặt phẳng thật; rain xa nằm sau
foreground, reflection chỉ trong road/water mask, vehicle light không xuyên building/rail.
Không phóng một overlay weather full-frame nếu scene có title, logo hoặc foreground cần che.

Loop footage bằng đoạn có chuyển động tuần hoàn hoặc overlap dài; không dùng crossfade để che
teleport rõ. Review seam trước khi dùng `--seam-approved`.

## 5. DaVinci Resolve Fusion

Tạo hai comp độc lập ở FPS đích:

```text
MediaIn base layers
  -> MultiPlane/Transform parallax
  -> Merge real footage through tracked masks
  -> Merge Live2D RGBA with light-wrap/contact shadow
  -> atmosphere/depth fog
  -> restrained bloom + chromatic accent
  -> color management / gamut check
  -> subtle grain
  -> MediaOut clean background plate
```

Gợi ý node:

- `PlanarTracker/PlanarTransform` cho road, billboard và glass;
- `Polygon/Bitmap Matte` cho occlusion;
- `TimeSpeed/OpticalFlow` khi retime footage;
- `Displace` chỉ trên layer có depth/mask sạch;
- `pEmitter/pRender` cho particle phụ, không thay footage hero;
- `SoftGlow/LightRays` có threshold, không cháy title-safe zone;
- `ColorCorrector/ColorSpaceTransform` để khớp cyan–magenta.

Không burn NOCTIMILE logo/analyzer/title/lyrics vào Fusion plate. Giữ vùng trung tâm đủ contrast
cho logo và Energy Ring, vùng top đủ tối cho title, vùng bottom sạch cho lyrics/progress.

## 6. Audio-reactive background

Giữ background phụ họa analyzer, không cạnh tranh:

- bass: camera push/pull hoặc near-plane scale khoảng `0.4–1.2%`, reflection/glow `5–12%`;
- mid: haze/neon pulse chậm, biên độ nhỏ;
- treble: shimmer/specular ngắn, tránh flicker trắng;
- beat transition: một light sweep hoặc vehicle pass, không flash toàn frame.

Lọc envelope và giảm keyframe trước khi đưa vào Fusion. Không map raw waveform trực tiếp lên
Transform. Background không được tạo scale jump, rolling shutter giả hoặc motion sickness.

## 7. FFmpeg handoff

Fusion xuất mezzanine ở đúng FPS đích, ưu tiên ProRes/DNxHR hoặc image sequence. Sau đó chuẩn hóa
plate cho Chrome bằng:

```bash
python3 "<skill-dir>/scripts/prepare_background_plate.py" \
  --input "/absolute/fusion-master.mov" \
  --width 1920 --height 1080 --fps 30 \
  --duration 30 --seam-approved \
  --out "/absolute/plates/background-landscape.mp4"
```

Script tạo H.264 CFR, không audio, keyframe đều và QA frame count. Nếu source FPS thấp hơn target,
export lại từ Fusion. Chỉ dùng `--interpolate minterpolate` khi chấp nhận label
`interpolated`, không gọi là native.

Truyền hai plate MP4 vào `create_project.py` qua `--background-landscape` và
`--background-portrait`. Renderer tự loop plate theo audio và vẽ UI/analyzer phía trên.

## 8. Hai aspect ratio

Không center-crop comp 16:9 thành 9:16. Dùng chung asset package nhưng dựng riêng:

- 16:9 ưu tiên chiều sâu ngang, vehicle pass và skyline;
- 9:16 ưu tiên vanishing point, logo-safe center, lyric-safe lower third;
- track/mask/occluder và điểm neo Live2D được kiểm lại theo từng comp;
- cùng color grade và motion language, không bắt buộc cùng camera path.

## 9. Preview và QA

Gate V vẫn cần hai preview 15 giây đúng FPS đích. Ngoài QA chung, kiểm tra:

- video background thật sự chạy và không đứng frame;
- no spill: rain/traffic/reflection không đi vào title/logo/foreground sai;
- Live2D không double edge, mesh tear, alpha fringe hoặc physics jump;
- end→start seam không sáng/tối giật;
- plate không có audio và không burn UI;
- không duplicate frame nếu claim native FPS;
- 16:9 và 9:16 có bố cục riêng, không phải crop mù.

Mở frame/crop ở intro, bass peak, vehicle pass, lyric transition và seam. Chỉ khóa Gate V sau khi
user duyệt đúng revision của cả hai plate trong final composite.
