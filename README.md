# Tomorrow24H

Official channel: https://rumble.com/user/Tomorrow24H

Independent US-English daily technology video studio, based on the editorial and production approach of [24H Brief](https://github.com/datdaihiep23071999-ops/24h-brief-daily).

- Target 10 stories, 3–5 AI, 2–4 tech showcases/launches/demos, 2–4 future technology.
- Rolling 24 hours, labeled fallback up to 72 hours, 30-day history.
- Kokoro ONNX CPU af_heart (American English female), Full HD 1920x1080 30fps, original narration, synchronized subtitles, muted source audio. Original synthesized technology underscore enabled by default, active-voice RMS ratio 0.4.
- Human factual and licensing review is required. No automated upload to Rumble or YouTube.
- No paid API or recurring schedule configured. GitHub quotas and policies apply.

## Run
1. Actions > Tomorrow24H news leads > Run workflow. Download news-candidates: RSS leads only.
2. Check primary and independent sources, prepare original US English analysis and sufficient unique licensed native Full HD footage using EDITORIAL.md and episode.example.json. Commit reviewed episodes/YYYY-MM-DD.json.
3. Actions > Tomorrow24H - Kokoro Full HD > Run workflow with mode=render and edition=YYYY-MM-DD.
4. Download MP4, subtitles, thumbnail, publishing metadata and source report from draft Releases. Review before publication. No automated upload to Rumble or YouTube.
5. For technical test, select mode=smoke. Installation or a change to the voice configuration triggers a smoke test on push. Smoke output is not news and must not be published.

GitHub installs FFmpeg, espeak-ng, libsndfile, fonts and Python dependencies in each runner; Kokoro models cached. Local checks: python -m unittest discover -s tests -v. Editorial tests do not establish source truth or copyright clearance.

Branding: official circular Tomorrow24H logo (assets/Tomorrow24H_logo.webp), 120px, stationary in one randomly selected corner for 20 seconds, then cuts directly to another corner; all four appear per 80-second block, no consecutive repeated corner. No permanent context banner. Archive context is disclosed in opening narration/subtitles and publishing metadata.
