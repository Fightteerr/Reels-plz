이번 편: 엔진 F / 도메인 body / 사이클 1 (오너 지정 주제, 로테이션 밖 - rotation.next는 D 4번째 유지)
가설: 공유 문장을 캡션이 아니라 마지막 화면(루프 구간 2초)에 직접 띄우면, v2 편들(EP20/EP21 공유 0)보다 공유율이 오른다.
바꾼 변수: 공유 문장 (화면 표시 "SEND THIS TO SOMEONE WHO HATES THEIR VOICE"; 그 2초를 위해 루프 시작 24.5 -> 24.0 s, 총 길이 26 s 그대로)

# Why Does Your Recorded Voice Sound So Different? (EP22, v2, code engine from templates/v2, pack: packs/v2-recorded-voice.md)
- Engine F SPLIT, domain body. Gate 22/25: relatable 5 (everyone hates their voice note), visible change 4 (wave thick vs thin), stages 4 (air / bone / mic), twist 5 (others hear the "weird" version), labels 4.
- Stage map: hook (voice note plays, thin waves hit John, he flinches; no title) -> REWIND/SLOW -> push into the phone speaker, dissolve to split YOU HEAR | MIC HEARS -> PATH 1 AIR (blue dots mouth -> ear, both sides) -> PATH 2 SKULL BONE (orange rings through the skull to the cochlea, left wave gets a big low orange wave) -> MIC: AIR ONLY (grey crossed bone, thin high wave) -> payoff in hook framing: phone shows both waves, SAME VOICE / DIFFERENT PATH -> save frame (3 rows) -> loop with on-screen share line.
- Narration 35 words (lines.txt), none in 0-3 s. 26.0 s, -14.8 LUFS / -1.4 dBTP. Pack length 30 s not used (one variable only; template length kept).
- Share line (screen + caption): Send this to someone who hates their voice.
- First comment: Which version of your voice makes you cringe most: 🎤 voice notes, 🎥 videos or 📞 voicemail?
- Facts (2026-12-14): Sci Am (Hullar): sound also travels "directly to the cochlea"; "the mechanical properties of your head enhance its deeper, lower-frequency vibrations"; on a recording "the bone-conducted pathway ... is eliminated". The Conversation/PopSci (Bhatt 2021): bone conduction "appears to boost the lower frequencies"; recorded voice "can sound thinner and higher pitched"; "we may actually sound more like our recorded voice to others".
- [확인 필요] "Others hear the recording version" is hedged in the source ("may") -> not narrated; save frame says "MICS + RECORDINGS", caption says "closer to what others hear". Wave shapes are illustrative.
- QA: order air -> bone -> mic OK, one callout at a time, John only in hook + loop, loop end ~= frame 0, cover = split frame inside the grid crop.
