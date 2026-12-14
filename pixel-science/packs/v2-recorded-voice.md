# Pack: Why does your recorded voice sound so different? (owner pick, 2026-12-14)

엔진 F 좌우 비교 / 도메인 body / 오너 지정 주제 (다음 편에 우선 제작, 그 다음 편부터 로테이션 D로 복귀).
코드 엔진(templates/v2)으로 제작. 아래 AI 영상 프롬프트는 쓰지 않음.

- 가설: "내 목소리 듣기 싫어하는 친구"라는 구체적 공유 상대가 있으면 공유율이 지난 편들(공유 0)보다 오른다.
- 변수 1개: 공유 문장을 캡션이 아니라 마지막 화면 자막으로 직접 띄운다.
- 길이 30초.

## 스테이지 맵
- 0-2s 훅: John이 헤드폰으로 자기 녹음 목소리를 듣고 움찔. 라벨 THAT'S NOT MY VOICE?!
- 2-6s 사건: 화면 좌우 분할. 왼쪽 YOU HEAR / 오른쪽 THEY HEAR. 같은 입 모양, 파형만 다름 (왼쪽 두껍고 따뜻한 주황, 오른쪽 얇은 파랑).
- 6-14s 원리 1 (왼쪽): 머리 단면, 소리가 공기 + 두개골 뼈 진동(주황 물결)으로 귀에 도달, 저음 추가. 라벨 AIR + BONE.
- 14-22s 원리 2 (오른쪽): 마이크는 공기 소리만, 뼈는 회색으로 정지. 얇고 높은 파형. 라벨 AIR ONLY.
- 22-27s 요약 (저장 프레임): 좌우 파형 비교 고정, John이 하나씩 가리킴. 라벨 SAME VOICE. DIFFERENT PATH.
- 27-30s 공유 + 루프: 화면 자막 "Send this to someone who hates their voice." 후 첫 구도로 복귀.

## SFX
헤드폰 블립, 왼쪽 따뜻한 저음 험, 오른쪽 얇은 고음 버즈, 잔잔한 칩튠.

## 나레이션 (EN)
That's not my voice?! Actually, it is. When you speak, you hear your voice through the air and through your skull. Bone adds deep, warm tones. A recording only captures the air, so your voice sounds thinner and higher. Everyone else has always heard the recording version.

## 캡션 / 댓글
- 캡션 훅: Your real voice is the one you hate 😭 (런북 v2 캡션 형식대로 스테이지 번호 줄, 저장 문구, 공유 문구, 해시태그, Source 줄 추가)
- 댓글: Be honest. Do you hate your recorded voice too? → 런북 규칙(예/아니오 금지)에 맞춰 "Which sounds weirder to you: voice notes, videos, or voicemail?" 로 사용.

## 출처 (제작 시 웹 검색으로 재확인)
골전도(bone conduction)로 자기 목소리 저음이 강조된다는 설명: 이비인후과/청각학 자료로 확인할 것.
