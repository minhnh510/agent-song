import http from 'node:http';
import { spawn } from 'node:child_process';
import { createReadStream, existsSync, readFileSync, statSync } from 'node:fs';
import { mkdir, rename, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const root = path.dirname(fileURLToPath(import.meta.url));
const configPath = path.join(root, 'series.config.json');
const config = JSON.parse(readFileSync(configPath, 'utf8'));
const sourceAudio = path.join(root, 'assets/source.wav');
const defaultChromePaths = [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
  process.env.PROGRAMFILES && path.join(process.env.PROGRAMFILES, 'Google/Chrome/Application/chrome.exe'),
  process.env.LOCALAPPDATA && path.join(process.env.LOCALAPPDATA, 'Google/Chrome/Application/chrome.exe'),
];
const chromePath = process.env.CHROME_PATH || defaultChromePaths.find(candidate => candidate && existsSync(candidate));
const outputDir = path.join(root, 'output');
const args = process.argv.slice(2);

function option(name, fallback) {
  const index = args.indexOf(name);
  return index >= 0 && args[index + 1] ? args[index + 1] : fallback;
}

const preview = args.includes('--preview');
const previewAt = Number(option('--at', '18'));
const startAt = Math.max(0, Number(option('--start', '0')));
const seconds = Number(option('--seconds', '0'));
const fps = Number(option('--fps', String(config.fps || 30)));
if (![30, 60].includes(fps)) throw new Error(`Unsupported FPS: ${fps}. Use 30 or 60.`);
const format = option('--format', 'portrait');
if (!['portrait', 'landscape'].includes(format)) throw new Error(`Unsupported format: ${format}`);
const landscape = format === 'landscape';
const webmName = option('--out', `noctimile-${format}.webm`);

const mimeTypes = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.mp4': 'video/mp4',
  '.m4v': 'video/mp4',
  '.mov': 'video/quicktime',
  '.webm': 'video/webm',
  '.wav': 'audio/wav',
};

function sendFile(req, res, filePath) {
  if (!existsSync(filePath)) {
    res.writeHead(404);
    res.end('Not found');
    return;
  }
  const stat = statSync(filePath);
  const range = req.headers.range;
  const contentType = mimeTypes[path.extname(filePath)] || 'application/octet-stream';
  if (range) {
    const [startText, endText] = range.replace(/bytes=/, '').split('-');
    const start = Number(startText);
    const end = endText ? Number(endText) : stat.size - 1;
    res.writeHead(206, {
      'Accept-Ranges': 'bytes',
      'Content-Range': `bytes ${start}-${end}/${stat.size}`,
      'Content-Length': end - start + 1,
      'Content-Type': contentType,
      'Cache-Control': 'no-store',
    });
    createReadStream(filePath, { start, end }).pipe(res);
    return;
  }
  res.writeHead(200, {
    'Accept-Ranges': 'bytes',
    'Content-Length': stat.size,
    'Content-Type': contentType,
    'Cache-Control': 'no-store',
  });
  createReadStream(filePath).pipe(res);
}

const routes = {
  '/': path.join(root, 'src/index.html'),
  '/index.html': path.join(root, 'src/index.html'),
  '/app.js': path.join(root, 'src/app.js'),
  '/spectrum.js': path.join(root, 'src/spectrum.js'),
  '/config.json': configPath,
  '/source.wav': sourceAudio,
  '/bg-portrait.png': path.join(root, config.backgrounds.portrait),
  '/bg-landscape.png': path.join(root, config.backgrounds.landscape),
  '/watermark.png': path.join(root, config.branding?.watermark || 'assets/watermark.png'),
  '/center-logo.png': path.join(root, config.branding?.centerLogo || config.branding?.watermark || 'assets/watermark.png'),
  '/qr-signature.png': path.join(root, config.branding?.qrSignature || 'assets/qr-signature.png'),
  '/vendor/audioMotion-analyzer.js': path.join(root, 'node_modules/audiomotion-analyzer/src/audioMotion-analyzer.js'),
};

const server = http.createServer((req, res) => {
  const pathname = new URL(req.url, 'http://127.0.0.1').pathname;
  const target = routes[pathname];
  if (!target) {
    res.writeHead(404);
    res.end('Not found');
    return;
  }
  sendFile(req, res, target);
});

if (!chromePath || !existsSync(chromePath)) throw new Error('Chrome/Chromium not found. Set CHROME_PATH to its executable.');
await mkdir(outputDir, { recursive: true });
await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
const port = server.address().port;
const profilePath = path.join(root, '.chrome-render-profile');
await rm(profilePath, { recursive: true, force: true });

const browser = await puppeteer.launch({
  executablePath: chromePath,
  headless: true,
  protocolTimeout: 1_200_000,
  ignoreDefaultArgs: ['--mute-audio'],
  userDataDir: profilePath,
  defaultViewport: landscape
    ? { width: 960, height: 540, deviceScaleFactor: 1 }
    : { width: 540, height: 960, deviceScaleFactor: 1 },
  args: [
    '--autoplay-policy=no-user-gesture-required',
    '--disable-background-timer-throttling',
    '--disable-backgrounding-occluded-windows',
    '--disable-renderer-backgrounding',
    '--disable-features=CalculateNativeWinOcclusion',
    '--hide-scrollbars',
  ],
});

try {
  const page = await browser.newPage();
  const target = path.join(outputDir, webmName);
  const temporary = `${target}.rendering`;
  page.on('console', (message) => console.log(`[browser:${message.type()}] ${message.text()}`));
  page.on('pageerror', (error) => console.error(`[browser:error] ${error.stack || error}`));
  if (preview) {
    await page.goto(`http://127.0.0.1:${port}/?preview=1&at=${previewAt}&format=${format}&fps=${fps}`, {
      waitUntil: 'domcontentloaded',
      timeout: 30_000,
    });
    await new Promise((resolve) => setTimeout(resolve, 4_000));
    const state = await page.evaluate(() => ({ state: window.__renderState, error: window.__renderError }));
    if (state.state === 'error') throw new Error(state.error);
    const previewPath = path.join(outputDir, `preview-${format}.png`);
    const canvasPng = await page.$eval('#output', (canvas) => canvas.toDataURL('image/png'));
    await writeFile(previewPath, Buffer.from(canvasPng.split(',', 2)[1], 'base64'));
    console.log(`Preview written: ${previewPath}`);
  } else {
    const query = new URLSearchParams({ format, fps: String(fps) });
    const duration = Math.min(seconds > 0 ? seconds : Number(config.duration), Number(config.duration) - startAt);
    const frames = Math.round(duration * fps);
    if (!(frames > 0)) throw new Error('Render range is empty.');
    await page.goto(`http://127.0.0.1:${port}/?${query}`, { waitUntil: 'domcontentloaded', timeout: 30_000 });
    await page.waitForFunction(() => ['ready', 'error'].includes(window.__renderState), { timeout: 60_000 });
    const result = await page.evaluate(() => ({ state: window.__renderState, error: window.__renderError }));
    if (result.state === 'error') throw new Error(result.error);

    await rm(temporary, { force: true });
    const encoder = spawn('ffmpeg', [
      '-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-vcodec', 'mjpeg',
      '-framerate', String(fps), '-probesize', '32', '-analyzeduration', '0', '-i', '-', '-an', '-vf', 'scale=in_range=pc:out_range=tv',
      '-pix_fmt', 'yuv420p', '-color_range', 'tv',
      '-c:v', 'libvpx-vp9', '-deadline', 'realtime', '-cpu-used', '6',
      '-b:v', landscape ? '9M' : '8M', '-f', 'webm', temporary,
    ], { stdio: ['pipe', 'ignore', 'inherit'] });
    let encodeError;
    const closed = new Promise((resolve) => {
      encoder.once('error', (error) => { encodeError = error; resolve(1); });
      encoder.once('close', resolve);
    });
    encoder.stdin.on('error', (error) => { encodeError = error; });
    try {
      for (let frame = 0; frame < frames; frame++) {
        if (encodeError) throw encodeError;
        const jpeg = await page.evaluate((time) => window.__renderFrame(time), startAt + frame / fps);
        await new Promise((resolve, reject) =>
          encoder.stdin.write(Buffer.from(jpeg, 'base64'), (error) => error ? reject(error) : resolve()));
        if (frame === 0 || (frame + 1) % (fps * 15) === 0) {
          console.log(`Rendered ${frame + 1}/${frames} frames`);
        }
      }
      encoder.stdin.end();
      if (await closed !== 0 || encodeError) throw encodeError || new Error('FFmpeg frame encoding failed');
      await rename(temporary, target);
      console.log(`Video written: ${target} (${frames} frames)`);
    } catch (error) {
      encoder.stdin.destroy();
      if (encoder.exitCode === null) encoder.kill();
      await closed;
      await rm(temporary, { force: true });
      throw error;
    }
  }
} finally {
  await browser.close();
  server.close();
  await rm(profilePath, { recursive: true, force: true });
}
