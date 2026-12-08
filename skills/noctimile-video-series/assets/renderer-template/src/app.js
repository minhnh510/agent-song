import AudioMotionAnalyzer from '/vendor/audioMotion-analyzer.js';
import { spectrumForAudio } from '/spectrum.js';

const config = await fetch('/config.json').then((response) => {
  if (!response.ok) throw new Error('Could not load series.config.json');
  return response.json();
});
const params = new URLSearchParams(location.search);
const LANDSCAPE = params.get('format') === 'landscape';
const WIDTH = LANDSCAPE ? 1920 : 1080;
const HEIGHT = LANDSCAPE ? 1080 : 1920;
const FPS = Number(params.get('fps')) || Number(config.fps) || 30;
const previewAt = Number(params.get('at')) || 18;
const QR_OUTRO_SECONDS = Number(config.branding?.qrOutroSeconds ?? 0);
const QR_FADE_SECONDS = 0.45;

const output = document.querySelector('#output');
output.width = WIDTH;
output.height = HEIGHT;
const outputCtx = output.getContext('2d', { alpha: false, willReadFrequently: true });
const scene = document.createElement('canvas');
scene.width = WIDTH;
scene.height = HEIGHT;
const ctx = scene.getContext('2d', { alpha: false });
outputCtx.imageSmoothingEnabled = true;
outputCtx.imageSmoothingQuality = 'high';
ctx.imageSmoothingEnabled = true;
ctx.imageSmoothingQuality = 'high';
const audio = document.querySelector('#audio');
const analyzerHost = document.querySelector('#analyzer');
const backgroundKind = LANDSCAPE
  ? (config.backgrounds?.landscapeKind || 'still')
  : (config.backgrounds?.portraitKind || 'still');
const backgroundMedia = backgroundKind === 'video' ? document.createElement('video') : new Image();
const backgroundReady = new Promise((resolve, reject) => {
  backgroundMedia.addEventListener(backgroundKind === 'video' ? 'loadeddata' : 'load', resolve, { once: true });
  backgroundMedia.addEventListener('error', () => reject(new Error('Could not load background artwork')), { once: true });
});
if (backgroundKind === 'video') {
  backgroundMedia.muted = true;
  backgroundMedia.loop = true;
  backgroundMedia.playsInline = true;
  backgroundMedia.preload = 'auto';
}
backgroundMedia.src = LANDSCAPE ? '/bg-landscape.png' : '/bg-portrait.png';
const watermarkImage = new Image();
const watermarkReady = new Promise((resolve, reject) => {
  watermarkImage.addEventListener('load', resolve, { once: true });
  watermarkImage.addEventListener('error', () => reject(new Error('Could not load watermark')), { once: true });
});
watermarkImage.src = '/watermark.png';
const qrSignatureImage = new Image();
const qrSignatureReady = new Promise((resolve, reject) => {
  qrSignatureImage.addEventListener('load', resolve, { once: true });
  qrSignatureImage.addEventListener('error', () => reject(new Error('Could not load YouTube QR signature')), { once: true });
});
qrSignatureImage.src = '/qr-signature.png';
const centerLogoImage = new Image();
const centerLogoReady = new Promise((resolve, reject) => {
  centerLogoImage.addEventListener('load', resolve, { once: true });
  centerLogoImage.addEventListener('error', () => reject(new Error('Could not load center logo')), { once: true });
});
centerLogoImage.src = '/center-logo.png';

window.__renderState = 'booting';
window.__renderError = '';
let freezeAfterNextFrame = false;
let lastFrameTimestamp = -Infinity;
const ENERGY_BANDS = Number(config.analyzer?.bands || 192);
const ringTrail = new Float32Array(ENERGY_BANDS);
let previousBass = 0;
let lastShockTime = -Infinity;
let shockwaves = [];

const audioMotion = new AudioMotionAnalyzer(analyzerHost, {
  source: audio,
  connectSpeakers: true,
  mode: 2,
  fftSize: 8192,
  frequencyScale: 'log',
  minFreq: 28,
  maxFreq: 18000,
  minDecibels: -88,
  maxDecibels: -24,
  smoothing: 0.72,
  barSpace: 0.22,
  alphaBars: true,
  roundBars: true,
  showScaleX: false,
  showScaleY: false,
  showPeaks: true,
  fadePeaks: true,
  peakHoldTime: 150,
  peakFadeTime: 520,
  overlay: true,
  showBgColor: false,
  useCanvas: false,
  maxFPS: FPS,
});
window.__audioMotion = audioMotion;
audioMotion.volume = 0.0001;

const stars = Array.from({ length: 92 }, (_, index) => ({
  x: ((index * 331 + 97) % 1000) / 1000,
  y: ((index * 197 + 43) % 690) / 690,
  size: 0.7 + ((index * 17) % 24) / 10,
  phase: (index * 1.713) % (Math.PI * 2),
  speed: 0.12 + ((index * 29) % 18) / 20,
}));

function clamp(value, min = 0, max = 1) {
  return Math.max(min, Math.min(max, value));
}

function roundedRect(context, x, y, width, height, radius) {
  const r = Math.min(radius, width / 2, height / 2);
  context.beginPath();
  context.moveTo(x + r, y);
  context.arcTo(x + width, y, x + width, y + height, r);
  context.arcTo(x + width, y + height, x, y + height, r);
  context.arcTo(x, y + height, x, y, r);
  context.arcTo(x, y, x + width, y, r);
  context.closePath();
}

function trackedWidth(text, spacing) {
  const words = String(text).trim().replace(/\s+/g, ' ').split(' ');
  const wordGap = Math.max(16, Math.abs(spacing) * 2.5, ctx.measureText('M').width * 0.22);
  const width = words.reduce((total, word) => {
    const chars = [...word];
    return total + chars.reduce((sum, char) => sum + ctx.measureText(char).width, 0) + spacing * Math.max(0, chars.length - 1);
  }, 0);
  return width + wordGap * Math.max(0, words.length - 1);
}

function drawTrackedText(text, x, y, spacing, stroke = false) {
  const words = String(text).trim().replace(/\s+/g, ' ').split(' ');
  const wordGap = Math.max(16, Math.abs(spacing) * 2.5, ctx.measureText('M').width * 0.22);
  let cursor = x - trackedWidth(text, spacing) / 2;
  const previousAlign = ctx.textAlign;
  ctx.textAlign = 'left';
  for (let wordIndex = 0; wordIndex < words.length; wordIndex += 1) {
    const chars = [...words[wordIndex]];
    for (let charIndex = 0; charIndex < chars.length; charIndex += 1) {
      const char = chars[charIndex];
      if (stroke) ctx.strokeText(char, cursor, y);
      else ctx.fillText(char, cursor, y);
      cursor += ctx.measureText(char).width;
      if (charIndex < chars.length - 1) cursor += spacing;
    }
    if (wordIndex < words.length - 1) cursor += wordGap;
  }
  ctx.textAlign = previousAlign;
}

function fittedFont(text, maxWidth, startSize, minSize, weight, spacing) {
  let size = startSize;
  while (size > minSize) {
    ctx.font = `${weight} ${size}px "Avenir Next", "Helvetica Neue", Arial, sans-serif`;
    if (trackedWidth(text, spacing) <= maxWidth) break;
    size -= 2;
  }
  return size;
}

function formatTime(seconds) {
  const safe = Number.isFinite(seconds) ? Math.max(0, seconds) : 0;
  return `${Math.floor(safe / 60)}:${Math.floor(safe % 60).toString().padStart(2, '0')}`;
}

function drawBackground(t, bass, treble) {
  ctx.fillStyle = '#02030c';
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  const mediaWidth = backgroundKind === 'video' ? backgroundMedia.videoWidth : backgroundMedia.naturalWidth;
  const mediaReady = backgroundKind === 'video' ? backgroundMedia.readyState >= 2 : backgroundMedia.complete;
  if (mediaReady && mediaWidth) {
    const scale = 1.006 + bass * 0.003 + Math.sin(t * 0.09) * 0.0015;
    const drawWidth = WIDTH * scale;
    const drawHeight = HEIGHT * scale;
    ctx.drawImage(
      backgroundMedia,
      (WIDTH - drawWidth) / 2 + Math.sin(t * 0.055) * WIDTH * 0.0015,
      (HEIGHT - drawHeight) / 2 + Math.cos(t * 0.047) * HEIGHT * 0.001,
      drawWidth,
      drawHeight,
    );
  }

  ctx.save();
  ctx.globalCompositeOperation = 'screen';
  for (const [x, color, energy] of [
    [WIDTH * 0.17, '0, 210, 255', treble],
    [WIDTH * 0.83, '255, 41, 172', bass],
  ]) {
    const glow = ctx.createRadialGradient(x, HEIGHT * 0.68, 0, x, HEIGHT * 0.68, Math.min(WIDTH, HEIGHT) * 0.56);
    glow.addColorStop(0, `rgba(${color}, ${0.035 + energy * 0.08})`);
    glow.addColorStop(1, `rgba(${color}, 0)`);
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, WIDTH, HEIGHT);
  }
  for (const star of stars) {
    const y = ((star.y + t * star.speed * 0.002) % 1) * HEIGHT * (LANDSCAPE ? 0.42 : 0.44) + HEIGHT * 0.015;
    const alpha = 0.08 + (0.12 + treble * 0.16) * (0.5 + 0.5 * Math.sin(t * 1.8 + star.phase));
    ctx.fillStyle = `rgba(190, 221, 255, ${alpha})`;
    ctx.fillRect(star.x * WIDTH, y, star.size, star.size * (1 + treble));
  }
  ctx.restore();
}

function barValue(bar) {
  if (Array.isArray(bar?.value)) return Number(bar.value[0] || 0);
  return Number(bar?.value || 0);
}

function sampleBars(bars, normalizedIndex) {
  const position = clamp(normalizedIndex) * Math.max(0, bars.length - 1);
  const low = Math.floor(position);
  const high = Math.min(bars.length - 1, low + 1);
  const mix = position - low;
  return barValue(bars[low]) * (1 - mix) + barValue(bars[high]) * mix;
}

function ringColor(angle, alpha = 1) {
  const mix = (Math.cos(angle) + 1) / 2;
  const cyan = [0, 220, 255];
  const magenta = [255, 63, 200];
  const rgb = cyan.map((value, index) => Math.round(value * (1 - mix) + magenta[index] * mix));
  return `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${alpha})`;
}

function drawEnergyRing(t, bass, mid, treble, bars) {
  if (!bars.length) return;
  const centerX = WIDTH / 2;
  const centerY = LANDSCAPE ? HEIGHT * 0.495 : 910;
  const logoNominal = LANDSCAPE ? 340 : 360;
  const bassScale = 1 + bass * 0.072;
  const logoSize = logoNominal * bassScale;
  const baseRadius = logoSize / 2 + (LANDSCAPE ? 14 : 16);
  const horizontalPeak = LANDSCAPE ? 102 : 104;
  const verticalPeak = LANDSCAPE ? 62 : 64;
  const values = new Float32Array(ENERGY_BANDS);

  for (let index = 0; index < ENERGY_BANDS; index += 1) {
    let sum = 0;
    for (let neighbor = -2; neighbor <= 1; neighbor += 1) {
      const wrapped = (index + neighbor + ENERGY_BANDS) % ENERGY_BANDS;
      sum += sampleBars(bars, wrapped / Math.max(1, ENERGY_BANDS - 1));
    }
    const responsive = clamp(Math.pow(sum / 4, 0.82) * (0.76 + mid * 0.34));
    values[index] = responsive;
    ringTrail[index] = Math.max(responsive * 0.72, ringTrail[index] * 0.87);
  }

  if (bass > 0.38 && bass - previousBass > 0.035 && t - lastShockTime > 0.2) {
    shockwaves.push({ startedAt: t, strength: clamp(0.45 + (bass - previousBass) * 4) });
    lastShockTime = t;
  }
  previousBass = bass;
  shockwaves = shockwaves.filter((wave) => t - wave.startedAt < 0.42);

  ctx.save();
  ctx.globalCompositeOperation = 'screen';
  const glow = ctx.createRadialGradient(centerX, centerY, baseRadius - 12, centerX, centerY, baseRadius + 83);
  glow.addColorStop(0, 'rgba(109,63,223,0)');
  glow.addColorStop(.2, `rgba(109,63,223,${.17 + bass * .1})`);
  glow.addColorStop(1, 'rgba(109,63,223,0)');
  ctx.fillStyle = glow;
  ctx.fillRect(centerX-baseRadius-84,centerY-baseRadius-84,2*baseRadius+168,2*baseRadius+168);

  for (const wave of shockwaves) {
    const age = (t - wave.startedAt) / 0.42;
    const alpha = (1 - age) ** 1.65 * wave.strength;
    const radius = baseRadius + 18 + age * 88;
    const gradient = ctx.createLinearGradient(centerX - radius, 0, centerX + radius, 0);
    gradient.addColorStop(0, `rgba(0,220,255,${alpha * 0.72})`);
    gradient.addColorStop(1, `rgba(255,63,206,${alpha * 0.72})`);
    ctx.strokeStyle = gradient;
    ctx.lineWidth = 2.2;
    ctx.shadowColor = '#b65cff';
    ctx.shadowBlur = 14;
    ctx.beginPath();
    ctx.arc(centerX, centerY, radius, 0, Math.PI * 2);
    ctx.stroke();
  }

  ctx.shadowBlur = 0;
  const drawBars = (layer) => {
    for (let index = 0; index < ENERGY_BANDS; index += 1) {
      const angle = -Math.PI / 2 + index / ENERGY_BANDS * Math.PI * 2;
      const directionalPeak = verticalPeak + (horizontalPeak - verticalPeak) * Math.abs(Math.cos(angle));
      const value = layer === 'trail' ? ringTrail[index] : values[index];
      const length = (layer === 'trail' ? 9 + directionalPeak * 0.88 * Math.pow(value, 1.18) : 7 + directionalPeak * Math.pow(value, 1.13)) * bassScale;
      const inner = baseRadius;
      const outer = baseRadius + length;
      const x0 = centerX + Math.cos(angle) * inner;
      const y0 = centerY + Math.sin(angle) * inner;
      const x1 = centerX + Math.cos(angle) * outer;
      const y1 = centerY + Math.sin(angle) * outer;
      if (layer === 'trail') {
        ctx.strokeStyle = ringColor(angle, 0.14 + value * 0.2);
        ctx.lineWidth = 7;
      } else {
        ctx.strokeStyle = ringColor(angle, 0.72 + value * 0.28);
        ctx.lineWidth = 2.2;
      }
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.lineTo(x1, y1);
      ctx.stroke();

      if (layer === 'core' && treble > 0.12) {
        const hotLength = Math.min(length, 7 + 18 * treble);
        ctx.strokeStyle = `rgba(255,246,255,${0.2 + treble * 0.64})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(centerX + Math.cos(angle) * (outer - hotLength), centerY + Math.sin(angle) * (outer - hotLength));
        ctx.lineTo(x1, y1);
        ctx.stroke();
      }
    }
  };
  drawBars('trail');
  drawBars('core');
  ctx.restore();

  ctx.save();
  ctx.beginPath();
  ctx.arc(centerX, centerY, logoSize / 2, 0, Math.PI * 2);
  ctx.clip();
  ctx.drawImage(centerLogoImage, centerX - logoSize / 2, centerY - logoSize / 2, logoSize, logoSize);
  ctx.restore();
}

function drawRoadLights(t, bass, treble) {
  const horizon = HEIGHT * 0.735;
  const topHalfWidth = WIDTH * (LANDSCAPE ? 0.018 : 0.012);
  ctx.save();
  ctx.globalCompositeOperation = 'screen';
  for (let side = -1; side <= 1; side += 2) {
    const color = side < 0 ? '0,220,255' : '255,49,171';
    ctx.shadowColor = side < 0 ? '#00dcff' : '#ff31ab';
    ctx.shadowBlur = 12 + bass * 22;
    for (let index = 0; index < 8; index += 1) {
      const p0 = (index / 8 + t * (0.16 + bass * 0.035)) % 1;
      const p1 = Math.min(1, p0 + 0.035 + p0 * 0.055);
      const e0 = p0 * p0;
      const e1 = p1 * p1;
      const spread = WIDTH * (LANDSCAPE ? 0.405 : 0.455);
      ctx.strokeStyle = `rgba(${color}, ${0.18 + e0 * 0.56 + treble * 0.1})`;
      ctx.lineWidth = 1.5 + e0 * (LANDSCAPE ? 8 : 10);
      ctx.beginPath();
      ctx.moveTo(WIDTH / 2 + side * (topHalfWidth + e0 * spread), horizon + e0 * (HEIGHT - horizon));
      ctx.lineTo(WIDTH / 2 + side * (topHalfWidth + e1 * spread), horizon + e1 * (HEIGHT - horizon));
      ctx.stroke();
    }
  }
  ctx.restore();
}

function drawTypography(bass) {
  const brand = String(config.brand || 'ARTIST').toUpperCase();
  const officialLabel = String(config.officialLabel || 'OFFICIAL AUDIO').toUpperCase();
  const title = String(config.trackTitle || '').toUpperCase();
  const city = String(config.cityLine || '').toUpperCase();
  const genres = (config.genres || []).map((item) => String(item).toUpperCase()).join('  /  ');
  const lines = (config.titleLines?.length ? config.titleLines : [title]).map((line) => String(line).toUpperCase());
  const hero = lines.at(-1) || title;
  const eyebrow = lines.slice(0, -1).join(' ');
  ctx.save();
  ctx.textAlign = 'center';
  ctx.fillStyle = 'rgba(214,226,255,.72)';
  ctx.font = `600 ${LANDSCAPE ? 23 : 24}px Arial, Helvetica, sans-serif`;
  drawTrackedText(`${brand}  •  ${officialLabel}  •  NIGHT DRIVE SERIES`, WIDTH / 2, LANDSCAPE ? HEIGHT * 0.085 : 150, LANDSCAPE ? 7 : 5);

  if (eyebrow) {
    const eyebrowGradient = ctx.createLinearGradient(WIDTH * 0.3, 0, WIDTH * 0.7, 0);
    eyebrowGradient.addColorStop(0, '#1cdcff');
    eyebrowGradient.addColorStop(1, '#ff4dce');
    ctx.fillStyle = eyebrowGradient;
    const eyebrowSize = fittedFont(eyebrow, WIDTH * 0.72, LANDSCAPE ? 36 : 43, 22, 700, LANDSCAPE ? 12 : 14);
    ctx.font = `600 ${eyebrowSize}px "Avenir Next", "Helvetica Neue", Arial, sans-serif`;
    drawTrackedText(eyebrow, WIDTH / 2, LANDSCAPE ? 140 : 225, LANDSCAPE ? 12 : 14);
  }

  ctx.shadowColor = '#9b4dff';
  ctx.shadowBlur = 10 + bass * 9;
  const titleGradient = ctx.createLinearGradient(0, HEIGHT * 0.08, 0, HEIGHT * 0.25);
  titleGradient.addColorStop(0, '#fff');
  titleGradient.addColorStop(0.46, '#cbd9ff');
  titleGradient.addColorStop(1, '#7f89ff');
  ctx.fillStyle = titleGradient;
  const heroY = LANDSCAPE ? 240 : 350;
  const heroSize = fittedFont(hero, WIDTH * (LANDSCAPE ? 0.72 : 0.82), (LANDSCAPE ? 108 : 118) + bass * 4, 60, 'italic 700', 7);
  ctx.font = `italic 700 ${heroSize}px "Avenir Next", "Helvetica Neue", Arial, sans-serif`;

  // Controlled glitch accents add energy without cutting through the glyphs.
  ctx.save();
  ctx.shadowBlur = 0;
  const accent = ctx.createLinearGradient(WIDTH * 0.18, 0, WIDTH * 0.82, 0);
  accent.addColorStop(0, 'rgba(0,220,255,0)');
  accent.addColorStop(0.22, 'rgba(0,220,255,.48)');
  accent.addColorStop(0.5, 'rgba(126,116,255,.18)');
  accent.addColorStop(0.78, 'rgba(255,63,206,.48)');
  accent.addColorStop(1, 'rgba(255,63,206,0)');
  ctx.fillStyle = accent;
  ctx.fillRect(WIDTH * 0.17, heroY - heroSize * 0.56, WIDTH * 0.66, 1.5);
  ctx.fillRect(WIDTH * 0.23, heroY + 12, WIDTH * 0.54, 1);
  ctx.restore();

  ctx.lineJoin = 'round';
  ctx.lineWidth = LANDSCAPE ? 1.5 : 2;
  ctx.strokeStyle = 'rgba(92,165,255,.82)';
  drawTrackedText(hero, WIDTH / 2, heroY, 7, true);
  drawTrackedText(hero, WIDTH / 2, heroY, 7);
  ctx.shadowBlur = 0;

  if (!LANDSCAPE || config.title?.showMetaLandscape === true) {
    ctx.fillStyle = '#ff5fc9';
    ctx.font = `700 ${LANDSCAPE ? 23 : 32}px Arial, Helvetica, sans-serif`;
    drawTrackedText(city, WIDTH / 2, LANDSCAPE ? 250 : 452, LANDSCAPE ? 5 : 8);
    ctx.fillStyle = 'rgba(218,228,255,.62)';
    ctx.font = `500 ${LANDSCAPE ? 17 : 21}px Arial, Helvetica, sans-serif`;
    drawTrackedText(genres, WIDTH / 2, LANDSCAPE ? 278 : 505, LANDSCAPE ? 3 : 4);
  }

  const lineWidth = (LANDSCAPE ? WIDTH * 0.17 : 330) + bass * 36;
  const line = ctx.createLinearGradient(WIDTH / 2 - lineWidth, 0, WIDTH / 2 + lineWidth, 0);
  line.addColorStop(0, 'rgba(0,218,255,0)');
  line.addColorStop(0.48, 'rgba(0,218,255,.9)');
  line.addColorStop(0.52, 'rgba(255,69,180,.9)');
  line.addColorStop(1, 'rgba(255,69,180,0)');
  ctx.fillStyle = line;
  ctx.fillRect(WIDTH / 2 - lineWidth, LANDSCAPE ? 265 : 542, lineWidth * 2, 2);
  ctx.restore();
}

function drawProgress(time) {
  const duration = Number.isFinite(audio.duration) ? audio.duration : Number(config.duration || 0);
  const progress = clamp(time / duration);
  const x = WIDTH * (LANDSCAPE ? 0.08 : 0.12);
  const y = HEIGHT * (LANDSCAPE ? 0.925 : 0.91);
  const width = WIDTH * (LANDSCAPE ? 0.84 : 0.76);
  ctx.save();

  // Label-free telemetry panel: numeric timing only, no START/END/CURRENT copy.
  const panelX = x - (LANDSCAPE ? 22 : 18);
  const panelY = y - (LANDSCAPE ? 58 : 64);
  const panelWidth = width + (LANDSCAPE ? 44 : 36);
  const panelHeight = LANDSCAPE ? 112 : 124;
  const panelGradient = ctx.createLinearGradient(panelX, 0, panelX + panelWidth, 0);
  panelGradient.addColorStop(0, 'rgba(0,22,45,.62)');
  panelGradient.addColorStop(0.5, 'rgba(3,7,22,.74)');
  panelGradient.addColorStop(1, 'rgba(45,4,38,.62)');
  ctx.fillStyle = panelGradient;
  ctx.strokeStyle = 'rgba(165,190,255,.18)';
  ctx.lineWidth = 1;
  roundedRect(ctx, panelX, panelY, panelWidth, panelHeight, 12);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = 'rgba(221,232,255,.26)';
  roundedRect(ctx, x, y, width, 3, 1.5);
  ctx.fill();
  const gradient = ctx.createLinearGradient(x, 0, x + width, 0);
  gradient.addColorStop(0, '#00dcff');
  gradient.addColorStop(0.58, '#9b57ff');
  gradient.addColorStop(1, '#ff3f9c');
  ctx.fillStyle = gradient;
  roundedRect(ctx, x, y, Math.max(4, width * progress), 3, 1.5);
  ctx.fill();
  const markerX = x + width * progress;
  const markerY = y + 1.5;
  ctx.shadowColor = progress < 0.55 ? '#00dcff' : '#ff3f9c';
  ctx.shadowBlur = 14;
  ctx.save();
  ctx.translate(markerX, markerY);
  ctx.rotate(Math.PI / 4);
  const markerSize = LANDSCAPE ? 7 : 8;
  ctx.fillRect(-markerSize / 2, -markerSize / 2, markerSize, markerSize);
  ctx.restore();
  ctx.shadowBlur = 0;

  for (const tick of [0.25, 0.5, 0.75]) {
    ctx.fillStyle = 'rgba(216,226,255,.25)';
    ctx.fillRect(x + width * tick, y - 4, 1, 11);
  }

  ctx.fillStyle = 'rgba(224,233,255,.88)';
  ctx.font = `600 ${LANDSCAPE ? 19 : 22}px Arial, Helvetica, sans-serif`;
  ctx.textAlign = 'left';
  ctx.fillText('0:00', x, y + 42);
  ctx.textAlign = 'right';
  ctx.fillText(formatTime(duration), x + width, y + 42);

  const currentText = `${formatTime(time)} / ${formatTime(duration)}`;
  const textWidth = ctx.measureText(currentText).width;
  const chipWidth = textWidth + (LANDSCAPE ? 24 : 28);
  const chipHeight = LANDSCAPE ? 32 : 36;
  const chipX = clamp(markerX - chipWidth / 2, x, x + width - chipWidth);
  const chipY = y - chipHeight - 14;
  ctx.fillStyle = 'rgba(3,7,22,.90)';
  const chipGradient = ctx.createLinearGradient(chipX, 0, chipX + chipWidth, 0);
  chipGradient.addColorStop(0, 'rgba(0,220,255,.92)');
  chipGradient.addColorStop(1, 'rgba(255,63,206,.92)');
  ctx.strokeStyle = chipGradient;
  ctx.lineWidth = 1.5;
  roundedRect(ctx, chipX, chipY, chipWidth, chipHeight, 9);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = '#ffffff';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(currentText, chipX + chipWidth / 2, chipY + chipHeight / 2 + 1);
  ctx.textBaseline = 'alphabetic';
  ctx.restore();
}

function drawVignette() {
  const shortSide = Math.min(WIDTH, HEIGHT);
  const vignette = ctx.createRadialGradient(WIDTH / 2, HEIGHT / 2, shortSide * 0.25, WIDTH / 2, HEIGHT / 2, Math.max(WIDTH, HEIGHT) * 0.62);
  vignette.addColorStop(0, 'rgba(0,0,0,0)');
  vignette.addColorStop(0.72, 'rgba(0,0,0,.1)');
  vignette.addColorStop(1, 'rgba(0,0,0,.62)');
  ctx.fillStyle = vignette;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
}

function drawBranding(time) {
  const watermarkSize = LANDSCAPE ? 72 : 80;
  const watermarkMarginX = LANDSCAPE ? 36 : 34;
  const watermarkY = LANDSCAPE ? 32 : 34;
  const qrWidth = 160;
  const qrHeight = Math.round(qrWidth * 7 / 6);
  const qrX = 36;
  const qrBottomClearance = 128;
  ctx.save();
  ctx.globalAlpha = 0.92;
  ctx.drawImage(watermarkImage, WIDTH - watermarkSize - watermarkMarginX, watermarkY, watermarkSize, watermarkSize);

  // QR is a conversion CTA for the landscape full track only. Keeping it out
  // of Shorts preserves the mobile safe zone and a cleaner discovery visual.
  if (LANDSCAPE && QR_OUTRO_SECONDS > 0 && Number.isFinite(audio.duration)) {
    const qrStart = Math.max(0, audio.duration - QR_OUTRO_SECONDS);
    const qrAlpha = clamp((time - qrStart) / QR_FADE_SECONDS);
    if (qrAlpha > 0) {
      ctx.globalAlpha = qrAlpha;
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(qrSignatureImage, qrX, HEIGHT - qrHeight - qrBottomClearance, qrWidth, qrHeight);
      ctx.imageSmoothingEnabled = true;
    }
  }
  ctx.restore();
}

function drawFrame(timestamp) {
  if (!freezeAfterNextFrame && timestamp - lastFrameTimestamp < 1000 / FPS - 1) {
    requestAnimationFrame(drawFrame);
    return;
  }
  lastFrameTimestamp = timestamp;
  paintFrame(audio.currentTime, {
    bass: clamp(audioMotion.getEnergy('bass') || 0),
    mid: clamp(audioMotion.getEnergy('midrange') || 0),
    treble: clamp(audioMotion.getEnergy('treble') || 0),
    bars: audioMotion.getBars(),
  });
  if (freezeAfterNextFrame) {
    window.__renderState = 'preview-ready';
    return;
  }
  requestAnimationFrame(drawFrame);
}
function paintFrame(t, { bass, mid, treble, bars }) {
  drawBackground(t, bass, treble);
  drawEnergyRing(t, bass, mid, treble, bars);
  if (config.motion?.roadLights === true) drawRoadLights(t, bass, treble);
  drawTypography(bass);
  drawProgress(t);
  drawVignette();
  drawBranding(t);
  outputCtx.drawImage(scene, 0, 0);
}
if (params.has('preview')) requestAnimationFrame(drawFrame);

function waitForMetadata() {
  if (audio.readyState >= 1) return Promise.resolve();
  return new Promise((resolve, reject) => {
    audio.addEventListener('loadedmetadata', resolve, { once: true });
    audio.addEventListener('error', () => reject(new Error('Could not load source audio')), { once: true });
  });
}

async function prepareFrameRenderer() {
  try {
    await Promise.all([waitForMetadata(), backgroundReady, watermarkReady, qrSignatureReady, centerLogoReady]);
    const context = new OfflineAudioContext(1, 1, 48000);
    const response = await fetch('/source.wav');
    if (!response.ok) throw new Error('Could not read source audio');
    const decoded = await context.decodeAudioData(await response.arrayBuffer());
    const analyze = spectrumForAudio(decoded, ENERGY_BANDS);
    window.__renderFrame = async (time) => {
      if (backgroundKind === 'video') {
        const sourceTime = time % backgroundMedia.duration;
        if (Math.abs(backgroundMedia.currentTime - sourceTime) > .001) {
          await new Promise((resolve, reject) => {
            const timeout = setTimeout(() => reject(new Error('Background seek timed out')), 8000);
            backgroundMedia.addEventListener('seeked', () => {
              clearTimeout(timeout);
              resolve();
            }, { once: true });
            backgroundMedia.currentTime = sourceTime;
          });
        }
      }
      paintFrame(time, analyze(time));
      return output.toDataURL('image/jpeg', .94).split(',')[1];
    };
    window.__renderState = 'ready';
  } catch (error) {
    window.__renderError = error?.stack || String(error);
    window.__renderState = 'error';
  }
}

async function preparePreview() {
  try {
    await Promise.all([waitForMetadata(), backgroundReady, watermarkReady, qrSignatureReady, centerLogoReady]);
    await audioMotion.audioCtx.resume();
    audio.currentTime = Math.min(previewAt, Math.max(0, audio.duration - 2));
    if (backgroundKind === 'video' && Number.isFinite(backgroundMedia.duration) && backgroundMedia.duration > 0) {
      backgroundMedia.currentTime = audio.currentTime % backgroundMedia.duration;
      await backgroundMedia.play();
    }
    await audio.play();
    await new Promise((resolve) => setTimeout(resolve, 1250));
    freezeAfterNextFrame = true;
  } catch (error) {
    window.__renderError = error?.stack || String(error);
    window.__renderState = 'error';
  }
}

if (params.has('preview')) preparePreview();
else prepareFrameRenderer();
