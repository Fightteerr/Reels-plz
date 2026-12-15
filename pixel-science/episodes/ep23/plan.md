이번 편: 엔진 C / 도메인 body / 사이클 1 (오너 지정 주제, 로테이션 밖 - rotation.next는 D 4번째 유지)
가설: 훅 순간(0.45 s)에 한 단어 "FALLING?!"을 화면에 띄우면 3초 스킵률이 EP21/EP22(약 60%)와 EP20(42%)보다 낮아진다.
바꾼 변수: 훅 방식 (무텍스트 사건 훅 -> 사건 훅 + 한 단어 "FALLING?!"). 그 외(26 s, 3단계, 라벨 1개씩, 공유 문장은 캡션만)는 EP20 C 기준 유지. 팩의 "공유 문장 화면 표시"는 EP22에서 이미 실패(공유 0)해서 쓰지 않음.

# Why Do You Jolt Awake as You Fall Asleep? (EP23, v2 code engine, pack: packs/v2-hypnic-jerk.md)
- Gate 22/25: relatable 5, visible change 4 (whole-body jolt), stages 5 (relax -> misread -> signal -> jolt), twist 4 (brain "catches" a fall that never happened), labels 4.
- Stage map: hook = sleeper in bed jolts (shock lines, eyes open), REWIND/SLOW -> zoom into head -> DRIFTING OFF: muscles go limp (red -> blue, blue dots up the cord) -> SPLIT SECOND: brain flashes red, thought bubble with falling figure (MISREAD) -> ALL AT ONCE: yellow zaps down the cord, every muscle contracts (WAKE-UP SIGNAL, JOLT) -> payoff same bed framing: jolt, then back to sleep (USUALLY HARMLESS) -> save frame THE FALLING JOLT (4 rows) -> loop to sleeping frame 0.
- Narration (32 words): lines.txt. Nothing over 0-3 s. Night bedroom is drawn on warm cream with a night window (v2: no dark backgrounds), not the pack's navy.
- Facts (Live Science, "Why Do People 'Twitch' When Falling Asleep?"): "60 to 70 percent of people experience them"; happen in "the transitional period between wakefulness and sleep"; the brain "misinterprets the relaxation as a sign that the sleeping primate is falling" is a popular hypothesis, researchers "are also unsure why" -> narrated with "may"; "completely normal and nothing to be concerned about" (Drerup) -> "usually harmless". Possible triggers (caffeine, stress, sleep loss, evening exercise) left out ("conclusive research is lacking").
- [확인 필요] "wake-up signal to every muscle" is a simplification of a sudden involuntary muscle contraction (myoclonus); the misread-fall idea is a hypothesis, not proven. Wikipedia could not be read this run.
- QA: PASS 26.0 s / -14.9 LUFS / -1.4 dBTP; stage order OK; one label at a time; John only in hook + loop; loop ends on frame 0.
