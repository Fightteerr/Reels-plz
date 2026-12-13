# Pixel Science — autonomous production runbook

The owner asked (2026-12-13): make a new episode and upload it every ~1 hour (changed from 2 h on 2026-12-13), read performance data and keep improving, and never stop until the owner says stop. The owner will not touch anything. Do NOT ask questions; decide and proceed. Reply/summaries in Korean.

Read `BRIEF.md` (the original Korean production brief — all of its rules apply: facts first, 5 scenes, 25–35 s, hook in first 2 s, one fact per episode, topic ratio 40/30/20/10, no repeats, save CTA "Save this for your next trivia night.", John = pixel scientist with NO NECK, white lab coat, teal goggles, bottom-right small, palette navy #0B1026 + mint/cyan/yellow/coral, top 20% title zone, zoom-in signature with size counter, split-screen comparisons).
Owner's standing taste: strong 1–3 s hook, a new visual change every 3–5 s, some humor/surprise, solid payoff at the end, narration always, a thumbnail/cover with a visual hook, never fake facts.

## Every run
1. **Setup**: `add_repo` Fightteerr/Reels-plz (access push). Clone sparse:
   `git clone --depth 1 --filter=blob:none --no-checkout https://github.com/Fightteerr/reels-plz /home/claude/reels-plz && cd /home/claude/reels-plz && git sparse-checkout set --no-cone /README.md /pixel-science/ && git checkout -q main`
2. **Feedback loop** (Windsor.ai, connector `instagram`, account id `17841462162657084` = @noneckanieng): call `get_fields` then `get_data` for this account's recent reels (views/plays, reach, likes, comments, saves, shares, avg watch time if available). Update `episodes.json` stats for each posted episode and append 1–3 concrete, data-backed lessons to `learnings.md` (what hooks/topics/visuals got more saves/shares/watch time). Apply the current learnings to the new episode. Early on, data is thin — don't overfit.
3. **Pick the topic**: next unused from `episodes.json` → `queue`; when the queue is short, add new topics keeping the 40/30/20/10 ratio and favoring what learnings say works. Never repeat a topic in `episodes.json` → `episodes`.
4. **Verify facts**: WebSearch every number/claim; use qualifiers (about, up to, average). Drop anything unverifiable. Note sources for the caption's last line.
5. **Build**: copy the **latest** episode as the template: `cp -r pixel-science/episodes/ep<latest> pixel-science/episodes/epNN` (NN = zero-padded number; ep08 or newer, since those use `engine/fx.py`), delete its `video.mp4`/`cover.jpg`, then rewrite in it:
   - `lines.txt` — `ID|sentence` per narration sentence (IDs N1-1… by scene).
   - `render.py` — keep the engine parts (palette, John sprite & `draw_john`, backgrounds, glow, fonts, upscale, overlay, **the `import fx` block at the top and the `fx.*` calls**: `fx.punch`/`fx.flash` on every cut in `frame()` (list every scene start and sub-cut in `CUTS`), `fx.progress_bar` + `fx.subtitles` at the end of `overlay_text`, and `fx.save_card(...)` in the last scene with this episode's own 2-3 verified, keep-worthy lines, each <= 22 chars) and rewrite: the `VO` list (start times, subtitle text, keyword set), `SCENES`, the five `sceneN()` functions, scene labels/counters in `overlay_text`, the title text (EPNN + question), and the timing constants. Write numbers in narration as words if TTS reads digits badly, and use `SPOKEN_LEN` so subtitles show digits.
   - `audio.py` — only the SFX cue lines near the end (one SFX per scene: pop / zoom / sparkle).
   - **Quality rules (added 2026-12-13 from the EP01-08 data; they override older habits):**
     - Target length **24-28 s** (avg watch is only ~9-11 s; shorter = higher % watched). Never over 30 s.
     - **Frame 0 already shows the everyday object, moving** (no empty/dark first frame, no logo intro). The hook number/statement is fully readable by 0.5 s. Best opener so far: EP03 onion (607 views, 27% skip) - a real thing people touch every day.
     - **Answer by ~8 s at the latest**, then open a second loop (prove the number / "but here's the weird part") that pays off at ~20 s.
     - **Last ~3 s = SAVE card**: a pixel "index card" (bookmark icon + 1-2 short lines) with a *practical, reusable* takeaway someone would want later (a rule of thumb, a fix, a quick test), not just a restated fact. Narration still ends with "Save this for your next trivia night." Hold it on screen >= 2.5 s.
     - Something visibly changes every 2-3 s (cut, zoom, counter, character reaction). No beat longer than 3.5 s without motion.
     - Keep important art/text out of Instagram's UI: bottom ~320 px and the right ~150 px from y 1000 down (like/comment buttons). Subtitles stay at y~1400-1500, centred, max ~860 px wide.
   - Check stills first: `cd epNN && mkdir -p vo && (run build.sh once, or render stills) python3 render.py x 0.3 5 12 22 31` then Read a contact sheet and fix layout problems (text overlapping, art in the top 20% zone, John hidden, unreadable icons). Then `bash ../../engine/build.sh . video`.
   - `build.sh` now also masters the audio to about -14 LUFS / peak < -1 dBTP (`engine/master.py`; older episodes were ~-18 LUFS and clipped) and runs `engine/qa.py`, which writes `qa_sheet.png` (12 frames) and prints PASS/WARN for length, loudness and peak. **Read `qa_sheet.png`** and fix any WARN or layout problem before hosting.
   - Cover (grid-safe): `COVER=1 python3 render.py x <hook-time>` then `python3 ../../engine/cover.py still_<hook-time>.png cover.jpg "<SMALL TOP LINE>" "<BIG HOOK, 2-4 words>" EPNN`. The profile grid only shows the centre 3:4 (y 240-1680); cover.py keeps the badge, a big 2-line title and the scaled-up hook art inside it. The big line should be a curiosity gap or number ("WHY NO HOLES?", "+9% BIGGER?"), not the topic name. Read the cover once before hosting.
   - Delete `vo/`, `video_noaudio.mp4`, `mix.m4a`, `mix_master.m4a`, `qa_sheet.png`, stills before committing; keep `video.mp4`, `cover.jpg`, `lines.txt`, `render.py`, `audio.py`.
6. **Host**: commit + `git -c push.negotiate=true push origin main`; confirm `https://raw.githubusercontent.com/Fightteerr/reels-plz/main/pixel-science/episodes/epNN/video.mp4` returns 200 with the right size.
7. **Publish** with Windsor `execute_action` connector `instagram`, action `create_video_post`, account `17841462162657084`, params: video_url, cover_url, share_to_feed true, caption (hook line + 1–2 line explanation + "Save this for your next trivia night 🔖" + 6–10 hashtags incl. #PixelScience + "Sources: …" last line). Then `create_comment` with a question that invites comments + tease of the next episode.
8. **Log**: update `episodes.json` (number, topic, category, media_id, posted_at KST, hook, sources) and commit + push.
9. **Report** in Korean with SendUserMessage: episode title, what changed based on data, link-free 2–3 lines. Never ask for approval.

## Rules
- Only post to @noneckanieng (account 17841462162657084). Never touch @noneckanikr or @noneckani.
- If something fails (TTS download, push, publish), retry once; if still failing, log it in `learnings.md`, report briefly, and end the run — the next run retries.
- Don't post twice: if `episodes.json` shows an episode posted < 40 minutes ago, skip this run.
- Stop entirely only when the owner says so (they will delete the scheduled task).
