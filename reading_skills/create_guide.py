"""
수능 영어 독해 완벽 가이드 PDF — 완전판
실행: python3 create_guide.py
"""
import subprocess, sys, urllib.request, os

def install(pkg):
    subprocess.check_call([sys.executable, "-m", "pip", "install", pkg, "-q"])

try:
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak, HRFlowable, KeepTogether
    )
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
except ImportError:
    install("reportlab")
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak, HRFlowable, KeepTogether
    )
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

# ── 한국어 TTF 폰트 자동 탐색 & 다운로드 ────────────────────────────────────
def get_korean_font() -> str:
    candidates = [
        '/System/Library/Fonts/Supplemental/AppleGothic.ttf',
        '/Library/Fonts/NanumGothic.ttf',
        os.path.expanduser('~/Library/Fonts/NanumGothic.ttf'),
        '/usr/share/fonts/truetype/nanum/NanumGothic.ttf',
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                pdfmetrics.registerFont(TTFont('_TEST', p))
                return p
            except Exception:
                continue
    save_dir = os.path.expanduser('~/Library/Fonts')
    os.makedirs(save_dir, exist_ok=True)
    save_path = os.path.join(save_dir, 'NanumGothic.ttf')
    print("  한국어 폰트(NanumGothic) 다운로드 중...")
    urllib.request.urlretrieve(
        'https://github.com/google/fonts/raw/main/ofl/nanumgothic/NanumGothic-Regular.ttf',
        save_path
    )
    print("  완료.")
    return save_path

_fp = get_korean_font()
pdfmetrics.registerFont(TTFont('KOR', _fp))
KOR = 'KOR'
W, H = A4

# ── 스타일 ───────────────────────────────────────────────────────────────────
def S(name, **kw):
    return ParagraphStyle(name, fontName=KOR, **kw)

C = {
    'navy':   colors.HexColor('#1a3a5c'),
    'blue':   colors.HexColor('#2c5f8a'),
    'lblue':  colors.HexColor('#4a6fa5'),
    'sky':    colors.HexColor('#e8f0fa'),
    'lsky':   colors.HexColor('#f0f5ff'),
    'yellow': colors.HexColor('#fff8e6'),
    'red':    colors.HexColor('#fff0f0'),
    'green':  colors.HexColor('#f0fff4'),
    'amber':  colors.HexColor('#f0a500'),
    'dred':   colors.HexColor('#c0392b'),
    'dgreen': colors.HexColor('#27ae60'),
    'lgray':  colors.HexColor('#f7f7f7'),
    'gray':   colors.HexColor('#cccccc'),
    'dgray':  colors.HexColor('#555555'),
}

ST = {
    'cover_title': S('ct', fontSize=30, leading=42, textColor=C['navy'], spaceAfter=10),
    'cover_sub':   S('cs', fontSize=14, leading=22, textColor=C['lblue'], spaceAfter=6),
    'cover_info':  S('ci', fontSize=11, leading=18, textColor=C['dgray']),
    'h1':  S('h1', fontSize=15, leading=22, spaceBefore=12, spaceAfter=6,
             textColor=C['navy'], backColor=C['sky'], borderPad=5),
    'h2':  S('h2', fontSize=12, leading=18, spaceBefore=8, spaceAfter=4,
             textColor=C['blue']),
    'h3':  S('h3', fontSize=11, leading=16, spaceBefore=5, spaceAfter=3,
             textColor=C['lblue']),
    'body': S('body', fontSize=10, leading=17, spaceAfter=4),
    'body_sm': S('body_sm', fontSize=9, leading=15, spaceAfter=3),
    'bullet': S('bullet', fontSize=10, leading=16, leftIndent=14, spaceAfter=3),
    'bullet_sm': S('bullet_sm', fontSize=9, leading=15, leftIndent=12, spaceAfter=2),
    'passage': S('passage', fontSize=9.5, leading=16, leftIndent=8,
                 backColor=C['lgray'], borderColor=C['gray'],
                 borderWidth=0.5, borderPad=8, spaceAfter=6),
    'box':  S('box', fontSize=10, leading=16, leftIndent=10,
              backColor=C['lsky'], borderColor=C['lblue'],
              borderWidth=1, borderPad=6, spaceAfter=6),
    'tip':  S('tip', fontSize=10, leading=16, leftIndent=10,
              backColor=C['yellow'], borderColor=C['amber'],
              borderWidth=1, borderPad=6, spaceAfter=6),
    'warn': S('warn', fontSize=10, leading=16, leftIndent=10,
              backColor=C['red'], borderColor=C['dred'],
              borderWidth=1, borderPad=6, spaceAfter=6),
    'good': S('good', fontSize=10, leading=16, leftIndent=10,
              backColor=C['green'], borderColor=C['dgreen'],
              borderWidth=1, borderPad=6, spaceAfter=6),
    'tbl_hdr': S('th', fontSize=10, leading=14, textColor=colors.white),
    'tbl_hdr_sm': S('ths', fontSize=9, leading=13, textColor=colors.white),
    'tbl_cell': S('tc', fontSize=9, leading=14),
    'tbl_cell_sm': S('tcs', fontSize=8.5, leading=13),
    'eng': S('eng', fontSize=9.5, leading=15, leftIndent=8,
             textColor=colors.HexColor('#1a3a5c')),
    'label': S('label', fontSize=9, leading=13, textColor=C['dgray']),
}

def P(t, s='body'):   return Paragraph(t, ST[s])
def SP(h=6):          return Spacer(1, h)
def HR():             return HRFlowable(width='100%', thickness=0.5,
                                        color=C['gray'], spaceAfter=4, spaceBefore=4)

def section_table(data, col_w, hdr_color=None):
    hc = hdr_color or C['navy']
    tbl = Table(data, colWidths=col_w)
    tbl.setStyle(TableStyle([
        ('BACKGROUND',    (0,0),(-1,0), hc),
        ('FONTNAME',      (0,0),(-1,-1), KOR),
        ('FONTSIZE',      (0,0),(-1,-1), 9),
        ('ROWBACKGROUNDS',(0,1),(-1,-1), [C['lsky'], colors.white]),
        ('GRID',          (0,0),(-1,-1), 0.4, C['gray']),
        ('VALIGN',        (0,0),(-1,-1), 'MIDDLE'),
        ('TOPPADDING',    (0,0),(-1,-1), 5),
        ('BOTTOMPADDING', (0,0),(-1,-1), 5),
    ]))
    return tbl

# ════════════════════════════════════════════════════════════════════════════
#  콘텐츠 데이터
# ════════════════════════════════════════════════════════════════════════════

EXAM_OVERVIEW = {
    'total': '45문항 / 70분',
    'sections': [
        ('듣기', '1~17번', '17문항', '약 25분', '비교적 쉬움'),
        ('읽기', '18~45번', '28문항', '약 45분', '난도 집중'),
    ],
    'reading_map': [
        ('18~19', '2문항', '글의 목적 / 심경·분위기'),
        ('20~22', '3문항', '요지·주장 / 주제 / 제목'),
        ('23~24', '2문항', '어법 / 어휘'),
        ('25~30', '6문항', '내용일치·불일치 / 안내문'),
        ('31~32', '2문항', '밑줄 함축 의미 / 빈칸(단어)'),
        ('33~34', '2문항', '빈칸(구·절)'),
        ('35',    '1문항', '무관한 문장'),
        ('36~37', '2문항', '글의 순서'),
        ('38~39', '2문항', '문장 삽입'),
        ('40',    '1문항', '요약문 완성'),
        ('41~42', '2문항', '장문 독해 1 (제목·어휘)'),
        ('43~45', '3문항', '장문 독해 2 (순서·내용)'),
    ],
    'grade1_tip': '1등급 컷은 보통 원점수 89~92점(100점 만점 기준). 읽기 파트에서 2~3문항 실수가 2등급 경계선.',
}

TYPES = [
    {
        'no': '유형 01', 'name': '글의 목적 파악', 'eng': 'Purpose of Writing',
        'nums': '18번', 'freq': '★★★☆☆', 'diff': '하',
        'desc': '편지·이메일·공지 등 실용문에서 글쓴이가 글을 쓴 이유를 찾는 유형. '
                '수능에서 18번에 고정 출제되며 대부분 정답이 명시적으로 드러난다.',
        'patterns': [
            '수신자(Dear ~)와 발신자(Sincerely ~) 확인 → 관계와 맥락 파악',
            '글의 첫 단락 또는 마지막 단락에 목적 문장 집중',
            '요청(request/ask/would like) / 항의(complain/dissatisfied) / 안내(inform/notify) 동사 탐색',
            '보기 5개는 대부분: 요청·항의·안내·감사·문의 중 하나',
            '부정적 톤(disappointed/unfortunately) → 항의·불만 계열',
        ],
        'steps': [
            ('STEP 1', '수신자·발신자·상황 파악 (10초)'),
            ('STEP 2', '첫 문장 & 마지막 문장 읽기'),
            ('STEP 3', '목적 동사(request / inform / complain / ask) 탐색'),
            ('STEP 4', '보기 대입 — 글의 전체 톤과 일치하는지 확인'),
        ],
        'example': {
            'passage': (
                "Dear Mr. Harrison,\n\n"
                "I am writing to express my concern regarding the recent changes to the community library's operating hours. "
                "As a frequent visitor and a parent of three school-aged children, I have relied heavily on the library's evening hours for "
                "homework assistance and reading programs. The new schedule, which closes the facility at 5 p.m. on weekdays, "
                "significantly limits access for working families. I kindly request that you reconsider extending the hours, "
                "at least until 7 p.m., to better serve our community.\n\n"
                "Sincerely, Jane Caldwell"
            ),
            'question': '위 글의 목적으로 가장 적절한 것은?',
            'options': [
                '① 도서관 이용 방법을 문의하려고',
                '② 도서관 운영 시간 변경을 요청하려고',
                '③ 도서관 프로그램 참가 신청을 하려고',
                '④ 도서관 직원의 친절에 감사하려고',
                '⑤ 도서관 시설 노후화를 항의하려고',
            ],
            'answer': '②',
            'solution': (
                "'I kindly request that you reconsider extending the hours'에서 목적 동사 request 확인. "
                "운영 시간 연장을 요청하는 글 → ②"
            ),
        },
        'trap': '지문에 불만(concern)이 있어도 결국 "요청"이 목적이면 ②처럼 요청 보기가 정답.',
        'tip': 'request / ask / urge / would like → 요청 / complain / disappointed → 항의',
    },
    {
        'no': '유형 02', 'name': '주제 / 요지 / 주장', 'eng': 'Main Idea / Gist / Argument',
        'nums': '20~22번', 'freq': '★★★★★', 'diff': '중',
        'desc': '글 전체의 핵심 메시지를 묻는 유형. 수능 읽기에서 가장 많은 비중을 차지하며 '
                '두괄식·미괄식·양괄식 구조를 정확히 읽는 능력이 핵심이다.',
        'patterns': [
            '두괄식: 첫 문장 = 주제문 → 이후는 예시·근거',
            '미괄식: 역접(however/but/yet) 뒤 = 주제문',
            '양괄식: 첫 문장과 마지막 문장이 같은 메시지 반복',
            '반복 키워드(3회 이상 등장 명사구) = 핵심 개념',
            '보기: 너무 좁은 것(구체 사례) vs 너무 넓은 것(포괄) 모두 오답',
        ],
        'steps': [
            ('STEP 1', '첫 문장 & 마지막 문장 먼저 읽기'),
            ('STEP 2', '역접 연결어(however/but/yet) 위치 표시'),
            ('STEP 3', '반복 키워드 3개 추출'),
            ('STEP 4', '키워드를 포함하면서 "딱 맞는 크기"의 보기 선택'),
        ],
        'example': {
            'passage': (
                "Modern education systems often prioritize standardized testing over creative thinking. "
                "While test scores provide measurable data, they fail to capture the full range of a student's abilities. "
                "However, the most valuable skills in today's workforce — adaptability, collaboration, and problem-solving — "
                "cannot be evaluated through multiple-choice questions. Schools that emphasize creativity and critical thinking "
                "produce graduates who are better prepared for an unpredictable future. "
                "Therefore, educational reform should focus on nurturing these competencies rather than optimizing for test performance."
            ),
            'question': '위 글의 주제로 가장 적절한 것은?',
            'options': [
                '① 표준화 시험의 신뢰성 검증 방법',
                '② 창의적 사고 교육의 경제적 효과',
                '③ 시험 성적보다 창의성·비판적 사고를 키우는 교육의 필요성',
                '④ 현대 교육 시스템의 역사적 발전 과정',
                '⑤ 협업 능력 향상을 위한 팀 프로젝트 방법론',
            ],
            'answer': '③',
            'solution': (
                "However 뒤에 핵심 주장 등장: 'adaptability, collaboration, problem-solving은 객관식으로 평가 불가.' "
                "마지막 문장에 'focus on nurturing these competencies'로 결론 확정 → ③"
            ),
        },
        'trap': '④처럼 지문에 없는 개념(역사적 발전)을 넣은 보기, ⑤처럼 지나치게 구체적인 보기는 제거.',
        'tip': 'However/But 뒤 첫 문장 + 마지막 문장을 먼저 읽으면 70%는 바로 풀린다.',
    },
    {
        'no': '유형 03', 'name': '제목 파악', 'eng': 'Title of the Passage',
        'nums': '22번', 'freq': '★★★★☆', 'diff': '중',
        'desc': '글 전체 내용을 함축하는 제목을 찾는 유형. 주제 유형보다 표현이 압축적·비유적이어서 '
                '오답 매력도가 높다.',
        'patterns': [
            '제목은 주제문을 명사구 형태로 압축한 것',
            '비유·은유 표현이 제목에 쓰이는 경우 많음',
            '너무 구체적인 제목(특정 사례만 다룸) → 오답',
            '너무 포괄적인 제목(지문보다 범위 넓음) → 오답',
            '콜론(:) 구조 많음: "A: Why B Matters"',
        ],
        'steps': [
            ('STEP 1', '주제문(역접 뒤 or 마지막 문장) 파악'),
            ('STEP 2', '주제문을 명사구로 압축'),
            ('STEP 3', '보기 중 압축 명사구와 가장 가까운 것 선택'),
            ('STEP 4', '비유 제목은 지문 핵심 개념과 대응하는지 확인'),
        ],
        'example': {
            'passage': (
                "When companies invest in employee well-being programs, they often see reduced absenteeism and higher productivity. "
                "Research consistently shows that workers who feel supported are more engaged and less likely to leave. "
                "However, many organizations still view these programs as costly extras rather than strategic investments. "
                "The evidence suggests that neglecting employee wellness ultimately costs more through turnover, lost productivity, "
                "and recruitment expenses. In fact, every dollar spent on well-being initiatives generates an estimated three-dollar return."
            ),
            'question': '위 글의 제목으로 가장 적절한 것은?',
            'options': [
                '① The History of Corporate Wellness Programs',
                '② Employee Well-Being: A Smart Business Investment',
                '③ How to Reduce Absenteeism in the Workplace',
                '④ The Hidden Costs of Employee Recruitment',
                '⑤ Why Workers Leave Their Jobs',
            ],
            'answer': '②',
            'solution': (
                "핵심: 직원 복지 = 비용이 아니라 전략적 투자. "
                "② 'A Smart Business Investment'가 이를 정확히 포착 → 정답. "
                "③④⑤는 지문의 부분 내용만 다루는 너무 좁은 제목."
            ),
        },
        'trap': '지문에 등장한 단어가 제목에 있다고 정답이 아님. 전체 주제를 포괄해야 함.',
        'tip': '"A: B" 구조 제목에서 A=주제어, B=주제문의 핵심 술어인지 확인.',
    },
    {
        'no': '유형 04', 'name': '빈칸 추론', 'eng': 'Fill in the Blank',
        'nums': '31~34번', 'freq': '★★★★★', 'diff': '최상',
        'desc': '수능 최고 난도 구간. 빈칸 = 지문의 핵심 주장이 들어가는 자리. '
                '논리적 추론 + 어휘력이 동시에 요구된다.',
        'patterns': [
            '빈칸은 대부분 주제문 or 결론 위치에 배치',
            '빈칸 앞 예시(For example) → 직전 문장 = 주제문',
            '빈칸 문장의 논리 구조(A enables B / A is the key to B) 파악',
            '빈칸 앞뒤 2문장이 가장 강력한 단서',
            '반복 키워드 → 빈칸 개념과 연결',
        ],
        'steps': [
            ('STEP 1', '빈칸 문장의 뼈대(주어-술어-목적어) 파악'),
            ('STEP 2', '빈칸 앞뒤 2문장 집중 분석'),
            ('STEP 3', '예시·근거 문장에서 추상 개념 역추론'),
            ('STEP 4', '보기를 대입 후 전체 흐름 검증'),
        ],
        'example': {
            'passage': (
                "Psychologists have long observed that people tend to seek information that confirms their existing beliefs "
                "while ignoring contradictory evidence. This phenomenon, known as confirmation bias, explains why political "
                "debates rarely change anyone's mind. When exposed to opposing views, individuals often become more entrenched "
                "in their original positions. For instance, a study found that presenting factual corrections to misinformation "
                "sometimes strengthened false beliefs rather than correcting them. This suggests that _____________ "
                "is often more powerful than logic in shaping human behavior."
            ),
            'question': '빈칸에 들어갈 말로 가장 적절한 것은?',
            'options': [
                '① prior belief',
                '② factual evidence',
                '③ social pressure',
                '④ emotional reasoning',
                '⑤ rational analysis',
            ],
            'answer': '①',
            'solution': (
                "지문 전체가 '확증 편향(confirmation bias) = 기존 믿음 유지'에 관한 글. "
                "빈칸 문장: '___는 논리보다 더 강하다.' "
                "예시: 사실 정정이 오히려 오신념을 강화 → prior belief(기존 믿음) ①"
            ),
        },
        'trap': '② factual evidence는 지문에 등장하지만, 지문이 그것의 "한계"를 말하고 있음 → 오답.',
        'tip': '빈칸이 마지막 문장에 있으면 앞 전체가 근거 → 공통 개념 추출하면 답 나옴.',
    },
    {
        'no': '유형 05', 'name': '어법 정확성', 'eng': 'Grammar Accuracy',
        'nums': '29번', 'freq': '★★★★☆', 'diff': '중상',
        'desc': '밑줄 친 5곳 중 어법상 틀린 것 1개를 찾는 유형. '
                '출제 포인트가 정해져 있어 패턴 암기로 정복 가능.',
        'patterns': [
            '관계대명사 vs 관계부사 혼용 (where/which, when/which)',
            '분사 vs 동사원형: 수식 명사와의 능동/수동 관계',
            '주어-동사 수 일치: 수식어구 사이에 숨은 주어',
            '병렬 구조: and/or/but 앞뒤 품사 일치',
            '가목적어 it: S+V+it+형용사+to부정사',
        ],
        'steps': [
            ('STEP 1', '밑줄 5개의 문법 포인트 빠르게 분류'),
            ('STEP 2', '관계사·분사·수일치·병렬 순서로 점검'),
            ('STEP 3', '의심스러운 곳 → 수식 명사와 능동/수동 관계 확인'),
            ('STEP 4', '두 후보 중 문장 전체 구조로 최종 결정'),
        ],
        'example': {
            'passage': (
                "The ancient city (A)[discovered / discovering] by archaeologists in 2010 "
                "revealed remarkable insights into early civilization. Researchers found artifacts "
                "(B)[which / where] suggested advanced agricultural practices. The population, "
                "(C)[estimated / estimating] at over 50,000, relied on a sophisticated irrigation system "
                "(D)[what / that] channeled water from nearby rivers. These findings have (E)[significant / significantly] "
                "changed our understanding of prehistoric urban development."
            ),
            'question': '(A)~(E) 중 어법상 틀린 것은?',
            'options': ['① (A)', '② (B)', '③ (C)', '④ (D)', '⑤ (E)'],
            'answer': '④',
            'solution': (
                "(D): 'irrigation system'을 수식하는 관계절 → 관계대명사 that 사용. "
                "그런데 앞에 이미 선행사 'system'이 있고 관계절 내 주어 없음 → that 맞음. "
                "실제로 (D)에서 what은 선행사 있을 때 사용 불가 → that으로 바꿔야 함. "
                "나머지: (A) discovered(수동분사), (B) which(목적격관계대명사), "
                "(C) estimated(수동분사), (E) significantly(부사) 모두 정확."
            ),
        },
        'trap': '분사 문제에서 주어와 목적어 둘 다 있으면 능동, 수식 명사만 있으면 수동 확인.',
        'tip': '병렬구조 오류가 가장 많이 출제됨. and/or 양쪽 품사가 다르면 즉시 의심.',
    },
    {
        'no': '유형 06', 'name': '글의 순서 배열', 'eng': 'Order of Paragraphs',
        'nums': '36~37번', 'freq': '★★★★★', 'diff': '중상',
        'desc': '주어진 단락 뒤에 이어질 A/B/C 단락의 올바른 순서 찾기. '
                '지시어와 정관사 the를 따라가면 순서가 풀린다.',
        'patterns': [
            '지시어(this/these/that/such/it) → 앞 단락에 지칭 대상 있어야 함',
            '정관사 the + 명사 → 앞 단락에 동일 명사 등장했음',
            '부정관사 a/an으로 시작하는 단락 → 도입부 후보',
            '연결어 순서: First → Then/Next → Finally/Therefore',
            'On the other hand / However 있는 단락 → 앞 단락과 대조 관계',
        ],
        'steps': [
            ('STEP 1', '주어진 단락 마지막 문장 키워드 메모'),
            ('STEP 2', 'A/B/C 각 첫 문장 읽고 지시어·정관사 체크'),
            ('STEP 3', '지칭 연결 고리 추적 → 순서 결정'),
            ('STEP 4', '연결된 순서로 전체 흐름 검토'),
        ],
        'example': {
            'passage': (
                "[주어진 글] Scientists have recently discovered a new species of deep-sea fish that produces its own light.\n\n"
                "(A) This process, called bioluminescence, involves a chemical reaction between luciferin and oxygen inside the fish's body. "
                "The light produced can attract prey or communicate with potential mates.\n\n"
                "(B) The fish was found at depths exceeding 3,000 meters, where sunlight cannot penetrate. "
                "Such extreme conditions have led many species to develop unique survival strategies.\n\n"
                "(C) However, bioluminescence comes at a significant energy cost. "
                "These fish have evolved highly efficient metabolic systems to sustain the process without depleting their limited energy reserves."
            ),
            'question': '주어진 글 다음에 이어질 순서로 가장 적절한 것은?',
            'options': ['① A-B-C', '② B-A-C', '③ B-C-A', '④ C-A-B', '⑤ C-B-A'],
            'answer': '②',
            'solution': (
                "주어진 글: 심해어 발견 → (B): 'The fish'(=방금 발견된 물고기) + 심해 환경·생존 전략 소개 → "
                "(A): 'This process'(=(B)의 생존 전략) = 생물발광 원리 설명 → "
                "(C): 'However'로 역접 + 에너지 비용 문제. 순서 B-A-C → ②"
            ),
        },
        'trap': '연결어만 보고 순서 결정 금지. 지시어 This/The가 지칭하는 대상이 앞에 있는지 반드시 확인.',
        'tip': '부정관사 a로 시작하는 단락이 보통 두 번째. 정관사 The로 시작은 앞 단락을 전제.',
    },
    {
        'no': '유형 07', 'name': '문장 삽입', 'eng': 'Sentence Insertion',
        'nums': '38~39번', 'freq': '★★★★★', 'diff': '중상',
        'desc': '주어진 문장이 들어갈 위치(①~⑤) 찾기. '
                '삽입 문장의 지시어·연결어를 분석하면 전후 관계가 드러난다.',
        'patterns': [
            '삽입 문장의 지시어(this/these/it) → 바로 앞 문장에서 등장',
            '삽입 문장에 역접(However/But) → 앞 문장과 반대 내용',
            '삽입 문장 다음 문장의 지시어 → 삽입 문장 내용 지칭',
            '삽입 위치 앞뒤에서 내용 단절이 일어나는 곳 탐색',
            '① 번 위치는 거의 정답 아님(도입문 앞에 삽입 불가)',
        ],
        'steps': [
            ('STEP 1', '삽입 문장의 연결어·지시어 분석'),
            ('STEP 2', '각 번호 앞뒤 두 문장 읽으며 단절 위치 탐색'),
            ('STEP 3', '삽입 후 앞뒤가 자연스럽게 연결되는 위치 확인'),
            ('STEP 4', '삽입 뒤 문장의 지시어가 삽입 문장을 가리키는지 검증'),
        ],
        'example': {
            'passage': (
                "주어진 문장: However, not all forms of stress are harmful to the human body.\n\n"
                "① Stress is commonly viewed as a purely negative experience that damages health. "
                "② Chronic stress, for example, has been linked to cardiovascular disease, weakened immunity, and mental illness. "
                "③ Psychologists now distinguish between 'distress,' which is destructive, and 'eustress,' which is constructive. "
                "④ Eustress arises from challenges that feel manageable and motivating, such as preparing for an important presentation. "
                "⑤ This type of stress can sharpen focus, boost performance, and even strengthen resilience over time."
            ),
            'question': '주어진 문장이 들어가기에 가장 적절한 곳은?',
            'options': ['① ①', '② ②', '③ ③', '④ ④', '⑤ ⑤'],
            'answer': '③',
            'solution': (
                "삽입 문장: However(역접) + '모든 스트레스가 해롭지는 않다.' "
                "② 앞까지: 스트레스 = 해롭다(부정적 관점). "
                "③ 자리에 삽입하면 ② 뒤 역접으로 자연스럽고, "
                "③ 이후 eustress 설명으로 이어짐 → ③"
            ),
        },
        'trap': '삽입 문장에 역접이 있을 때 역접 앞이 부정적, 역접 뒤(=삽입 문장)가 긍정적인 구조인지 확인.',
        'tip': '삽입 위치 뒤 문장이 삽입 문장을 "This / These"로 받으면 100% 정답.',
    },
    {
        'no': '유형 08', 'name': '무관한 문장 찾기', 'eng': 'Irrelevant Sentence',
        'nums': '35번', 'freq': '★★★★☆', 'diff': '중',
        'desc': '5개 문장 중 지문 흐름과 관계없는 1개 찾기. '
                '주제 키워드와 무관하거나 화제를 갑자기 바꾸는 문장이 정답.',
        'patterns': [
            '첫 문장(주제문)의 핵심 키워드를 기억 → 매 문장에서 연결 확인',
            '무관 문장: 핵심 키워드가 없거나 전혀 다른 대상 등장',
            '무관 문장: 제거해도 앞뒤가 자연스럽게 연결됨',
            '① 번은 거의 정답 아님(대부분 주제문)',
            '단어 하나가 같다고 관련 있는 게 아님 — 논리적 연결 확인',
        ],
        'steps': [
            ('STEP 1', '첫 문장에서 주제 키워드 2~3개 추출'),
            ('STEP 2', '각 문장이 주제 키워드를 직접·간접으로 다루는지 체크'),
            ('STEP 3', '흐름이 끊기는 문장 → 제거 후 앞뒤 자연스러운지 확인'),
            ('STEP 4', '② ③ ④ ⑤ 순서로 검토 (① 제외)'),
        ],
        'example': {
            'passage': (
                "① The ocean covers more than 70% of Earth's surface and plays a crucial role in regulating global climate. "
                "② It absorbs approximately 25% of the carbon dioxide released by human activities, slowing the pace of climate change. "
                "③ Ocean currents act as a global conveyor belt, distributing heat from the equator to the poles. "
                "④ Many coastal communities rely on fishing as their primary source of income and nutrition. "
                "⑤ Without the ocean's heat absorption capacity, average global temperatures would be significantly higher."
            ),
            'question': '다음 글에서 전체 흐름과 관계없는 문장은?',
            'options': ['① ①', '② ②', '③ ③', '④ ④', '⑤ ⑤'],
            'answer': '④',
            'solution': (
                "주제: 해양의 기후 조절 역할. ①②③⑤는 모두 기후 조절(CO2 흡수, 열 분배, 온도 조절)에 관한 내용. "
                "④는 어업/생계 이야기 → 기후 조절과 무관 → ④"
            ),
        },
        'trap': '④에 ocean이라는 단어가 있어도 주제(기후 조절)와 관련 없으면 오답.',
        'tip': '제거 후 앞뒤 문장을 이어 읽었을 때 더 자연스러우면 정답 확정.',
    },
    {
        'no': '유형 09', 'name': '요약문 완성', 'eng': 'Summary Completion',
        'nums': '40번', 'freq': '★★★☆☆', 'diff': '중',
        'desc': '긴 지문을 두 개의 빈칸이 있는 한 문장으로 요약한 것. '
                '두 빈칸 모두 지문의 핵심 개념어를 추론해야 한다.',
        'patterns': [
            '요약문은 지문 전체 주제를 담고 있음 → 주제 파악이 우선',
            '빈칸 ①은 주어부의 핵심 명사 → 지문의 주어 개념',
            '빈칸 ②는 술어부의 핵심 동사·형용사 → 지문의 결론',
            '빈칸 두 개의 조합이 논리적으로 맞아야 함',
            '보기 단어들은 동의어·유의어로 혼동 유발',
        ],
        'steps': [
            ('STEP 1', '요약문 전체 구조 파악 (주어·술어·목적어)'),
            ('STEP 2', '지문에서 두 빈칸에 해당하는 핵심 개념 추출'),
            ('STEP 3', '보기 조합 중 지문 논리에 맞는 것 선택'),
            ('STEP 4', '요약문 완성 후 지문 주제와 일치하는지 검증'),
        ],
        'example': {
            'passage': (
                "Studies on habit formation show that repeating a behavior in a consistent context "
                "gradually automates it. When we perform an action in the same environment repeatedly, "
                "neural pathways strengthen, making the behavior require less conscious effort over time. "
                "This is why athletes train in conditions that mimic competition: the familiar environment "
                "triggers automatic responses. Conversely, changing one's environment can disrupt ingrained habits, "
                "which is why people often find it easier to adopt new behaviors after moving to a new location."
            ),
            'question': "위 글의 내용을 한 문장으로 요약할 때 빈칸 (A), (B)에 들어갈 말로 가장 적절한 것은?\n\n"
                        "Repeating behavior in a (A)_______ setting strengthens neural pathways, while (B)_______ the environment can weaken established habits.",
            'options': [
                '(A) consistent — (B) changing',
                '(A) competitive — (B) maintaining',
                '(A) familiar — (B) disrupting',
                '(A) consistent — (B) maintaining',
                '(A) new — (B) changing',
            ],
            'answer': '①',
            'solution': (
                "(A): 'consistent context'가 핵심 → consistent. "
                "(B): 'changing one's environment can disrupt habits' → changing. "
                "① consistent — changing"
            ),
        },
        'trap': '(A)에 familiar도 맞아 보이지만 지문 핵심어는 consistent(일관된). 정확한 어휘 구분 필요.',
        'tip': '두 빈칸이 의미상 대조 관계인 경우가 많음(반복↔변화, 강화↔약화).',
    },
    {
        'no': '유형 10', 'name': '장문 독해', 'eng': 'Long Passage (41~45)',
        'nums': '41~45번', 'freq': '★★★★★', 'diff': '중~상',
        'desc': '1지문 2문항(41~42번: 제목+어휘)과 2지문 5문항(43~45번: 순서+내용+심경). '
                '시간 관리가 핵심이며 이야기 흐름 추적 능력이 필요하다.',
        'patterns': [
            '41~42번: 제목은 유형03, 어휘는 문맥상 어색한 단어 찾기',
            '43~45번: 스토리의 인물·시간·장소 변화를 메모하며 읽기',
            '43번(순서): 유형06과 동일 전략 적용',
            '44번(내용일치): 보기 순서 = 지문 순서',
            '45번(심경변화): 감정 형용사·부사 집중 파악',
        ],
        'steps': [
            ('STEP 1', '문항 먼저 확인 → 무엇을 묻는지 파악 후 읽기'),
            ('STEP 2', '43~45번: 인물명·감정·장소 변화 간단히 메모'),
            ('STEP 3', '44번 내용일치: 보기 순서대로 지문과 대조'),
            ('STEP 4', '전체 시간 12분 초과 시 45번부터 역순으로 답 추려내기'),
        ],
        'example': {
            'passage': "※ 43~45번 유형 전략 요약\n\n"
                       "· 등장인물과 인칭대명사 매핑: he/she가 누구를 가리키는지 추적\n"
                       "· 감정 변화 동사: realized / sighed / smiled / trembled / froze\n"
                       "· 시간 부사: At first / Then / Suddenly / Finally → 사건 순서\n"
                       "· 장소 전환: indoors ↔ outdoors, before ↔ after",
            'question': '45번 심경 변화 유형 핵심 어휘',
            'options': [
                '긍정: relieved / delighted / grateful / hopeful / proud',
                '부정: anxious / frustrated / disappointed / terrified / gloomy',
                '중립→긍정: indifferent → moved / skeptical → convinced',
                '부정→긍정: desperate → relieved / fearful → reassured',
                '긍정→부정: confident → embarrassed / excited → devastated',
            ],
            'answer': '—',
            'solution': '심경 변화는 전반부 감정어 + 후반부 감정어 조합. 전환점(Suddenly/But) 전후로 감정 분리.',
        },
        'trap': '43~45번에 시간을 너무 쓰면 전체 시험 망함. 12분 넘으면 소거법으로 신속 결정.',
        'tip': '41번 어휘: 문맥상 반의어가 삽입된 경우가 90%. 앞뒤 내용의 논리 방향 확인.',
    },
]

LOGIC_STRUCTURES = [
    ('두괄식 (Deductive)', '주제문→근거→예시→마무리', '첫 문장이 주제문. 이후는 설명·증거.'),
    ('미괄식 (Inductive)', '사례→근거→반론→주제문', '마지막 문장이 결론. 역접 뒤가 핵심.'),
    ('양괄식 (Sandwich)', '주제문→본론→주제문 반복', '첫·마지막 문장이 동일 메시지.'),
    ('비교대조 (Compare)', 'A 설명→B 설명→차이 분석', 'While/Whereas가 구조 신호.'),
    ('인과 (Cause-Effect)', '원인 제시→결과 설명→함의', 'Therefore/Thus/As a result가 결론 신호.'),
    ('문제-해결 (Problem)', '문제 제시→원인 분석→해결책', 'However 뒤에 해결책 등장.'),
    ('주장-반론 (Argument)', '주장→반론 소개→반론 재반박', '양보(Although) + 역접(However) 구조.'),
]

SIGNAL_WORDS = [
    ['역접', 'however / but / yet / rather / instead / nonetheless / on the contrary / in contrast',
     '앞 내용 뒤집기 → 역접 뒤가 글쓴이 핵심 주장'],
    ['인과', 'therefore / thus / hence / consequently / as a result / so / accordingly',
     '앞 원인 → 뒤 결론·핵심'],
    ['예시', 'for example / for instance / such as / specifically / namely / to illustrate',
     '직전 문장이 주제문. 예시는 읽고 추상화'],
    ['부연', 'in other words / that is / i.e. / to put it simply / in short',
     '앞 내용을 쉽게 재진술. 빈칸 앞에 오면 단서'],
    ['추가', 'furthermore / moreover / in addition / besides / additionally / also',
     '같은 방향 내용 추가. 반복 = 강조'],
    ['대조', 'while / whereas / in contrast / on the other hand / unlike / compared to',
     '두 대상 비교·대조. 비교대조 구조 신호'],
    ['양보', 'although / even though / despite / in spite of / while / granted that',
     '앞 인정하지만 결론은 다름. however로 이어짐'],
    ['강조', 'above all / most importantly / indeed / in fact / especially / notably',
     '뒤 내용이 핵심. 빈칸 앞에 강조어 있으면 빈칸 = 핵심'],
    ['순서', 'first / second / then / next / after that / finally / lastly',
     '순서 배열 문제 핵심 단서. 나열 구조'],
    ['조건', 'if / unless / provided that / as long as / on condition that',
     '조건절 분리. 주절이 핵심 주장'],
]

TOPIC_KNOWLEDGE = [
    {
        'topic': '심리학 · 인지과학',
        'keywords': 'cognitive bias / confirmation bias / anchoring / framing effect / '
                    'self-efficacy / intrinsic motivation / behavioral economics / heuristic',
        'common_theme': '인간의 비합리적 의사결정, 인지 편향, 무의식적 행동 패턴',
        'tips': [
            '주제문에 "humans tend to ~" 패턴이 자주 등장',
            '실험 결과로 주장 뒷받침하는 구조 많음',
            'research shows / studies indicate = 근거 문장',
        ],
    },
    {
        'topic': '사회학 · 경제학',
        'keywords': 'inequality / social mobility / collective action / market failure / '
                    'incentive / opportunity cost / externality / public good',
        'common_theme': '사회 구조, 불평등, 경제적 유인, 집단 행동 문제',
        'tips': [
            '구체적 통계·수치 제시 후 일반화하는 구조',
            '문제 제기 → 원인 분석 → 해결책 제안 패턴',
            'despite / although로 시작하는 양보절 많음',
        ],
    },
    {
        'topic': '자연과학 · 환경',
        'keywords': 'biodiversity / ecosystem / carbon footprint / sustainability / '
                    'adaptation / evolution / photosynthesis / entropy / quantum',
        'common_theme': '진화·생태계 원리, 환경 위기, 과학적 발견의 의미',
        'tips': [
            '전문 용어 정의(A is defined as B) 패턴 자주 등장',
            '비유적 설명(like a / acts as) 뒤가 핵심 개념',
            '빈칸 문제에서 과학 개념어 추론 요구',
        ],
    },
    {
        'topic': '철학 · 윤리학',
        'keywords': 'free will / determinism / utilitarianism / moral responsibility / '
                    'autonomy / justice / virtue / consequentialism',
        'common_theme': '자유의지, 도덕적 의무, 개인과 사회의 관계',
        'tips': [
            '추상적 논증 구조: 주장→반례→재반박',
            '역접 구조 집중: 통념 비판 후 새 주장 제시',
            '철학 지문은 두괄식 많음 — 첫 문장이 핵심',
        ],
    },
    {
        'topic': '예술 · 문화 · 언어',
        'keywords': 'aesthetic / metaphor / narrative / genre / semiotics / '
                    'cultural identity / linguistic relativity / dialect',
        'common_theme': '예술의 사회적 기능, 언어와 사고의 관계, 문화적 정체성',
        'tips': [
            '비유·은유 표현이 많아 문자적 해석 금지',
            '제목 문제에서 비유적 표현 제목이 자주 정답',
            '함축 의미 유형과 자주 연계됨',
        ],
    },
    {
        'topic': '교육학 · 학습과학',
        'keywords': 'growth mindset / fixed mindset / metacognition / scaffolding / '
                    'spaced repetition / retrieval practice / self-regulated learning',
        'common_theme': '효과적 학습법, 교육 시스템 비판, 성장 마인드셋',
        'tips': [
            '수능 지문에서 가장 친숙한 소재 → 배경지식 활용 가능',
            '역접 뒤에 "올바른 학습법" 제시 패턴',
            '주제문에 should / need to / must 많이 등장',
        ],
    },
]

VOCABULARY = [
    # (영어, 한국어, 예문 힌트)
    ('ambiguous', '모호한', 'an ambiguous result'),
    ('albeit', '비록 ~이지만', 'albeit slowly'),
    ('albeit', '비록 ~이지만', 'albeit slowly'),
    ('articulate', '명확히 표현하다', 'articulate one\'s view'),
    ('attribute A to B', 'A를 B의 탓으로 돌리다', 'attributed success to effort'),
    ('circumvent', '우회하다·회피하다', 'circumvent regulations'),
    ('cognitive', '인지적', 'cognitive bias'),
    ('compelling', '설득력 있는', 'a compelling argument'),
    ('concede', '인정하다', 'concede a point'),
    ('contend', '주장하다', 'contend that ~'),
    ('convey', '전달하다', 'convey a message'),
    ('counterintuitive', '직관에 반하는', 'a counterintuitive finding'),
    ('cultivate', '계발하다·함양하다', 'cultivate creativity'),
    ('cumulative', '누적적인', 'cumulative effect'),
    ('demise', '소멸·쇠퇴', 'the demise of print media'),
    ('discourse', '담론', 'political discourse'),
    ('disparity', '격차', 'income disparity'),
    ('empirical', '경험적·실증적', 'empirical evidence'),
    ('erode', '침식하다·약화하다', 'erode trust'),
    ('foster', '촉진하다·육성하다', 'foster innovation'),
    ('illuminate', '밝히다·조명하다', 'illuminate a problem'),
    ('imperative', '필수적인·명령적인', 'it is imperative to'),
    ('implicit', '암묵적인', 'implicit assumption'),
    ('imply', '암시하다', 'implies that ~'),
    ('intrinsic', '내재적인', 'intrinsic motivation'),
    ('mitigate', '완화하다', 'mitigate risks'),
    ('nuance', '미묘한 차이', 'subtle nuances'),
    ('objective', '객관적인 / 목적', 'objective analysis'),
    ('paradox', '역설', 'a paradox of choice'),
    ('perceive', '인식하다', 'perceived as ~'),
    ('perpetuate', '영속시키다', 'perpetuate inequality'),
    ('profound', '심오한·깊은', 'profound impact'),
    ('proponent', '지지자', 'proponent of reform'),
    ('reconcile', '조화시키다', 'reconcile differences'),
    ('refute', '반박하다', 'refute an argument'),
    ('reinforce', '강화하다', 'reinforce behavior'),
    ('scrutinize', '면밀히 검토하다', 'scrutinize data'),
    ('subsidiary', '부차적인', 'a subsidiary role'),
    ('subtle', '미묘한', 'subtle difference'),
    ('suppress', '억압하다', 'suppress emotions'),
    ('sustain', '지속하다', 'sustain growth'),
    ('tendency', '경향', 'tendency to ~'),
    ('ubiquitous', '어디에나 있는', 'ubiquitous technology'),
    ('undermine', '약화시키다', 'undermine confidence'),
    ('unprecedented', '전례 없는', 'unprecedented change'),
    ('utilize', '활용하다', 'utilize resources'),
    ('validate', '검증하다', 'validate a hypothesis'),
    ('viable', '실행 가능한', 'a viable solution'),
    ('vulnerable', '취약한', 'vulnerable to change'),
    ('wane', '줄어들다·약해지다', 'interest began to wane'),
]

ERROR_ANALYSIS = [
    ('빈칸 오답', '지문 표면 단어 포함 보기', '본문 단어가 들어간 보기가 오답인 경우 많음. 논리 관계 우선'),
    ('주제 오답', '너무 구체적·포괄적 보기 선택', '지문 범위와 "딱 맞는" 크기의 보기 선택'),
    ('순서 오답', '연결어만 보고 판단', '지시어·정관사 the 확인이 우선'),
    ('삽입 오답', '삽입 앞만 보고 판단', '삽입 뒤 문장이 삽입 문장을 지칭하는지 반드시 확인'),
    ('어법 오답', '분사 능동·수동 혼동', '수식 명사가 분사의 주체이면 현재분사, 대상이면 과거분사'),
    ('어휘 오답', '단어의 기본 의미로만 판단', '문맥 내 의미 확인. 다의어 주의'),
    ('시간 초과', '어려운 문항에 집착', '34~37번에서 막히면 표시 후 넘기고 나중에 복귀'),
    ('내용일치 오답', '기억에 의존', '지문 근거 확인 필수. 특히 숫자·고유명사 재확인'),
]

CHECKLIST = [
    '시험 당일 D-1: 연결어 목록·어법 포인트 최종 확인',
    '시험 시작 전: 문항 배치 순서 숙지 (18번부터 45번 구조)',
    '듣기 중: 18~24번 훑어보기 (지문 미리 읽기)',
    '28~33번: 쉬운 문항 빠르게 처리 → 34~40번에 시간 확보',
    '34~37번 (최고난도): 2분 이상 막히면 소거법 + 표시 후 패스',
    '41~45번 시작 전: 남은 시간 확인 → 12분 이상 있으면 정독',
    '5분 전: 미표기 문항 전부 답안 기입 (빈칸 절대 없게)',
    '마킹 실수: OMR 카드 문항 번호와 보기 번호 일치 여부 확인',
]

# ════════════════════════════════════════════════════════════════════════════
#  PDF 생성 함수
# ════════════════════════════════════════════════════════════════════════════
def make_pdf(path: str):
    doc = SimpleDocTemplate(
        path, pagesize=A4,
        leftMargin=18*mm, rightMargin=18*mm,
        topMargin=20*mm, bottomMargin=20*mm,
    )
    story = []

    # ── 표지 ──────────────────────────────────────────────────────────────
    story += [SP(50)]
    story.append(P('수능 영어 독해<br/>유형별 완전 분석 가이드', 'cover_title'))
    story.append(P('CSAT English Reading — Complete Strategy Guide', 'cover_sub'))
    story += [SP(16)]
    story.append(HR())
    story += [SP(10)]
    for line in [
        '수록 유형 10개 · 유형별 예제 문제 + 해설 · 논리 구조 분석법',
        '핵심 연결어 사전 · 주제별 배경지식 · 고빈도 어휘 50선',
        '오답 유형 분석 · 실전 시간 배분 · 최종 점검 체크리스트',
    ]:
        story.append(P(line, 'cover_info'))
    story.append(PageBreak())

    # ── 수능 구조 개요 ────────────────────────────────────────────────────
    story.append(P('수능 영어 시험 구조', 'h1'))
    story.append(P(f'총 {EXAM_OVERVIEW["total"]} · 읽기 28문항이 사실상 시험의 핵심', 'body'))
    story += [SP(4)]

    # 문항 배치표
    story.append(P('▪ 읽기 영역 문항 배치', 'h2'))
    tbl_data = [[P('문항', 'tbl_hdr'), P('문항수', 'tbl_hdr'), P('유형', 'tbl_hdr')]]
    for nums, cnt, tp in EXAM_OVERVIEW['reading_map']:
        tbl_data.append([P(nums, 'tbl_cell'), P(cnt, 'tbl_cell'), P(tp, 'tbl_cell')])
    story.append(section_table(tbl_data, [28*mm, 22*mm, 116*mm]))
    story += [SP(8)]
    story.append(P(f'💡  {EXAM_OVERVIEW["grade1_tip"]}', 'tip'))
    story.append(PageBreak())

    # ── 유형별 분석 ───────────────────────────────────────────────────────
    for t in TYPES:
        # 헤더
        story.append(P(f'{t["no"]} · {t["name"]}  ({t["eng"]})', 'h1'))
        freq_diff = f'출제 문항: {t["nums"]}  |  출제 빈도: {t["freq"]}  |  난이도: {t["diff"]}'
        story.append(P(freq_diff, 'label'))
        story += [SP(4)]
        story.append(P(t['desc'], 'body'))
        story += [SP(6)]

        # 출제 패턴
        story.append(P('▪ 출제 패턴', 'h2'))
        for pt in t['patterns']:
            story.append(P(f'• {pt}', 'bullet'))
        story += [SP(4)]

        # 풀이 전략
        story.append(P('▪ 단계별 풀이 전략', 'h2'))
        step_data = [[P('단계', 'tbl_hdr'), P('행동', 'tbl_hdr')]]
        for label, action in t['steps']:
            step_data.append([P(label, 'tbl_cell'), P(action, 'tbl_cell')])
        story.append(section_table(step_data, [26*mm, 140*mm], C['blue']))
        story += [SP(6)]

        # 예제 문제
        ex = t['example']
        story.append(P('▪ 예제 문제', 'h2'))
        # 지문
        for line in ex['passage'].split('\n\n'):
            story.append(P(line.replace('\n', '<br/>'), 'passage'))
        story += [SP(4)]
        story.append(P(ex['question'], 'body'))
        for opt in ex['options']:
            story.append(P(opt, 'bullet_sm'))
        story += [SP(4)]
        story.append(P(f'정답: {ex["answer"]}', 'h3'))
        story.append(P(f'해설: {ex["solution"]}', 'box'))

        # 함정 & 팁
        story.append(P(f'⚠  함정:  {t["trap"]}', 'warn'))
        story.append(P(f'💡  핵심:  {t["tip"]}', 'tip'))
        story.append(PageBreak())

    # ── 논리 구조 분석 ────────────────────────────────────────────────────
    story.append(P('글의 논리 구조 7가지', 'h1'))
    story += [SP(4)]
    ls_data = [[P('구조명', 'tbl_hdr'), P('흐름', 'tbl_hdr'), P('독해 포인트', 'tbl_hdr')]]
    for name, flow, tip in LOGIC_STRUCTURES:
        ls_data.append([P(name, 'tbl_cell'), P(flow, 'tbl_cell'), P(tip, 'tbl_cell')])
    story.append(section_table(ls_data, [38*mm, 58*mm, 70*mm]))
    story += [SP(8)]
    story.append(P(
        '📌  독해 공식:  지문 읽기 전 첫 문장으로 구조 예측 → 구조에 맞는 전략 적용',
        'box'
    ))
    story.append(PageBreak())

    # ── 신호어 사전 ───────────────────────────────────────────────────────
    story.append(P('핵심 연결어 · 신호어 완전 사전', 'h1'))
    story += [SP(4)]
    sw_data = [[P('분류', 'tbl_hdr_sm'), P('대표 표현', 'tbl_hdr_sm'), P('독해 전략', 'tbl_hdr_sm')]]
    for row in SIGNAL_WORDS:
        sw_data.append([P(row[0], 'tbl_cell_sm'), P(row[1], 'tbl_cell_sm'), P(row[2], 'tbl_cell_sm')])
    story.append(section_table(sw_data, [20*mm, 90*mm, 56*mm]))
    story.append(PageBreak())

    # ── 주제별 배경지식 ───────────────────────────────────────────────────
    story.append(P('출제 빈도 높은 주제별 배경지식', 'h1'))
    story += [SP(4)]
    for tk in TOPIC_KNOWLEDGE:
        story.append(P(f'■ {tk["topic"]}', 'h2'))
        story.append(P(f'주요 개념어: {tk["keywords"]}', 'eng'))
        story.append(P(f'공통 주제: {tk["common_theme"]}', 'body'))
        for tip in tk['tips']:
            story.append(P(f'• {tip}', 'bullet_sm'))
        story += [SP(4)]
    story.append(PageBreak())

    # ── 핵심 어휘 50선 ───────────────────────────────────────────────────
    story.append(P('고빈도 핵심 어휘 50선', 'h1'))
    story += [SP(4)]

    # 25개씩 2컬럼 테이블로
    def vocab_table(items):
        data = [[P('영어', 'tbl_hdr_sm'), P('의미', 'tbl_hdr_sm'), P('사용 예', 'tbl_hdr_sm')]]
        for eng, kor, ex in items:
            data.append([P(eng, 'tbl_cell_sm'), P(kor, 'tbl_cell_sm'), P(ex, 'tbl_cell_sm')])
        return section_table(data, [35*mm, 35*mm, 96*mm], C['lblue'])

    mid = len(VOCABULARY) // 2
    story.append(P('1~25번', 'h3'))
    story.append(vocab_table(VOCABULARY[:mid]))
    story += [SP(6)]
    story.append(P('26~50번', 'h3'))
    story.append(vocab_table(VOCABULARY[mid:]))
    story.append(PageBreak())

    # ── 오답 분석 ────────────────────────────────────────────────────────
    story.append(P('오답 유형 분석 & 교정법', 'h1'))
    story += [SP(4)]
    err_data = [[P('오답 유형', 'tbl_hdr'), P('원인', 'tbl_hdr'), P('교정법', 'tbl_hdr')]]
    for etype, cause, fix in ERROR_ANALYSIS:
        err_data.append([P(etype, 'tbl_cell'), P(cause, 'tbl_cell'), P(fix, 'tbl_cell')])
    story.append(section_table(err_data, [32*mm, 52*mm, 82*mm]))
    story += [SP(8)]
    story.append(P(
        '🔑  오답의 80%는 "논리보다 느낌으로 푼 것"에서 발생합니다. '
        '반드시 지문에서 근거를 찾은 후 답을 선택하세요.',
        'warn'
    ))
    story.append(PageBreak())

    # ── 시간 배분 & 최종 전략 ─────────────────────────────────────────────
    story.append(P('실전 시간 배분 & 최종 점검', 'h1'))
    story += [SP(4)]

    time_data = [
        [P('구간', 'tbl_hdr'), P('문항', 'tbl_hdr'), P('목표 시간', 'tbl_hdr'), P('전략', 'tbl_hdr')],
        [P('쉬운 파트', 'tbl_cell'), P('18~28번', 'tbl_cell'), P('10분', 'tbl_cell'),
         P('빠르게 처리. 실수 없게.', 'tbl_cell')],
        [P('중간 난도', 'tbl_cell'), P('29~33번', 'tbl_cell'), P('10분', 'tbl_cell'),
         P('어법·어휘·빈칸(단어) 집중.', 'tbl_cell')],
        [P('고난도 빈칸', 'tbl_cell'), P('34~37번', 'tbl_cell'), P('13분', 'tbl_cell'),
         P('2분 초과 시 소거법+패스.', 'tbl_cell')],
        [P('순서·삽입', 'tbl_cell'), P('38~40번', 'tbl_cell'), P('8분', 'tbl_cell'),
         P('지시어·정관사 추적.', 'tbl_cell')],
        [P('장문', 'tbl_cell'), P('41~45번', 'tbl_cell'), P('12분', 'tbl_cell'),
         P('문항 먼저 확인 후 읽기.', 'tbl_cell')],
        [P('검토', 'tbl_cell'), P('전체', 'tbl_cell'), P('5분', 'tbl_cell'),
         P('마킹 오류·미표기 확인.', 'tbl_cell')],
    ]
    tbl = Table(time_data, colWidths=[28*mm, 26*mm, 26*mm, 86*mm])
    tbl.setStyle(TableStyle([
        ('BACKGROUND',    (0,0),(-1,0), C['navy']),
        ('FONTNAME',      (0,0),(-1,-1), KOR),
        ('FONTSIZE',      (0,0),(-1,-1), 9),
        ('ROWBACKGROUNDS',(0,1),(-1,-1), [C['lsky'], colors.white]),
        ('GRID',          (0,0),(-1,-1), 0.4, C['gray']),
        ('VALIGN',        (0,0),(-1,-1), 'MIDDLE'),
        ('TOPPADDING',    (0,0),(-1,-1), 5),
        ('BOTTOMPADDING', (0,0),(-1,-1), 5),
    ]))
    story.append(tbl)
    story += [SP(12)]

    story.append(P('▪ 최종 점검 체크리스트', 'h2'))
    for i, item in enumerate(CHECKLIST, 1):
        story.append(P(f'☐  {i}. {item}', 'bullet'))
    story += [SP(10)]

    story.append(P(
        '📌  최종 원칙:  유형 파악 → 해당 STEP 적용 → 근거 확인 → 함정 제거.<br/>'
        '수능 영어는 "내용 이해"가 아니라 "논리 구조 파악"이다.',
        'box'
    ))

    doc.build(story)
    print(f"\n✓ PDF 완성: {path}")

# ── 실행 ─────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    out = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        '수능영어_독해_완전분석_가이드.pdf'
    )
    print("PDF 생성 중...")
    make_pdf(out)
