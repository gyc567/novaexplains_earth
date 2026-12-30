# 防朋友变聪明反转集 — 干声 QC

- 全轨：/workspace/outsmart-friends/voice/outsmart-dry-voice-full.wav / /workspace/outsmart-friends/voice/outsmart-dry-voice-full.mp3，60.000s，-19.83 LUFS，TP -5.19 dBTP
- 首问 L01：0.20s 开始，**2.645s** 结束（PASS，≤3.00s）
- 逐句语速：**2.61–2.98 词/秒**（目标 2.60–3.10）
- 段内句间停顿：0.32–0.32s（目标 0.30–0.35s）；跨段停顿随 10s 分段自然变长
- Nova 中位基频 244.0 Hz；女主中位基频 203.5 Hz；两者均为 edge-tts 原声，pitch +0Hz，无 rubberband
- 说明：部分句子用了 edge-tts 原生 rate（Nova 最高 +30%，女主最低 -26%）以落入语速区间；未做变速或变调后处理。
- L02 实际从 2.965s 开始（计划 3.00s），因为 L01 结束后保留 0.32s 停顿。

| Line | Seg | Speaker | Voice | Rate | Start–End (s) | Dur (s) | Words | WPS | Gap before (s) | F0 (Hz) | LUFS |
|---|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|
| L01 | 1 | heroine | en-US-EmmaMultilingualNeural | -17% | 0.20–2.65 | 2.44 | 7 | 2.86 | - | 196.0 | -19.59 |
| L02 | 1 | nova | en-GB-HollieNeural | +30% | 2.96–5.78 | 2.81 | 8 | 2.85 | 0.32 | 244.0 | -19.59 |
| L03 | 1 | nova | en-GB-HollieNeural | +30% | 6.09–8.30 | 2.21 | 6 | 2.72 | 0.32 | 245.9 | -19.59 |
| L04 | 2 | nova | en-GB-HollieNeural | +0% | 10.10–12.89 | 2.79 | 8 | 2.87 | 1.8 | 237.1 | -19.62 |
| L05 | 2 | heroine | en-US-EmmaMultilingualNeural | +0% | 13.21–15.56 | 2.35 | 7 | 2.98 | 0.32 | 208.2 | -19.6 |
| L06 | 2 | nova | en-GB-HollieNeural | -21% | 15.88–19.38 | 3.50 | 10 | 2.86 | 0.32 | 238.1 | -19.6 |
| L07 | 3 | heroine | en-US-EmmaMultilingualNeural | -20% | 20.10–22.86 | 2.77 | 8 | 2.89 | 0.72 | 164.4 | -19.6 |
| L08 | 3 | nova | en-GB-HollieNeural | +0% | 23.18–26.39 | 3.21 | 9 | 2.81 | 0.32 | 239.9 | -19.59 |
| L09 | 3 | nova | en-GB-HollieNeural | +21% | 26.71–29.53 | 2.82 | 8 | 2.84 | 0.32 | 245.5 | -19.61 |
| L10 | 4 | heroine | en-US-EmmaMultilingualNeural | -24% | 30.10–32.51 | 2.41 | 7 | 2.90 | 0.57 | 203.5 | -19.62 |
| L11 | 4 | nova | en-GB-HollieNeural | +30% | 32.83–35.13 | 2.30 | 6 | 2.61 | 0.32 | 244.4 | -19.6 |
| L12 | 4 | nova | en-GB-HollieNeural | -19% | 35.45–38.96 | 3.51 | 10 | 2.85 | 0.32 | 272.0 | -19.6 |
| L13 | 5 | heroine | en-US-EmmaMultilingualNeural | -26% | 40.10–42.52 | 2.42 | 7 | 2.89 | 1.14 | 167.3 | -19.58 |
| L14 | 5 | nova | en-GB-HollieNeural | +30% | 42.84–45.70 | 2.87 | 8 | 2.79 | 0.32 | 251.1 | -19.62 |
| L15 | 5 | nova | en-GB-HollieNeural | +0% | 46.02–49.22 | 3.19 | 9 | 2.82 | 0.32 | 226.2 | -19.6 |
| L16 | 6 | nova | en-GB-HollieNeural | +0% | 50.10–54.53 | 4.43 | 13 | 2.93 | 0.885 | 229.8 | -19.61 |
| L17 | 6 | heroine | en-US-EmmaMultilingualNeural | +0% | 54.85–56.57 | 1.72 | 5 | 2.92 | 0.32 | 208.4 | -19.59 |
| L18 | 6 | heroine | en-US-EmmaMultilingualNeural | -9% | 56.89–59.28 | 2.40 | 7 | 2.92 | 0.32 | 240.2 | -19.6 |
