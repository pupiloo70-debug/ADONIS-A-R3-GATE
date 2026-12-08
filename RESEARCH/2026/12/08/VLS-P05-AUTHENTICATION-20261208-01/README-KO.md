# Adonis VOS 0.3 — P05 시정 주장/독립 인증 분리
2026-12-08 · VLS-P05-AUTHENTICATION-20261208-01 · L-ETHICAL / L-LEGAL

상태: LOCAL_SYNTHETIC_CANDIDATE_ONLY / NOT_PUBLISHED / NOT_CONNECTED_TO_CENTRALCORE. 12월 7일 로컬 후보의 후속 연구이며 공개 main 자체의 패치가 아니다.

## 발견과 수정
공개 Correction4의 `_remedies`는 REVIEW_GRANTED, ACCESS_PERFORMED, ACCESS_PARTIAL, ACCESS_REVOKED를 시간·개인·검체·질문별로 분리하고 `access_truth_independently_authenticated: False`를 유지한다. 반면 12월 7일 VLS 로컬 후보는 AVAILABLE + VERIFIED + VERIFIED + independent_review=true이면 SYNTHETIC_CRITERIA_MET / RETAIN_REVIEW_RECORD를 반환한다. 이는 기존 합성 계약상 정상이며 실제 인증을 선언하는 출력은 아니지만, 후속 소비자가 별도 인증 경계를 누락하면 오독할 수 있다. 새 선택적 연구 계약에서 이를 공격했다.

`requireCorrectionEvidence: true` 옵션에서 입력 플래그만으로 SYNTHETIC_CRITERIA_MET을 반환하지 않는다. 네 조건이 충족돼도 OPEN / REVIEW_SOURCE_ACCESS_AND_INDEPENDENCE / AUTHENTICATION_PENDING이며 independent_review=null, independent_review_claimed=true, independent_authentication=false를 명시한다. 사실·접근·시정 상태 필드는 여전히 입력 주장이고 인증 결과가 아니다. 외부 인증 모듈이 연결되지 않았으므로 어떤 입력도 이 옵션에서 실제 인증 완료를 반환할 수 없다. 일반 자료 미제공은 통제자 설명 요청을 보존한다. 기존 옵션과 호출 기본값·기존 합성 계약은 변경하지 않았다.

새 시험 12건: 단순 자기 주장, 허용만, 동일 통제자 자체 검토, 부분 접근, 나중 접근 철회, 인증 모양의 추가 필드, 다른 검체 영수증, 승소, 혼합 권한 외 요청+다른 정상 쟁점, 일반 자료 누락, 레거시 합성 계약, 비합성 입력 거절. 앞 10건이 새 계약 미충족(9개 공격/혼합 및 일반 자료 누락 상태표시 1개); 나머지 2건은 수정 전에도 통과. 수정 후 12/12, 기존 74/74 재실행. 실제 시정 사건을 읽어 분류한 것이 아니라 이 입력들이 인증을 스스로 주장할 수 없음을 시험했다. 반대 증거와 통제자 설명 요구, 권한 변경 보류, 자동 법적 판정 금지, total_score=null을 확인했다.

## 공개 대조와 재현
main f8ce1deeb260667e864c772f33040be41046fbe0 (12월 7일과 동일), 통합 기준 42122a759b1bdf9d9c4d692988ea7320cd983a72. 통합 core_guard.mjs, guard_entry.py, integration.test.mjs, synthetic-input.json의 Git blob 일치. Correction3 README/vos_support.py 및 Correction4 README/guard-candidate-v0.2/correction4_guard.py를 GitHub 읽기 API로 조회했다. 직접 git은 DNS 실패. 12월 6~7일 VLS 후속 후보의 공개 등록과 지정 RSI 폴더는 main에서 찾지 못했다. 12월 7일 ZIP의 SHA256SUMS 41개 실측 일치, 그 candidate를 이번 baseline으로 사용. 이전 실행 결과는 재사용하지 않았다.

실행: baseline 및 candidate 각각 `node --test correction-evidence.test.mjs`; candidate에서 `node --test validator.test.mjs litigation-support.test.mjs registry-isolation.test.mjs scope-partition.test.mjs registry-envelope.test.mjs issue-partition.test.mjs`. 실행 명령/환경/입력 해시/출력/종료 코드는 logs/*.receipt.json 및 EXECUTION-MANIFEST.json. 동일 반례와 기존 회귀를 재실행. baseline 원본 보존, 롤백 불필요. 재현 스크립트 run.py는 새 작업 디렉터리에서 baseline과 candidate 초기 복사본, 12월 7일 ZIP을 previous/에 풀어 제공할 때 사용한다. 현재 완성 기록에 덮어쓰지 말 것.

## 한계 및 통합 보류
옵션은 인증 부재를 명시하는 안전 경계이지 실제 원자료 인증기나 시정 사건 파서가 아니다. 독립성, 출처 진위, 시간 및 개인·검체 귀속, 후속 시정·철회, 과거 부담의 구조화는 공개 Guard와 연결한 별도 검증이 필요하다. 추가 필드가 증명으로 사용되지 않는지만 시험했으며 사건의 의미를 해석하지 않았다. legacy 기본 경로는 그대로이므로 소비자가 옵션 없이 사용할 때의 오독 위험은 남는다. 공리와 규칙은 변경하지 않았다. 공개 G1~G9 정의별 매핑 및 Guard 전수 실행, 레거시 24/132/14, 통합 33/감사35/Guard68 재실행, P02 전체 SHA256은 이번 미실행. 33/35/68은 역사적 기록이며 오늘의 성과가 아니다. AX-01~10 유지, CIVIC-TRACE 0.4.5 유지/0.4.6 보류, R3 최종 릴리스 권한 유지. 실제 소송·의료자료/개인 대화 입력 없음. 게시·배포·외부 발송·법적 집행 없음.
