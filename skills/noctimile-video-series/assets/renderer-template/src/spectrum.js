// Windowed FFT aligned to the exact source timestamp of each video frame.
export function spectrumForAudio(audio, bands) {
  const n = 4096;
  const half = n >> 1;
  const sr = audio.sampleRate;
  const channels = Array.from({ length: audio.numberOfChannels }, (_, i) => audio.getChannelData(i));
  const window = Float32Array.from({ length: n }, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / (n - 1)));
  const rev = new Uint16Array(n);
  for (let i = 1; i < n; i++) rev[i] = (rev[i >> 1] >> 1) | ((i & 1) ? half : 0);
  const cos = Float32Array.from({ length: half }, (_, i) => Math.cos(-2 * Math.PI * i / n));
  const sin = Float32Array.from({ length: half }, (_, i) => Math.sin(-2 * Math.PI * i / n));
  const real = new Float32Array(n);
  const imag = new Float32Array(n);
  const values = new Float32Array(half);
  const bins = Array.from({ length: bands + 1 }, (_, i) =>
    Math.max(1, Math.round(28 * (18000 / 28) ** (i / bands) * n / sr)));
  function energy(low, high) {
    let peak = 0;
    for (let k = Math.ceil(low * n / sr); k < Math.min(half, Math.ceil(high * n / sr)); k++) {
      peak = Math.max(peak, values[k]);
    }
    return peak;
  }
  return (time) => {
    const offset = Math.round(time * sr) - half;
    for (let i = 0; i < n; i++) {
      let sample = 0;
      for (const channel of channels) sample += channel[offset + i] || 0;
      real[rev[i]] = sample * window[i] / channels.length;
      imag[rev[i]] = 0;
    }
    for (let span = 2; span <= n; span *= 2) {
      const side = span / 2;
      for (let i = 0; i < n; i += span) {
        for (let j = 0; j < side; j++) {
          const k = j * n / span;
          const a = i + j;
          const b = a + side;
          const re = real[b] * cos[k] - imag[b] * sin[k];
          const im = real[b] * sin[k] + imag[b] * cos[k];
          real[b] = real[a] - re;
          imag[b] = imag[a] - im;
          real[a] += re;
          imag[a] += im;
        }
      }
    }
    for (let i = 1; i < half; i++) {
      const db = 20 * Math.log10(Math.max(1e-7, 4 * Math.hypot(real[i], imag[i]) / n));
      values[i] = Math.max(0, Math.min(1, (db + 78) / 54));
    }
    const bars = bins.slice(0, -1).map((start, i) => {
      let value = 0;
      const end = Math.min(half, Math.max(start + 1, bins[i + 1]));
      for (let j = start; j < end; j++) value = Math.max(value, values[j]);
      return { value };
    });
    return { bars, bass: energy(35,180), mid: energy(180,6500), treble: energy(6500,15000) };
  };
}
