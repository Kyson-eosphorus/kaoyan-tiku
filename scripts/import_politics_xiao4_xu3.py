r"""Import 27肖秀荣四套卷 (4 papers, 132 questions) and 27徐涛三套卷 (3 papers, 99 questions) from fetched upstream repo."""
import json
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

SRC_REPO = r'C:\Users\Flanagan\.gemini\antigravity\brain\6c02d654-563e-4c6e-8a54-ccd10acb55ec\scratch\eternity_kaoyan_tiku'
BASE_DIR = r'D:\考研题库网站'
DATA_DIR = os.path.join(BASE_DIR, 'data', 'politics')
JS_OUT = os.path.join(BASE_DIR, 'js', 'politics-xiao4-xu3-chapters.js')
JSON_OUT = os.path.join(DATA_DIR, 'xiao4_xu3_27.json')

TARGET_SERIES_ORDER = ('肖秀荣四套卷', '徐涛三套卷')


def load_upstream_mocks():
    raw = subprocess.check_output(
        ['git', '-C', SRC_REPO, 'show', 'FETCH_HEAD:js/politics-mocks-chapters.js']
    ).decode('utf-8')
    start = raw.index('{')
    end = raw.rindex('}') + 1
    return json.loads(raw[start:end])


def collect_existing_ids():
    existing = {}
    for fname in ('xiao1000.json', 'real_exams.json', 'mocks_27.json', 'xiao8_27.json', 'shizheng190_27.json'):
        fpath = os.path.join(DATA_DIR, fname)
        if not os.path.exists(fpath):
            continue
        data = json.load(open(fpath, 'r', encoding='utf-8'))
        for ch in data.get('chapters', []):
            for q in ch.get('questions', []):
                qid = q.get('id')
                if qid is not None:
                    existing[qid] = fname
    return existing


def main():
    upstream = load_upstream_mocks()
    existing_ids = collect_existing_ids()

    selected = []
    for series in TARGET_SERIES_ORDER:
        matches = [ch for ch in upstream.get('chapters', []) if ch.get('series') == series]
        selected.extend(matches)

    assert len(selected) == 7, f'Expected 7 papers (4 Xiao4 + 3 Xu3), got {len(selected)}'

    seen_ids = set()
    total_qs = 0
    for ch in selected:
        qs = ch.get('questions', [])
        assert len(qs) == 33, f"Paper {ch.get('name')} expected 33 questions, got {len(qs)}"
        for idx, q in enumerate(qs, 1):
            assert q.get('no') == idx, f"{ch.get('name')} Q index mismatch: {q.get('no')} != {idx}"
            qid = q.get('id')
            assert qid is not None, f"{ch.get('name')} Q{idx} missing id"
            assert qid not in seen_ids, f'Internal duplicate ID: {qid}'
            assert qid not in existing_ids, f'ID collision {qid} with {existing_ids[qid]}'
            seen_ids.add(qid)

            expected_type = 'single' if idx <= 16 else 'multi'
            assert q.get('type') == expected_type, f"{ch.get('name')} Q{idx} expected {expected_type}, got {q.get('type')}"
            assert str(q.get('stem') or '').strip(), f"{ch.get('name')} Q{idx} empty stem"

            choices = q.get('choices') or {}
            assert sorted(choices.keys()) == ['A', 'B', 'C', 'D'], f"{ch.get('name')} Q{idx} bad choice keys: {choices.keys()}"
            for opt in ('A', 'B', 'C', 'D'):
                assert str(choices[opt] or '').strip(), f"{ch.get('name')} Q{idx} empty choice {opt}"

            ans = str(q.get('answer') or '').strip().upper()
            if expected_type == 'single':
                assert re.match(r'^[A-D]$', ans), f"{ch.get('name')} Q{idx} bad single answer: {ans!r}"
            else:
                assert re.match(r'^[A-D]{2,4}$', ans), f"{ch.get('name')} Q{idx} bad multi answer: {ans!r}"

            assert str(q.get('analysis') or '').strip(), f"{ch.get('name')} Q{idx} empty analysis"
            total_qs += 1

    assert total_qs == 231, f'Expected 231 total questions, got {total_qs}'

    payload = {
        'bank_code': 'politics-xiao4-xu3-27',
        'bank_name': '考研政治 27肖秀荣四套卷 + 徐涛三套卷（7套卷231题含答案详解）',
        'edition': '27',
        'total_papers': len(selected),
        'total_questions': total_qs,
        'answered_questions': total_qs,
        'chapters': selected,
    }

    with open(JSON_OUT, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    js_body = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    with open(JS_OUT, 'w', encoding='utf-8') as f:
        f.write('/* 考研政治 27肖秀荣四套卷 + 徐涛三套卷全量题库数据 (7套卷 231题，含题干、选项、答案与详解) */\n')
        f.write("(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : this)).POLITICS_XIAO4_XU3_DATA = ")
        f.write(js_body)
        f.write(';\n')
        f.write("if (typeof module !== 'undefined' && module.exports) module.exports = (typeof window !== 'undefined' ? window : globalThis).POLITICS_XIAO4_XU3_DATA;\n")

    print(f'✅ Imported 肖秀荣四套卷(4) + 徐涛三套卷(3): {total_qs} questions, 0 ID collisions')
    print(f'   JSON: {JSON_OUT} ({os.path.getsize(JSON_OUT):,} bytes)')
    print(f'   JS:   {JS_OUT} ({os.path.getsize(JS_OUT):,} bytes)')


if __name__ == '__main__':
    main()
