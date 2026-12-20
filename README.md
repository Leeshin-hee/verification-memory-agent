# Recall · CSV 오류 해결 멀티 에이전트

Python 3.12에서 실행. 교수자 ch9_starter의 설정, 조항 분할, MCP 도구, LangGraph 중단과 재개를 수정했다. Google 임베딩은 로컬 문자 TF-IDF로 대체했다. 기본 응답은 검색된 규칙에 따라 정형 문장을 조합한다. LLM 실험 결과로 해석할 수 없다.

## Windows PowerShell

압축 해제 후 이 README와 같은 위치에서 실행한다.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe project.py excel "CSV 저장 오류 고쳐줘"
.\.venv\Scripts\python.exe project.py erp "CSV 저장 오류 고쳐줘"
.\.venv\Scripts\python.exe project.py erp "또 실패해서 답답해. CSV 저장 오류 고쳐줘"
```

순서대로 y, n, y를 입력한다. 두 번째 거절로 세 번째 입력의 초기 상태가 유지된다. profile은 실제 MCP 도구에 전달하는 모의 환경 설정이다. 사용자가 명시적으로 y를 입력하면 예제 코드를 임시 폴더에서 실행한다. 성공 시 runtime/export.py와 history.json이 갱신된다. 실패 시 실패 조합만 기록한다. 새 제안에도 재승인이 필요하다. 예제 전용 단일 사용자 환경에서만 사용하고 runtime에 개인 파일을 두지 않는다. handoff는 화면 표시이며 외부 전송은 없다. 서버 자체에는 인증 기능이 없으며 로컬 stdio 전용이다.

## 재현

```powershell
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe evaluate.py
```

demo.py는 임시 폴더에서 승인 입력을 자동화한다. 첨부 demo.jsonl은 예시 실행 원문이다. evaluate.py는 연속 사용과 구분해 각 사례의 과거 기억을 주입하고 results.csv를 다시 쓴다. old/new는 프로필, encoding은 과거 값, failure는 현 프로필에 대한 BOM 없는 후보의 실패 기록 유무다. first, bom, delimiter는 첫 실행 성공 여부이며 retry는 추가 실행 수다. reuse, change, merge, full, spec 순으로 첫 성공 12, 36, 60, 66, 72건을 기대한다. 기본 full은 연구용이다. 명세가 완전하면 --policy spec을 권장한다.

## 선택적 생성형 RAG

GEMINI_API_KEY와 사용 가능한 GEMINI_MODEL을 로컬 환경 변수로 지정하면 검색 조항과 프로필을 Gemini에 보내 추가 설명을 생성한다. 키는 저장하지 않는다. 외부 호출 경로는 미검증이며 기본 실험과 데모에서는 꺼져 있다. 설명은 실행 정책을 변경하지 않는다. 실제 문서나 민감정보를 넣지 않는다. 기본 모드로 돌아갈 때는 키 환경 변수를 해제한다.

## 범위

CSV 구분자와 BOM만 다룬다. 문서의 1.1 및 1.2 문구, 설정과 검증 규칙은 서로 맞춰야 한다. 기존 코드 전체를 편집하지 않는다. 감정 어휘는 부정문을 오해할 수 있다. 배포 전 강의 코드의 공개 허용 범위를 확인한다. 공개 저장소에는 이 폴더의 소스와 비식별 예제만 포함한다.
