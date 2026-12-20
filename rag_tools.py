"""ch9 조항 분할 유지. 로컬 문자 TF-IDF 검색."""

import re
from functools import lru_cache
from sklearn.feature_extraction.text import TfidfVectorizer
from langchain_core.documents import Document
import config


def split_articles(docs):
    """조항 번호(1.1 등)부터 다음 조항 전까지 보존. 페이지 경계도 이어 붙임."""
    text = ""
    spans = []
    for d in docs:
        start = len(text)
        text += d.page_content + "\n"
        spans.append((start, len(text), d.metadata))
    starts = list(re.finditer(r"(?m)^\s*(\d+\.\d+)\s+", text))
    if not starts:
        raise ValueError(
            "조항 번호를 찾지 못함. '1.1 조항 이름: 내용' 형식으로 문서를 작성하세요."
        )
    result = []
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        content = text[m.start() : end].strip()
        # 다음 장 제목은 조항 내용이 아니므로 제거
        content = re.split(r"(?m)^제\d+장\s", content)[0].strip()
        meta = next(dict(md) for a, b, md in spans if a <= m.start() < b)
        meta["article"] = m.group(1)
        result.append(Document(page_content=content, metadata=meta))
    return result


@lru_cache(maxsize=1)
def build_store(text):
    docs = split_articles([Document(page_content=text)])
    v = TfidfVectorizer(analyzer="char", ngram_range=(2, 4))
    return docs, v, v.fit_transform([d.page_content for d in docs])


def search_policy(query):
    docs, v, x = build_store(config.DOC_FILE.read_text(encoding="utf8"))
    scores = (x @ v.transform([query]).T).toarray().ravel()
    return [
        docs[i].page_content
        for i in (-scores).argsort()[: config.TOP_K]
        if scores[i] > 0
    ]
