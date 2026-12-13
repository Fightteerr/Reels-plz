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
5. **Build**: `cp -r pixel-science/episodes/ep01 pixel-science/episodes/epNN` (NN = zero-padded number), then rewrite in it:
   - `lines.txt` — `ID|sentence` per narration sentence (IDs N1-1… by scene).
   - `render.py` — keep the engine parts (palette, John sprite & `draw_john`, backgrounds, glow, fonts, subtitles, upscale, overlay) and rewrite: the `VO` list (start times, subtitle text, keyword set), `SCENES`, the five `sceneN()` functions, scene labels/counters in `overlay_text`, the title text (EPNN + question), and the timing constants. Write numbers in narration as words if TTS reads digits badly, and use `SPOKEN_LEN` so subtitles show digits.
   - `audio.py` — only the SFX cue lines near the end (one SFX per scene: pop / zoom / sparkle).
   - Check stills first: `cd epNN && mkdir -p vo && (run build.sh once, or render stills) python3 render.py x 0.3 5 12 22 31` then Read a contact sheet and fix layout problems (text overlapping, art in the top 20% zone, John hidden, unreadable icons). Then `bash ../../engine/build.sh . video`.
   - Cover: `python3 render.py x <hook-time>` → save as `cover.jpg` (JPEG, RGB) — must have the title text and a visual hook.
   - Delete `vo/`, `video_noaudio.mp4`, `mix.m4a`, stills before committing; keep `video.mp4`, `cover.jpg`, `lines.txt`, `render.py`, `audio.py`.
6. **Host**: commit + `git -c push.negotiate=true push origin main`; confirm `https://raw.githubusercontent.com/Fightteerr/reels-plz/main/pixel-science/episodes/epNN/video.mp4` returns 200 with the right size.
7. **Publish** with Windsor `execute_action` connector `instagram`, action `create_video_post`, account `17841462162657084`, params: video_url, cover_url, share_to_feed true, caption (hook line + 1–2 line explanation + "Save this for your next trivia night 🔖" + 6–10 hashtags incl. #PixelScience + "Sources: …" last line). Then `create_comment` with a question that invites comments + tease of the next episode.
8. **Log**: update `episodes.json` (number, topic, category, media_id, posted_at KST, hook, sources) and commit + push.
9. **Report** in Korean with SendUserMessage: episode title, what changed based on data, link-free 2–3 lines. Never ask for approval.

## Rules
- Only post to @noneckanieng (account 17841462162657084). Never touch @noneckanikr or @noneckani.
- If something fails (TTS download, push, publish), retry once; if still failing, log it in `learnings.md`, report briefly, and end the run — the next run retries.
- Don't post twice: if `episodes.json` shows an episode posted < 40 minutes ago, skip this run.
- Stop entirely only when the owner says so (they will delete the scheduled task).
