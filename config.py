"""ch9_starter 설정을 CSV 프로젝트에 맞게 수정."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERVICE = "Recall | 따릉이 CSV 수정 도우미"
DOC_FILE = ROOT / "data/spec.txt"
TOP_K = 3
STYLE_RULES = {
    "답답함": "여러 번 시도하느라 힘드셨겠어요. 실패 기록부터 확인했습니다.",
    "불안": "먼저 검사 범위를 설명할게요. 승인 전에는 파일을 바꾸지 않습니다.",
    "중립": "현재 설정과 문서에서 확인한 수정안입니다.",
}
CASES = ["CSV 저장 오류 고쳐줘", "또 실패해서 답답해. CSV 저장 오류 고쳐줘"]
SEP = {"excel": ",", "erp": ";", "tab": "\t"}
