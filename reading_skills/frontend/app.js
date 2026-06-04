const API_BASE_URL = 'http://localhost:8000'; // FastAPI backend URL

document.addEventListener('DOMContentLoaded', () => {
    fetchPassages();
    setupEventListeners();
});

let currentPassage = null;
let currentTechnique = null;
let currentSelection = null;

function setupEventListeners() {
    const fetchPassagesButton = document.getElementById('fetchPassagesButton');
    const passageList = document.getElementById('passageList');
    const passageContent = document.getElementById('passageContent');
    const submitAnswerButton = document.getElementById('submitAnswerButton');
    const clearSelectionButton = document.getElementById('clearSelectionButton');
    const showExplanationButton = document.getElementById('showExplanationButton');
    const hideExplanationButton = document.getElementById('hideExplanationButton');
    const techniqueList = document.getElementById('techniqueList');

    if (fetchPassagesButton) {
        fetchPassagesButton.addEventListener('click', fetchPassages);
    }

    if (passageList) {
        passageList.addEventListener('click', (event) => {
            const li = event.target.closest('li[data-id]');
            if (li) {
                const passageId = li.dataset.id;
                if (passageId) {
                    fetchPassageDetails(passageId);
                }
            }
        });
    }

    if (passageContent) {
        passageContent.addEventListener('mouseup', handleTextSelection);
    }

    if (submitAnswerButton) {
        submitAnswerButton.addEventListener('click', submitAnswer);
    }

    if (clearSelectionButton) {
        clearSelectionButton.addEventListener('click', clearSelection);
    }

    if (showExplanationButton) {
        showExplanationButton.addEventListener('click', showExplanation);
    }

    if (hideExplanationButton) {
        hideExplanationButton.addEventListener('click', hideExplanation);
    }

    if (techniqueList) {
        techniqueList.addEventListener('click', (event) => {
            const li = event.target.closest('li[data-id]');
            if (li) {
                const techniqueId = li.dataset.id;
                if (techniqueId) {
                    highlightTechniqueInPassage(techniqueId);
                }
            }
        });
    }
}

async function fetchPassages() {
    const yearEl = document.getElementById('filterYear');
    const monthEl = document.getElementById('filterMonth');
    const typeEl = document.getElementById('filterType');
    const qnumEl = document.getElementById('filterQNum');

    const year = yearEl ? yearEl.value.trim() : '';
    const month = monthEl ? monthEl.value.trim() : '';
    const type = typeEl ? typeEl.value.trim() : '';
    const qnum = qnumEl ? qnumEl.value.trim() : '';

    const queryParams = new URLSearchParams();
    if (year) queryParams.append('year', year);
    if (month) queryParams.append('month', month);
    if (type) queryParams.append('type', type);
    if (qnum) queryParams.append('q_num', qnum);

    try {
        const response = await fetch(`${API_BASE_URL}/passages?${queryParams.toString()}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const passages = await response.json();
        if (!Array.isArray(passages)) {
            throw new Error('Unexpected response format: expected an array of passages.');
        }
        renderPassageList(passages);
    } catch (error) {
        console.error('Error fetching passages:', error);
        const passageList = document.getElementById('passageList');
        if (passageList) {
            passageList.innerHTML = `<li class="text-red-500 p-2">지문을 불러오는 중 오류가 발생했습니다. 다시 시도해 주세요.</li>`;
        }
    }
}

function renderPassageList(passages) {
    const passageList = document.getElementById('passageList');
    if (!passageList) return;

    passageList.innerHTML = '';

    if (!passages || passages.length === 0) {
        passageList.innerHTML = `<li class="p-2 text-gray-500">조건에 맞는 지문이 없습니다.</li>`;
        return;
    }

    const fragment = document.createDocumentFragment();
    passages.forEach(passage => {
        const li = document.createElement('li');
        li.className = 'p-2 cursor-pointer hover:bg-blue-100 rounded-md';
        li.dataset.id = passage.id;

        const year = passage.year != null ? passage.year : '?';
        const month = passage.month != null ? passage.month : '?';
        const qNum = passage.q_num != null ? passage.q_num : '?';
        const type = passage.type != null ? passage.type : '유형 미지정';

        li.textContent = `${year}년 ${month}월 (${qNum}번) - ${type}`;
        fragment.appendChild(li);
    });
    passageList.appendChild(fragment);
}

async function fetchPassageDetails(passageId) {
    try {
        const response = await fetch(`${API_BASE_URL}/passages/${encodeURIComponent(passageId)}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const passage = await response.json();

        if (!passage || typeof passage !== 'object') {
            throw new Error('Unexpected response format for passage details.');
        }

        currentPassage = passage;
        renderPassageDetails(passage);
        clearSelection();
        hideExplanation();

        const userAnswerFeedback = document.getElementById('userAnswerFeedback');
        if (userAnswerFeedback) {
            userAnswerFeedback.innerHTML = '';
            userAnswerFeedback.className = '';
        }

        // Reset radio buttons
        const radioButtons = document.querySelectorAll('input[name="answer"]');
        radioButtons.forEach(rb => { rb.checked = false; });

    } catch (error) {
        console.error('Error fetching passage details:', error);
        const passageDetails = document.getElementById('passageDetails');
        if (passageDetails) {
            passageDetails.innerHTML = `<p class="text-red-500">지문 상세 정보를 불러오는 중 오류가 발생했습니다. 다시 시도해 주세요.</p>`;
        }
    }
}

function renderPassageDetails(passage) {
    const passageTitle = document.getElementById('passageTitle');
    const passageContent = document.getElementById('passageContent');
    const passageOptions = document.getElementById('passageOptions');
    const passageInfo = document.getElementById('passageInfo');

    const year = passage.year != null ? passage.year : '?';
    const month = passage.month != null ? passage.month : '?';
    const qNum = passage.q_num != null ? passage.q_num : '?';
    const type = passage.type != null ? passage.type : '유형 미지정';

    if (passageTitle) {
        passageTitle.textContent = `${year}년 ${month}월 (${qNum}번) - ${type}`;
    }

    if (passageInfo) {
        passageInfo.textContent = passage.correct_answer_num != null
            ? `정답: ${passage.correct_answer_num}`
            : '정답 정보 없음';
    }

    // Render passage content with paragraphs, escaping HTML entities
    if (passageContent) {
        passageContent.innerHTML = renderPassageHtml(passage.content || '');
    }

    // Render options
    if (passageOptions) {
        passageOptions.innerHTML = '';
        const options = Array.isArray(passage.options) ? passage.options : [];
        if (options.length === 0) {
            passageOptions.innerHTML = `<p class="text-gray-500">선택지 정보가 없습니다.</p>`;
        } else {
            const fragment = document.createDocumentFragment();
            options.forEach((option, index) => {
                const label = document.createElement('label');
                label.className = 'block mb-2 cursor-pointer hover:bg-gray-50 p-1 rounded';

                const input = document.createElement('input');
                input.type = 'radio';
                input.name = 'answer';
                input.value = String(index + 1);
                input.className = 'mr-2';

                label.appendChild(input);
                label.appendChild(document.createTextNode(escapeHtml(option)));
                fragment.appendChild(label);
            });
            passageOptions.appendChild(fragment);
        }
    }

    // Render techniques
    renderTechniqueList(Array.isArray(passage.techniques) ? passage.techniques : []);

    // Show relevant containers
    const passageContainer = document.getElementById('passageContainer');
    const analysisContainer = document.getElementById('analysisContainer');
    const practiceContainer = document.getElementById('practiceContainer');

    if (passageContainer) passageContainer.classList.remove('hidden');
    if (analysisContainer) analysisContainer.classList.remove('hidden');
    if (practiceContainer) practiceContainer.classList.remove('hidden');
}

/**
 * Converts raw passage content text into safe HTML with paragraph tags.
 * Escapes HTML special characters to prevent XSS.
 */
function renderPassageHtml(content) {
    return content
        .split('\n\n')
        .map(p => `<p class="mb-4">${escapeHtml(p).replace(/\n/g, '<br>')}</p>`)
        .join('');
}

/**
 * Escapes HTML special characters in a string.
 */
function escapeHtml(text) {
    if (typeof text !== 'string') return '';
    return text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

function renderTechniqueList(techniques) {
    const techniqueList = document.getElementById('techniqueList');
    if (!techniqueList) return;

    techniqueList.innerHTML = '';

    if (!techniques || techniques.length === 0) {
        techniqueList.innerHTML = `<li class="p-2 text-gray-500">이 지문에 적용된 문제풀이 기법이 없습니다.</li>`;
        return;
    }

    const fragment = document.createDocumentFragment();
    techniques.forEach(technique => {
        const li = document.createElement('li');
        li.className = 'p-2 cursor-pointer hover:bg-green-100 rounded-md';
        li.dataset.id = technique.id;
        li.dataset.startIndex = technique.start_index != null ? technique.start_index : '';
        li.dataset.endIndex = technique.end_index != null ? technique.end_index : '';

        const name = technique.name || '(이름 없음)';
        const description = technique.description || '(설명 없음)';
        li.textContent = `${name}: ${description}`;
        fragment.appendChild(li);
    });
    techniqueList.appendChild(fragment);
}

function highlightTechniqueInPassage(techniqueId) {
    if (!currentPassage) return;

    clearHighlights();

    const technique = currentPassage.techniques
        ? currentPassage.techniques.find(t => String(t.id) === String(techniqueId))
        : null;

    if (!technique) {
        console.warn(`Technique with id "${techniqueId}" not found.`);
        return;
    }

    currentTechnique = technique;

    const passageContentDiv = document.getElementById('passageContent');
    if (!passageContentDiv) return;

    const passageText = currentPassage.content || '';
    const startIdx = technique.start_index;
    const endIdx = technique.end_index;

    const isValidRange =
        startIdx != null &&
        endIdx != null &&
        Number.isInteger(startIdx) &&
        Number.isInteger(endIdx) &&
        startIdx >= 0 &&
        endIdx <= passageText.length &&
        startIdx < endIdx;

    if (isValidRange) {
        let highlightedHtml = '';
        let currentIndex = 0;
        const paragraphs = passageText.split('\n\n');

        paragraphs.forEach((paragraph, pIdx) => {
            const paragraphStart = currentIndex;
            const paragraphEnd = currentIndex + paragraph.length;

            let paragraphHtml = '';

            // Check if the highlight range overlaps with this paragraph
            if (startIdx < paragraphEnd && endIdx > paragraphStart) {
                const hlStart = Math.max(0, startIdx - paragraphStart);
                const hlEnd = Math.min(paragraph.length, endIdx - paragraphStart);

                const before = escapeHtml(paragraph.substring(0, hlStart)).replace(/\n/g, '<br>');
                const highlighted = escapeHtml(paragraph.substring(hlStart, hlEnd)).replace(/\n/g, '<br>');
                const after = escapeHtml(paragraph.substring(hlEnd)).replace(/\n/g, '<br>');

                paragraphHtml = `${before}<span class="bg-yellow-200 p-0.5 rounded-sm technique-highlight">${highlighted}</span>${after}`;
            } else {
                paragraphHtml = escapeHtml(paragraph).replace(/\n/g, '<br>');
            }

            highlightedHtml += `<p class="mb-4">${paragraphHtml}</p>`;

            // +2 accounts for the '\n\n' separator, but not after the last paragraph
            currentIndex = paragraphEnd + (pIdx < paragraphs.length - 1 ? 2 : 0);
        });

        passageContentDiv.innerHTML = highlightedHtml;

        // Scroll to the highlighted section
        const highlightedSpan = passageContentDiv.querySelector('.technique-highlight');
        if (highlightedSpan) {
            highlightedSpan.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    } else {
        // If no valid indices, render without highlight
        passageContentDiv.innerHTML = renderPassageHtml(passageText);
        if (startIdx != null || endIdx != null) {
            console.warn(`Invalid highlight range for technique "${technique.name}": start=${startIdx}, end=${endIdx}, textLength=${passageText.length}`);
        }
    }
}

function clearHighlights() {
    const passageContentDiv = document.getElementById('passageContent');
    if (!passageContentDiv) return;

    if (currentPassage) {
        passageContentDiv.innerHTML = renderPassageHtml(currentPassage.content || '');
    } else {
        passageContentDiv.innerHTML = '';
    }
    currentTechnique = null;
}

function handleTextSelection() {
    const selection = window.getSelection();

    if (!selection || selection.isCollapsed || selection.rangeCount === 0) {
        // No selection or selection collapsed; do not clear an existing valid selection
        return;
    }

    const range = selection.getRangeAt(0);
    const passageContentDiv = document.getElementById('passageContent');
    if (!passageContentDiv) return;

    // Check if the selection is within the passage content div
    if (!passageContentDiv.contains(range.commonAncestorContainer)) {
        currentSelection = null;
        const clearSelectionButton = document.getElementById('clearSelectionButton');
        if (clearSelectionButton) clearSelectionButton.classList.add('hidden');
        return;
    }

    // Get the plain text content of the passage div for offset calculation
    const passageText = passageContentDiv.textContent || '';