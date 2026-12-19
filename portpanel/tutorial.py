# -*- coding: utf-8 -*-
"""分章教程：章节清单 + 每章的演示图纸（在内存里生成，不使用任何外部数据）。

章节正文是 `docs/tutorial/*.md`（随仓库分发，纯文本、可离线阅读）。
演示图纸由 `build_demo(key)` 现拼：指向 example.com 的占位接口，
不含任何真实站点地址、凭据或私人数据。
"""
from __future__ import annotations

import json
import os

__all__ = ['CHAPTERS', 'load_chapter', 'build_demo']

# (文件名, 显示标题, 演示 key 或 None)
CHAPTERS = [
    ('01-start.md',          '第 1 章 · 认识端口画板与第一张图纸', 'start'),
    ('02-api-node.md',       '第 2 章 · 找到接口，并把 API 框配好', 'api'),
    ('03-data-flow.md',      '第 3 章 · 让数据流动：数据处理与参数替换', 'dataflow'),
    ('04-output-drag.md',    '第 4 章 · 从输出树拖数据到元素框', 'drag'),
    ('05-first-run.md',      '第 5 章 · 第一次执行：轮询参数与日志', 'firstrun'),
    ('06-debug.md',          '第 6 章 · 调试：断点、悬停卡与报文对照', 'debug'),
    ('07-storage.md',        '第 7 章 · 把结果存下来：容器框与数据库框', 'storage'),
    ('08-full-workflow.md',  '第 8 章 · 完整工作流实战：列表→详情→落盘', 'workflow'),
    ('09-logic-gate.md',     '第 9 章 · 逻辑门：给流程加条件闸门', 'gate'),
    ('10-industrial.md',     '第 10 章 · Alpha 工业线：Modbus/PROFINET/WebSocket', 'industrial'),
    ('11-bundle.md',         '第 11 章 · 图纸压缩包：导出 / 导入 / 拖入', 'bundle'),
]


def _tutorial_dir() -> str:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, 'docs', 'tutorial')


def load_chapter(filename: str) -> str:
    """读取某一章 markdown 正文；文件不存在时返回一句提示而不是抛异常。"""
    path = os.path.join(_tutorial_dir(), filename)
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception:
        return '# 找不到这一章\n\n`%s` 不存在，请确认 docs/tutorial/ 是否完整。' % filename


# ---------------- 演示图纸 ----------------

def _api(pos=(80, 80), path='/api/items', params=None, base='https://example.com'):
    return {
        'type': 'APINode', 'pos_x': pos[0], 'pos_y': pos[1],
        'method': 'GET', 'url_path': path,
        'params': list(params or []),
        'headers': {}, 'result_json': '', 'concat_widgets': [],
        'body': '', 'body_kind': 'none',
        'api_ref': {'name': '示例接口', 'base_url': base, 'endpoints': []},
    }


def _param(name, value='', loc='query', source=''):
    return {'name': name, 'type': 'string', 'value': value, 'note': '',
            'location': loc, 'source_path': source}


def _dp(pos, source_path):
    return {'type': 'DataProcessNode', 'pos_x': pos[0], 'pos_y': pos[1],
            'regex': '', 'replacement': '$1', 'source_data': '',
            'processed_data': '', 'source_path': source_path,
            'csv_source_file': '', 'csv_source_header': '', 'key_by': ''}


def _container(pos, path):
    return {'type': 'ContainerNode', 'pos_x': pos[0], 'pos_y': pos[1],
            'storage_path': path, 'stored_bytes': 0, 'total_files': 0,
            'rule_enabled': False, 'rule_creation_path': '',
            'rule_time_enabled': False, 'rule_time_format': '%Y-%m-%d',
            'rule_parts': [], 'rule_part_counter': 0}


def _csv(pos, path):
    return {'type': 'CsvDataNode', 'pos_x': pos[0], 'pos_y': pos[1],
            'file_path': path, 'current_row': 0, 'start_row': 0,
            'ingest_mode': 'upsert', 'key_column': 'id'}


def _demo_dir() -> str:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, 'temp', 'tutorial_demos')


def _demo_path(name: str) -> str:
    return os.path.join(_demo_dir(), name)


def build_demo(key: str) -> dict | None:
    """按章节 key 现拼一张演示图纸；未知 key 返回 None。"""
    if key == 'start':
        return {'version': 1, 'nodes': [
            _api((120, 140), '/api/items', [_param('page', '1')]),
            _dp((420, 140), '$.data.items[*].id'),
        ], 'connections': [], 'classes': []}

    if key == 'api':
        return {'version': 1, 'nodes': [
            _api((120, 160), '/api/items',
                 [_param('page', '1', 'query'), _param('size', '20', 'query')]),
        ], 'connections': [], 'classes': []}

    if key == 'dataflow':
        return {'version': 1, 'nodes': [
            _api((80, 120), '/api/items', [_param('page', '1')]),
            _dp((420, 120), '$.data.items[*].id'),
            _api((760, 120), '/api/items/{id}', [_param('id', '', 'path', '$.id')]),
        ], 'connections': [
            {'start_node': 0, 'end_node': 1, 'end_param': 'id'},
            {'start_node': 1, 'end_node': 2, 'end_param': 'id'},
        ], 'classes': []}

    if key == 'firstrun':
        return {'version': 1, 'nodes': [
            _api((80, 120), '/api/items', [_param('page', '1')]),
            _dp((420, 120), '$.data.items[*].id'),
        ], 'connections': [
            {'start_node': 0, 'end_node': 1, 'end_param': 'id'},
        ], 'classes': []}

    if key == 'debug':
        return {'version': 1, 'nodes': [
            _api((80, 120), '/api/items', [_param('page', '1')]),
            _dp((420, 120), '$.data.items[*].id'),
        ], 'connections': [
            {'start_node': 0, 'end_node': 1, 'end_param': 'id'},
        ], 'classes': []}

    if key == 'workflow':
        return {'version': 1, 'nodes': [
            _api((60, 120), '/api/items', [_param('page', '1')]),
            _dp((360, 120), '$.data.items[*].id'),
            _api((660, 120), '/api/items/{id}', [_param('id', '', 'path', '$.id')]),
            _dp((960, 120), '$.data.file'),
            _container((1260, 120), _demo_path('files')),
        ], 'connections': [
            {'start_node': 0, 'end_node': 1, 'end_param': 'id'},
            {'start_node': 1, 'end_node': 2, 'end_param': 'id'},
            {'start_node': 2, 'end_node': 3, 'end_param': 'id'},
            {'start_node': 3, 'end_node': 4, 'end_param': 'file'},
        ], 'classes': []}

    if key == 'gate':
        return {'version': 1, 'nodes': [
            _api((60, 120), '/api/items', [_param('page', '1')]),
            _dp((360, 60), '$.data.ok'),
            _dp((360, 200), '$.data.ready'),
            {'type': 'SwitchNode', 'pos_x': 620, 'pos_y': 120,
             'name': '与门 AND', 'enabled': True, 'mode': 'AND'},
        ], 'connections': [], 'classes': []}

    if key == 'industrial':
        return {'version': 1, 'nodes': [
            {'type': 'PortNode', 'pos_x': 360, 'pos_y': 140,
             'proto': 'modbus', 'name': 'Modbus TCP 示例',
             'listen_port': 1502, 'unit': 1, 'forward': '',
             'map_ranges': [[0, 4]], 'frame_id': '', 'slot_spec': [[1, 1, 4]],
             'ws_path': '', 'ws_direction': 'both',
             'inputs': ['in1'], 'outputs': []},
        ], 'connections': [], 'classes': []}

    if key == 'drag':
        # 章节专用的临时 API 节点：公共示例接口（不是本机图源配置里的任何条目）
        api = _api((420, 200), '/posts', [_param('userId', '1', 'query')],
                   base='https://jsonplaceholder.typicode.com')
        api['api_ref'] = {'name': '临时示例接口（公共演示）',
                          'base_url': 'https://jsonplaceholder.typicode.com',
                          'endpoints': []}
        return {'version': 1, 'nodes': [api], 'connections': [], 'classes': []}

    if key == 'bundle':
        return {'version': 1, 'nodes': [
            _api((320, 160), '/api/items', [_param('page', '1')]),
        ], 'connections': [], 'classes': []}

    if key == 'storage':
        return {'version': 1, 'nodes': [
            _api((80, 120), '/api/items', [_param('page', '1')]),
            _dp((420, 120), '$.data.items[*].id'),
            _container((760, 60), _demo_path('files')),
            _csv((760, 300), _demo_path('seen.csv')),
        ], 'connections': [
            {'start_node': 0, 'end_node': 1, 'end_param': 'id'},
            {'start_node': 1, 'end_node': 2, 'end_param': 'file'},
            {'start_node': 1, 'end_node': 3, 'end_param': 'id'},
        ], 'classes': []}

    return None


def write_demo(key: str) -> str | None:
    """把演示图纸写到临时文件并返回路径（供画布加载）。"""
    data = build_demo(key)
    if data is None:
        return None
    # 演示图纸放 temp/tutorial_demos（不是已保存流程图目录），
    # 所以不会出现在左侧「已保存流程图」列表里，随演示而来、可随意删除。
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(root, 'temp', 'tutorial_demos')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, '演示_%s.wbt' % key)
    if key == 'storage':
        # 演示里的数据库框指向 seen.csv：CSV 节点加载时要求文件已存在，
        # 否则会被当成「失效元素」删掉并弹告警 → 这里先把目录和表头建好。
        os.makedirs(out_dir, exist_ok=True)
        csv_path = os.path.join(out_dir, 'seen.csv')
        if not os.path.exists(csv_path):
            with open(csv_path, 'w', encoding='utf-8') as f:
                f.write('id,title\n')
        os.makedirs(os.path.join(out_dir, 'files'), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return path
