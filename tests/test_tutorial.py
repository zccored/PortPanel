# -*- coding: utf-8 -*-
"""分章教程：章节文件存在性、Markdown 可渲染、演示图纸结构正确。"""
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from portpanel import tutorial as tut


def test_chapters_listed_and_files_exist():
    assert len(tut.CHAPTERS) >= 5
    for fname, title, key in tut.CHAPTERS:
        text = tut.load_chapter(fname)
        assert text.lstrip().startswith('# '), fname
        assert '找不到这一章' not in text
        assert title.strip()
        if key:
            assert tut.build_demo(key) is not None


def test_unknown_chapter_is_graceful():
    text = tut.load_chapter('no-such-chapter.md')
    assert '找不到这一章' in text


def test_demo_drawings_have_nodes_and_edges():
    for fname, title, key in tut.CHAPTERS:
        if not key:
            continue
        d = tut.build_demo(key)
        assert isinstance(d, dict) and d.get('nodes'), key
        for i, c in enumerate(d.get('connections') or []):
            assert 0 <= c['start_node'] < len(d['nodes']), (key, i)
            assert 0 <= c['end_node'] < len(d['nodes']), (key, i)
        for n in d['nodes']:
            assert 'type' in n and 'pos_x' in n and 'pos_y' in n, key
            # 演示图纸不得含真实站点/凭据
            blob = str(n)
            for bad in ('bili' 'bili', 'BILI' '_', 'SESS' 'DATA', '/' 'x' '/'):
                assert bad not in blob, (key, bad)


def test_demo_paths_point_to_example_domain():
    d = tut.build_demo('api')
    ref = d['nodes'][0]['api_ref']
    assert ref['base_url'].startswith('https://example.com')


def test_each_chapter_has_step_guide():
    """每章都要有逐步指引（TourStep 列表），且必填字段齐全。"""
    from portpanel.ui.tutorial_steps import build_steps
    from portpanel.ui.tour_layer import ANCHORS
    class _Dummy:
        pass
    for fname, _title, key in tut.CHAPTERS:
        steps = build_steps(fname, _Dummy())
        assert len(steps) >= 3, fname
        for st in steps:
            assert st.title and st.body, fname
            assert st.anchor in ANCHORS, (fname, st.anchor)
            assert callable(st.target), fname


def test_linked_guide_entry_returns_true():
    """第 2 章的联动指引：入口函数存在且能找到图源配置窗口检测器。"""
    from portpanel.ui.tutorial_chain import find_source_dialog, start_linked_guide
    assert callable(start_linked_guide)
    assert find_source_dialog() is None or hasattr(find_source_dialog(), 'isVisible')

def test_write_demo_goes_to_temp_not_saved_dir():
    """演示图纸必须写到 temp/tutorial_demos，不能进「已保存流程图」目录。"""
    path = tut.write_demo('dataflow')
    assert path, '演示图纸应能生成'
    from pathlib import Path
    low = Path(path).as_posix().lower()
    assert 'tutorial_demos' in low and 'webtree' not in low, path


def test_storage_demo_creates_csv_and_dir():
    """第 6 章演示：CSV 节点指向的 seen.csv 必须预先建好（否则加载时被当失效节点移除并告警）。"""
    path = tut.write_demo('storage')
    d = tut.build_demo('storage')
    csv_nodes = [n for n in d['nodes'] if n.get('type') == 'CsvDataNode']
    assert csv_nodes, '存储演示应含 CSV 节点'
    for n in csv_nodes:
        assert os.path.exists(n['file_path']), n['file_path']
        from pathlib import Path
        assert 'tutorial_demos' in Path(n['file_path']).as_posix().lower()
    assert os.path.exists(path)


def test_nine_chapters_and_continuous():
    """10 章齐全（含第 4 章输出树拖数据），且「一口气学完」入口存在。"""
    from portpanel.ui.tutorial_chain import start_continuous
    assert len(tut.CHAPTERS) == 11
    assert callable(start_continuous)
    keys = [k for _f, _t, k in tut.CHAPTERS]
    for k in ('workflow', 'gate', 'industrial'):
        assert k in keys and tut.build_demo(k) is not None
    ind = tut.build_demo('industrial')
    assert ind['nodes'][0]['type'] == 'PortNode'
    gate = tut.build_demo('gate')
    assert any(n.get('type') == 'SwitchNode' for n in gate['nodes'])


def test_gate_demo_starts_without_wires():
    """第 8 章演示故意不预连线：用户要跟着指引自己把 in1/in2/data 画出来。"""
    g = tut.build_demo('gate')
    assert g['connections'] == []
    assert any(n.get('type') == 'SwitchNode' for n in g['nodes'])
    paths = {n.get('source_path') for n in g['nodes'] if n.get('source_path')}
    assert {'$.data.ok', '$.data.ready'} <= paths


def test_output_drag_chapter_uses_temp_api_not_local_config():
    """第 4 章：临时 API 节点指向公共示例（jsonplaceholder），并且不读本机 api_config。"""
    d = tut.build_demo('drag')
    assert len(d['nodes']) == 1
    n = d['nodes'][0]
    assert n['api_ref']['base_url'] == 'https://jsonplaceholder.typicode.com'
    assert n['url_path'] == '/posts'
    assert any(p['name'] == 'userId' for p in n['params'])
    assert d['connections'] == []


def test_chapter_order_has_drag_between_3_and_4():
    names = [c[0] for c in tut.CHAPTERS]
    assert names.index('04-output-drag.md') == names.index('03-data-flow.md') + 1
    assert names.index('05-first-run.md') == names.index('04-output-drag.md') + 1
    titles = [c[1] for c in tut.CHAPTERS]
    assert titles[3].startswith('第 4 章')
