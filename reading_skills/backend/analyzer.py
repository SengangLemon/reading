"""
Rule-based passage analyzer for CSAT English Reading
"""
import re
from typing import Optional, List, Dict, Any

# ── Question type metadata ────────────────────────────────────────────────────

QUESTION_TYPES: Dict[str, dict] = {
    "purpose":        {"label": "글의 목적", "description": "글쓴이가 글을 쓴 목적 파악", "key_techniques": ["의도 동사 탐색(request/inform/complain)", "수신자·발신자 파악", "첫·마지막 문장 집중"]},
    "mood":           {"label": "심경·분위기", "description": "인물 심경 또는 글의 분위기 파악", "key_techniques": ["감정 형용사·부사 추적", "전반부·후반부 감정 분리", "배경 묘사 어휘 확인"]},
    "main_idea":      {"label": "주제·요지", "description": "글 전체 핵심 메시지 파악", "key_techniques": ["역접(however) 뒤 문장 확인", "반복 키워드 추출", "첫·마지막 문장 비교"]},
    "title":          {"label": "제목", "description": "글 전체를 함축하는 제목 추론", "key_techniques": ["주제문 명사구 압축", "비유 표현 확인", "범위 크기 조정"]},
    "blank":          {"label": "빈칸 추론", "description": "논리 흐름에서 빠진 핵심 개념 추론", "key_techniques": ["빈칸 앞뒤 2문장 집중", "예시 직전 문장 = 주제문", "보기 대입 후 흐름 검증"]},
    "grammar":        {"label": "어법", "description": "어법상 옳은/틀린 표현 찾기", "key_techniques": ["수일치 확인", "분사 능동/수동 판단", "관계사 선행사 분석", "병렬 구조 확인"]},
    "order":          {"label": "글의 순서", "description": "단락 배열 순서 찾기", "key_techniques": ["지시어(this/these) 추적", "정관사 the 선행 명사 확인", "부정관사 = 도입부"]},
    "insert":         {"label": "문장 삽입", "description": "주어진 문장의 삽입 위치 찾기", "key_techniques": ["삽입 문장 지시어 분석", "역접 연결어 위치 확인", "앞뒤 단절 위치 탐색"]},
    "irrelevant":     {"label": "무관한 문장", "description": "흐름과 관계없는 문장 찾기", "key_techniques": ["주제 키워드 부재 문장 탐색", "제거 후 자연스러움 확인"]},
    "summary":        {"label": "요약문 완성", "description": "지문을 요약한 문장의 빈칸 채우기", "key_techniques": ["요약문 구조 파악", "두 빈칸 의미 관계 확인", "본문 핵심어 대응"]},
    "true_false":     {"label": "내용 일치/불일치", "description": "지문 내용과 보기 일치 여부 확인", "key_techniques": ["보기 순서 = 지문 순서", "숫자·고유명사 우선 확인"]},
    "vocab":          {"label": "어휘", "description": "문맥상 어색한 어휘 찾기", "key_techniques": ["문맥 방향성 확인", "반의어 삽입 패턴"]},
    "long_passage":   {"label": "장문 독해", "description": "장문 지문 복수 문항", "key_techniques": ["문항 먼저 확인", "인물·시간·장소 변화 메모", "12분 시간 관리"]},
}

SOLVING_TECHNIQUES: Dict[str, dict] = {
    "keyword_tracking":    {"name": "핵심어 추적", "description": "반복 등장 명사구 = 핵심 개념", "applicable_types": ["main_idea","title","blank"], "steps": ["반복 명사구 3개 추출","선택지와 대조","범위 크기 확인"]},
    "discourse_marker":    {"name": "연결어 분석", "description": "however/therefore 등 논리 신호어 활용", "applicable_types": ["main_idea","blank","order","insert"], "steps": ["역접 위치 표시","인과 위치 표시","방향성 결정"]},
    "referential_tracking":{"name": "지시어 추적", "description": "this/these/the 선행사 추적", "applicable_types": ["order","insert"], "steps": ["지시어 확인","선행사 탐색","단락 연결 확정"]},
    "topic_sentence":      {"name": "주제문 식별", "description": "첫/마지막 문장 + 역접 뒤 문장", "applicable_types": ["main_idea","title","blank"], "steps": ["첫 문장 확인","마지막 문장 확인","역접 뒤 확인","일치하면 주제문 확정"]},
    "emotion_tracking":    {"name": "감정어 추적", "description": "전반부/후반부 감정 형용사·동사", "applicable_types": ["mood"], "steps": ["감정어 모두 표시","전반/후반 분류","변화 방향 결정"]},
    "syntax_analysis":     {"name": "구문 분석", "description": "주어-동사 수일치, 분사, 관계사", "applicable_types": ["grammar"], "steps": ["밑줄 문법 포인트 분류","수일치/분사/관계사 순서로 점검"]},
}

# ── Discourse markers ─────────────────────────────────────────────────────────

CONTRAST   = ["however","but","yet","rather","instead","nonetheless","on the contrary","in contrast","while","whereas"]
CAUSAL     = ["therefore","thus","hence","consequently","as a result","so","accordingly"]
EXAMPLE    = ["for example","for instance","such as","specifically","to illustrate","namely"]
RESTATE    = ["in other words","that is","i.e.","to put it simply","in short","in brief"]
ADDITION   = ["furthermore","moreover","in addition","besides","additionally","also","what is more"]
EMPHASIS   = ["above all","most importantly","indeed","in fact","especially","notably","above all"]
SEQUENCE   = ["first","second","third","then","next","after that","finally","lastly","subsequently"]
CONCESSION = ["although","even though","despite","in spite of","granted that","admittedly"]


class PassageAnalyzer:
    """Rule-based analyzer that extracts logical structure from English passages."""

    def analyze(self, passage_text: str,
                question_type: Optional[str] = None,
                question_text: Optional[str] = None,
                options: Optional[List[str]] = None) -> dict:

        sentences = self._split_sentences(passage_text)
        markers   = self._find_markers(passage_text)
        keywords  = self._extract_keywords(passage_text)
        detected  = question_type or self._detect_type(passage_text, question_text or "")
        topic     = self._find_topic_sentence(sentences, passage_text)

        type_info = QUESTION_TYPES.get(detected, QUESTION_TYPES["main_idea"])
        guide     = self._build_guide(detected, markers, topic)
        difficulty = self._estimate_difficulty(passage_text, detected)

        return {
            "detected_type":      detected,
            "type_label":         type_info["label"],
            "type_description":   type_info["description"],
            "solving_techniques": [SOLVING_TECHNIQUES[k] for k in type_info.get("key_techniques", []) if k in SOLVING_TECHNIQUES],
            "key_sentences":      [sentences[0], sentences[-1]] if len(sentences) >= 2 else sentences,
            "topic_sentence":     topic,
            "logical_connectors": markers,
            "keyword_tracking":   keywords[:8],
            "discourse_markers":  self._list_markers_found(passage_text),
            "summary":            self._summarize(sentences, topic, detected),
            "step_by_step_guide": guide,
            "difficulty_estimate": difficulty,
            "recommended_approach": type_info["key_techniques"][0] if type_info.get("key_techniques") else "",
        }

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _split_sentences(self, text: str) -> List[str]:
        raw = re.split(r'(?<=[.!?])\s+', text.strip())
        return [s.strip() for s in raw if len(s.strip()) > 10]

    def _find_markers(self, text: str) -> List[dict]:
        lower = text.lower()
        found = []
        for word in CONTRAST:
            if word in lower:
                found.append({"word": word, "type": "역접", "meaning": "앞 내용 반전 — 뒤가 핵심"})
        for word in CAUSAL:
            if word in lower:
                found.append({"word": word, "type": "인과", "meaning": "앞 원인 → 뒤 결론"})
        for word in EXAMPLE:
            if word in lower:
                found.append({"word": word, "type": "예시", "meaning": "직전 문장이 주제문"})
        for word in EMPHASIS:
            if word in lower:
                found.append({"word": word, "type": "강조", "meaning": "뒤 내용이 핵심"})
        return found

    def _list_markers_found(self, text: str) -> List[str]:
        lower = text.lower()
        all_markers = CONTRAST + CAUSAL + EXAMPLE + RESTATE + ADDITION + SEQUENCE + CONCESSION
        return [m for m in all_markers if m in lower]

    def _extract_keywords(self, text: str) -> List[str]:
        words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        stop = {"this","that","they","them","their","with","from","have","been","were",
                "which","when","what","also","more","than","some","into","over","such",
                "will","would","could","should","does","each","both","very","just","only"}
        freq: Dict[str, int] = {}
        for w in words:
            if w not in stop:
                freq[w] = freq.get(w, 0) + 1
        return [w for w, _ in sorted(freq.items(), key=lambda x: -x[1]) if freq[w] >= 2]

    def _detect_type(self, passage: str, question: str) -> str:
        q = question.lower()
        if any(w in q for w in ["목적","purpose","why.*written","i am writing"]):
            return "purpose"
        if any(w in q for w in ["심경","분위기","mood","feeling","atmosphere"]):
            return "mood"
        if any(w in q for w in ["제목","title"]):
            return "title"
        if any(w in q for w in ["빈칸","blank","___"]):
            return "blank"
        if any(w in q for w in ["순서","order","다음에 올"]):
            return "order"
        if any(w in q for w in ["삽입","insert","들어갈 위치"]):
            return "insert"
        if any(w in q for w in ["무관","irrelevant","흐름과 관계"]):
            return "irrelevant"
        if any(w in q for w in ["어법","grammar","grammatically"]):
            return "grammar"
        if any(w in q for w in ["요약","summary"]):
            return "summary"
        if any(w in q for w in ["일치","불일치","true","false","내용"]):
            return "true_false"
        return "main_idea"

    def _find_topic_sentence(self, sentences: List[str], text: str) -> Optional[str]:
        lower = text.lower()
        # 역접 뒤 문장 우선
        for marker in CONTRAST:
            for i, s in enumerate(sentences):
                if marker in s.lower() and i + 1 < len(sentences):
                    return sentences[i + 1]
        # 마지막 문장
        if sentences:
            return sentences[-1]
        return None

    def _build_guide(self, q_type: str, markers: List[dict], topic: Optional[str]) -> List[str]:
        type_info = QUESTION_TYPES.get(q_type, {})
        base = [f"이 지문의 유형: {type_info.get('label', q_type)}"]
        if markers:
            contrast = [m["word"] for m in markers if m["type"] == "역접"]
            causal   = [m["word"] for m in markers if m["type"] == "인과"]
            if contrast:
                base.append(f"역접 연결어 발견: {', '.join(contrast)} → 이후 문장이 핵심 방향")
            if causal:
                base.append(f"인과 연결어 발견: {', '.join(causal)} → 앞이 원인, 뒤가 결론")
        if topic:
            preview = topic[:80] + "..." if len(topic) > 80 else topic
            base.append(f"주제문 후보: \"{preview}\"")
        for technique in type_info.get("key_techniques", []):
            base.append(f"적용 기법: {technique}")
        return base

    def _summarize(self, sentences: List[str], topic: Optional[str], q_type: str) -> str:
        label = QUESTION_TYPES.get(q_type, {}).get("label", q_type)
        if not sentences:
            return f"[{label}] 지문을 분석할 수 없습니다."
        first = sentences[0][:60]
        return f"[{label}] 총 {len(sentences)}문장. 도입: \"{first}...\" | 주제문 후보: {topic[:60] if topic else '없음'}..."

    def _estimate_difficulty(self, text: str, q_type: str) -> str:
        words = text.split()
        avg_len = sum(len(w) for w in words) / max(len(words), 1)
        if q_type in ("blank", "summary", "long_passage") or avg_len > 6.5:
            return "상"
        if q_type in ("order", "insert", "grammar", "irrelevant") or avg_len > 5.5:
            return "중"
        return "하"
