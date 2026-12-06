import json
import os
import sys
from playwright.sync_api import sync_playwright

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = r'D:\考研题库网站'
ARTIFACT_DIR = r'C:\Users\Flanagan\.gemini\antigravity\brain\6c02d654-563e-4c6e-8a54-ccd10acb55ec'


def verify_tuijie4_dataset():
    json_path = os.path.join(BASE_DIR, 'data', 'politics', 'tuijie4_27.json')
    js_path = os.path.join(BASE_DIR, 'js', 'politics-tuijie4-chapters.js')
    assert os.path.exists(json_path), f'Missing {json_path}'
    assert os.path.exists(js_path), f'Missing {js_path}'

    data = json.load(open(json_path, 'r', encoding='utf-8'))
    assert data['total_papers'] == 4
    assert data['total_questions'] == 132
    assert data['answered_questions'] == 132
    assert len(data['chapters']) == 4

    other_ids = set()
    for other_name in (
        'xiao1000.json',
        'real_exams.json',
        'mocks_27.json',
        'xiao8_27.json',
        'shizheng190_27.json',
        'xiao4_xu3_27.json',
    ):
        other_path = os.path.join(BASE_DIR, 'data', 'politics', other_name)
        if os.path.exists(other_path):
            od = json.load(open(other_path, 'r', encoding='utf-8'))
            for ch in od.get('chapters', []):
                for q in ch.get('questions', []):
                    if q.get('id') is not None:
                        other_ids.add(q['id'])

    seen_ids = set()
    series_counts = {}
    for ch in data['chapters']:
        s = ch['series']
        series_counts[s] = series_counts.get(s, 0) + 1
        assert ch['qCount'] == 33 and len(ch['questions']) == 33
        for idx, q in enumerate(ch['questions'], 1):
            assert q['no'] == idx
            assert q['id'] not in seen_ids and q['id'] not in other_ids
            seen_ids.add(q['id'])
            assert q['stem'] and q['analysis']
            assert sorted(q['choices'].keys()) == ['A', 'B', 'C', 'D']
            if idx <= 16:
                assert q['type'] == 'single' and len(q['answer']) == 1
            else:
                assert q['type'] == 'multi' and len(q['answer']) >= 2

    assert series_counts == {'腿姐冲刺预测4套卷': 4}, f'Unexpected series_counts: {series_counts}'
    print(f'✅ 数据完整性校验通过：腿姐冲刺预测4套卷(4套)共 {len(seen_ids)} 题（无 ID 冲突，全部含题干/四选项/标答/详解）')


def test_politics_tuijie4_e2e():
    verify_tuijie4_dataset()
    os.makedirs(ARTIFACT_DIR, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 920})
        console_errors = []
        page_errors = []
        page.on('console', lambda m: console_errors.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda err: page_errors.append(str(err)))

        study_url = f"file:///{BASE_DIR.replace(os.sep, '/')}/study.html?subject=politics"
        page.goto(study_url, wait_until='networkidle')
        page.wait_for_timeout(600)
        page.evaluate('() => localStorage.clear()')
        page.reload(wait_until='networkidle')
        page.wait_for_timeout(600)

        # Switch to 27模拟卷 -> 腿姐冲刺预测4套卷
        page.click('#trigWb')
        page.wait_for_timeout(150)
        page.locator('#panelWb .title-option', has_text='27模拟卷').click()
        page.wait_for_timeout(350)

        page.click('#trigSubj')
        page.wait_for_timeout(150)
        page.locator('#panelSubj .title-option', has_text='腿姐冲刺预测4套卷').click()
        page.wait_for_timeout(400)

        page.click('#trigChapter')
        page.wait_for_timeout(150)
        tj4_chapters = page.locator('#panelChapter .title-option').all_text_contents()
        assert len(tj4_chapters) == 4, f'Expected 4 腿姐冲刺预测4套卷 chapters, got {tj4_chapters}'
        page.locator('#panelChapter .title-option', has_text='第1套').first.click()
        page.wait_for_timeout(400)

        nav_btns = page.locator('#qnav button')
        assert nav_btns.count() == 33
        assert '满分 50分' in page.locator('#politicsMockExamPanel').text_content()

        # Set 1 Q1 (Answer A)
        assert '潜规则' in page.locator('#questionTextCard .q-stem').text_content()
        page.locator('#questionTextCard .q-choice-item[data-choice="A"]').click()
        page.locator('.politics-grade-submit').click()
        page.wait_for_timeout(150)
        assert '✅ 回答正确' in page.locator('.politics-grade-result').text_content()
        page.click('#btnToggle')
        page.wait_for_timeout(200)
        assert '正确答案A' in page.locator('#solutionTextCard').text_content().replace(' ', '')

        # Set 1 Q17 (Answer ACD)
        nav_btns.nth(16).click()
        page.wait_for_timeout(250)
        assert '木质宽带网' in page.locator('#questionTextCard .q-stem').text_content()
        for ck in ('A', 'C', 'D'):
            page.locator(f'#questionTextCard .q-choice-item[data-choice="{ck}"]').click()
        page.locator('.politics-grade-submit').click()
        page.wait_for_timeout(150)
        assert '✅ 回答正确' in page.locator('.politics-grade-result').text_content()
        page.click('#btnToggle')
        page.wait_for_timeout(200)
        assert '正确答案ACD' in page.locator('#solutionTextCard').text_content().replace(' ', '')
        page.screenshot(path=os.path.join(ARTIFACT_DIR, 'politics_tuijie4_live.png'), full_page=False)

        # Set 4 Q33 multi-choice & option notes
        page.click('#trigChapter')
        page.wait_for_timeout(150)
        page.locator('#panelChapter .title-option', has_text='第4套').first.click()
        page.wait_for_timeout(350)
        nav_btns.nth(32).click()
        page.wait_for_timeout(200)
        assert page.locator('#questionTextCard .q-type-badge').text_content().strip() == '多选题'
        assert page.locator('#questionTextCard .politics-choice-note-add').count() == 4

        # Verify index.html loads cleanly
        index_url = f"file:///{BASE_DIR.replace(os.sep, '/')}/index.html"
        page.goto(index_url, wait_until='networkidle')
        page.wait_for_timeout(500)

        real_console_errs = [e for e in console_errors if not any(x in e for x in ('favicon', 'ERR_FILE_NOT_FOUND'))]
        assert not real_console_errs, f'Console errors: {real_console_errs}'
        assert not page_errors, f'Page errors: {page_errors}'
        browser.close()

    print('✅ 27腿姐冲刺预测4套卷 E2E 浏览器全链路验证全部通过 (0 errors)！')


if __name__ == '__main__':
    test_politics_tuijie4_e2e()
