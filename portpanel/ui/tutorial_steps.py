# -*- coding: utf-8 -*-
"""分章教程的「逐步指引」脚本：每章一组 TourStep，复用现有 GuidedTour 引擎。

用法：
    from portpanel.ui.tutorial_steps import build_steps
    GuidedTour(build_steps('05-debug.md', dlg), dlg).start()

每个步骤都是 TourStep（见 tour_layer.py）：target 返回要高亮的控件，
title / body 是气泡文字，done 给了就变成「做完自动继续」的交互式步骤。
"""
from __future__ import annotations

from typing import List

from portpanel.ui.tour_layer import TourStep

__all__ = ['build_steps', 'chapter_keys']

# 章节 → 演示 key（与 tutorial.CHAPTERS 对应）
_KEYS = {
    '01': 'start', '02': 'api', '03': 'dataflow',
    '04': 'firstrun', '05': 'debug', '06': 'storage',
}


def chapter_keys() -> List[str]:
    return list(_KEYS)


def _tab_count(dlg):
    tb = getattr(dlg, 'tab_bar', None)
    try:
        return tb.count() if tb is not None else 0
    except Exception:
        return 0


def build_steps(chapter_file: str, dlg) -> List[TourStep]:
    """按章节文件名（01-start.md …）返回该章的逐步指引。"""
    prefix = str(chapter_file)[:2]
    if prefix == '01':
        return _steps_01(dlg)
    if prefix == '02':
        return _steps_02(dlg)
    if prefix == '03':
        return _steps_03(dlg)
    if prefix == '04':
        return _steps_04(dlg)
    if prefix == '05':
        return _steps_05(dlg)
    if prefix == '06':
        return _steps_06(dlg)
    return []


# ---------------- 第 1 章：认识画板与图纸 ----------------

def _steps_01(dlg) -> List[TourStep]:
    n0 = {'v': _tab_count(dlg)}

    def _prepare_new():
        n0['v'] = _tab_count(dlg)
        return False

    return [
        TourStep(key='t01-welcome',
                 target=lambda: getattr(dlg, 'view', None),
                 title='第 1 章 · 先认识这块画布',
                 body=('中间这一大片就是<b>画布</b>：所有元素框都放在这里，框与框之间用线连接，'
                       '数据就按连线流动。<br><br>'
                       '· 滚轮缩放 · 按住中键拖动平移 · 点空白处拖出矩形＝框选<br>'
                       '· 点框选中（变青色）· 按 <b>Delete</b> 删除<br>'
                       '· 鼠标<b>悬停</b>在框上会弹出说明卡<br><br>'
                       '下一步我们新建一张自己的图纸。'),
                 anchor='right'),

        TourStep(key='t01-new',
                 target=lambda: getattr(dlg, 'btn_new_drawing', None),
                 title='新建一张图纸',
                 body=('点高亮里的 <b>＋ 新建图纸</b>，给它起个名字（默认已填好，回车即可）。<br><br>'
                       '一张图纸 = 一条独立流水线，互不干扰。'),
                 anchor='below',
                 prepare=_prepare_new,
                 done=lambda: _tab_count(dlg) > n0['v'],
                 hint='点「＋ 新建图纸」并回车，建好会自动继续'),

        TourStep(key='t01-save',
                 target=lambda: getattr(dlg, 'btn_save', None),
                 title='保存你的图纸',
                 body=('点 <b>💾 保存流程</b> 把图纸存成 <code>.wbt</code> 文件，下次可以直接打开。<br><br>'
                       '提示：图纸里可能含你填的接口地址和请求头，<b>不要随手发给别人</b>。'),
                 anchor='below'),

        TourStep(key='t01-load',
                 target=lambda: getattr(dlg, 'btn_load', None),
                 title='把图纸再打开',
                 body=('点 <b>📂 加载流程</b> 选中刚才保存的 .wbt 就能原样回来。<br><br>'
                       '要导入别人给的图纸，用旁边的 <b>⇪ 导入图纸</b>。'),
                 anchor='below'),

        TourStep(key='t01-tools',
                 target=lambda: getattr(dlg, 'btn_tools', None),
                 title='一切工具都在「🛠️ 工具栏」里',
                 body=('后面每一章都会用到这里的按钮。<br><br>'
                       '· 🔢 添加步进器 · 🌐 添加站点解析<br>'
                       '· 🎓 新手引导（一次走完整体流程）<br>'
                       '· 📖 使用教程（分章）＝ 你现在用的这个'),
                 anchor='below'),
    ]


# ---------------- 第 2 章：找接口、配 API 框 ----------------

def _steps_02(dlg) -> List[TourStep]:
    return [
        TourStep(key='t02-src',
                 target=lambda: getattr(dlg, 'btn_image_sources', None),
                 title='第 2 章 · 图源配置',
                 body=('点 <b>📷 图源配置</b> 打开配置窗口：<br><br>'
                       '· 把浏览器里 <b>F12 → Network → Copy as cURL</b> 的内容粘进去，'
                       '会自动拆出地址、参数、请求头<br>'
                       '· 参数表里每一行都有「位置」：路径 / 查询 / 请求头 / 请求体'),
                 anchor='below'),

        TourStep(key='t02-loc',
                 target=lambda: getattr(dlg, 'view', None),
                 title='参数的四个落点',
                 body=('· <b>路径 path</b>：URL 路径的一部分，如 <code>/items/{id}</code><br>'
                       '· <b>查询 query</b>：问号后面，如 <code>?page=1</code><br>'
                       '· <b>请求头 header</b>：认证 token、Referer<br>'
                       '· <b>请求体 body</b>：POST/PUT 的正文<br><br>'
                       '敏感信息写成 <code>${ENV:变量名}</code>，运行时从环境变量读。'),
                 anchor='right'),

        TourStep(key='t02-sync',
                 target=lambda: getattr(dlg, 'btn_sync_cfg', None),
                 title='把画布上的接口同步到图源配置',
                 body=('画布上的 POST/PUT 节点点这里的 <b>同步到图源配置</b>，'
                       '会把它们的入口信息写进图源配置，方便下次直接选。'),
                 anchor='below'),
    ]


# ---------------- 第 3 章：数据流动 ----------------

def _steps_03(dlg) -> List[TourStep]:
    """第 3 章：进章节时已自动打开「演示 · 第3章」临时图纸（3 个节点、2 条连线）。"""
    return [
        TourStep(key='t03-demo',
                 target=lambda: getattr(dlg, 'view', None),
                 title='先看画布：已经替你放好了 3 个框',
                 body=('这张<b>临时演示图纸</b>是自动打开的（不会出现在左侧「已保存流程图」里，'
                       '关掉即消失）。<br><br>'
                       '从左到右：<br>'
                       '① <b>API</b> <code>GET /api/items</code> —— 发请求<br>'
                       '② <b>数据处理</b> <code>$.data.items[*].id</code> —— 取列表里每一项的 id<br>'
                       '③ <b>API</b> <code>GET /api/items/{id}</code> —— 拿 id 去请求详情<br><br>'
                       '它们之间已经有两条黄色连线：①→②（参数 id）、②→③（参数 id）。'),
                 anchor='right'),

        TourStep(key='t03-dp',
                 target=lambda: getattr(dlg, 'view', None),
                 title='把鼠标停在中间的「数据处理」框上',
                 body=('数据处理框<b>不能双击打开</b>——它的信息在<b>悬停说明卡</b>里：'
                       '鼠标停在框上不动，会看到「路径: <code>$.data.items[*].id</code>」'
                       '和「处理后: …」。<br><br>'
                       '这条路径的含义：<br>'
                       '· <code>$</code> 是响应 JSON 的根<br>'
                       '· <code>data.items</code> 是列表<br>'
                       '· <code>[*]</code> 表示「列表里每一项都取一遍」<br>'
                       '· <code>.id</code> 是要的字段<br><br>'
                       '想换字段：删掉这个框，再从上游返回里把新字段拖出来即可（会自动生成新的）。'),
                 anchor='left'),

        TourStep(key='t03-edge',
                 target=lambda: getattr(dlg, 'view', None),
                 title='连线：红点出、绿点进',
                 body=('每个框右侧的<b>红点</b>是输出口，左侧的<b>绿点</b>是输入口。<br><br>'
                       '要自己连一根：按住红点拖到绿点，松手后在弹窗里选参数名。<br>'
                       '现在这两根线就是「数据处理 → ③号 API 的 id 参数」。'),
                 anchor='right'),

        TourStep(key='t03-replace',
                 target=lambda: getattr(dlg, 'view', None),
                 title='参数替换：{id} 与 ${ENV:变量}',
                 body=('看右边的 API 框，路径写的是 <code>/api/items/{id}</code>：'
                       '花括号里的 <code>id</code> 会被同节点里名为 id 的参数值替换。<br><br>'
                       '需要凭据（Cookie / Token）时，把值写成 '
                       '<code>${ENV:你的变量名}</code>，运行时从系统环境变量读，'
                       '图纸里就不会留下明文。<br><br>'
                       '把鼠标停在右边那个 API 框上，悬停卡会显示它当前的路径和参数值。'),
                 anchor='left'),
    ]


# ---------------- 第 4 章：第一次执行 ----------------

def _steps_04(dlg) -> List[TourStep]:
    return [
        TourStep(key='t04-run',
                 target=lambda: getattr(dlg, 'btn_run', None),
                 title='第 4 章 · 点一下执行',
                 body=('点 <b>▶ 执行</b>，程序就按连线顺序跑一遍。<br><br>'
                       '跑的过程中按钮变成 <b>■ 停止</b>，再点一次可以中断。'),
                 anchor='below'),

        TourStep(key='t04-poll',
                 target=lambda: getattr(dlg, 'btn_poll_fold', None),
                 title='轮询参数',
                 body=('点开 <b>▸ 轮询参数</b>：<br><br>'
                       '· <b>轮询次数</b>：整张图纸跑几轮（新手先设 1）<br>'
                       '· <b>自增</b>：自动递增轮数直到跑不动<br>'
                       '· <b>等待时间(秒)</b>：每轮之间的间隔，防止被限流'),
                 anchor='below'),

        TourStep(key='t04-log',
                 target=lambda: getattr(dlg, 'api_log_text', None),
                 title='日志怎么读',
                 body=('▶ 请求 = 正在发 · ◀ 响应 = 状态码 · '
                       '🔄 数组值 = 逐项轮询 · ⏭ 跳过 = 空值 · '
                       '📦 已存 = 落盘成功 · ⏸ 跳过存盘 = 会写原因'),
                 anchor='above'),

        TourStep(key='t04-rich',
                 target=lambda: (getattr(dlg, 'log_tabs', None).tabBar()
                                 if getattr(dlg, 'log_tabs', None) is not None else None),
                 title='点一下「数据处理」选项卡 → 富文本日志',
                 body=('底部的选项卡里第一个就叫 <b>「数据处理」</b>。<br><br>'
                       '当它已经是当前页时，<b>再点它一下</b> → 日志切到<b>富文本</b>：<br>'
                       '· JSON 带颜色、键和值分开着色、缩进对齐，一眼看出结构<br>'
                       '· 富文本开启时，这个选项卡的边框会变<b>绿色</b><br>'
                       '· 再点一下 → 切回纯文本<br><br>'
                       '（数据没变，只是同一条日志换了个更好看的显示方式）'),
                 anchor='above',
                 prepare=lambda: _click_log_tab_if_needed(dlg),
                 done=lambda: bool(getattr(dlg, '_log_rich_mode', False)),
                 hint='点一下底部「数据处理」选项卡，变富文本后会自动继续'),
    ]




def _click_log_tab_if_needed(dlg):
    """进入这一步时如果「数据处理」不是当前页，先帮用户切过去（点一下就进入下一步）。"""
    try:
        lt = getattr(dlg, 'log_tabs', None)
        if lt is not None and lt.currentIndex() != 0:
            lt.setCurrentIndex(0)
    except Exception:
        pass

# ---------------- 第 5 章：调试 ----------------

def _steps_05(dlg) -> List[TourStep]:
    return [
        TourStep(key='t05-hover',
                 target=lambda: getattr(dlg, 'btn_hover_tip', None),
                 title='第 5 章 · 悬停说明',
                 body=('这个按钮是<b>悬停提示总闸</b>：开着时，鼠标停在任意元素框上都会弹出说明卡，'
                       '显示端口、当前值和是否已连线。'),
                 anchor='below'),

        TourStep(key='t05-dot',
                 target=lambda: getattr(dlg, 'view', None),
                 title='断点：让请求停在半路',
                 body=('每个元素框<b>右下角</b>有个小圆点：<br>'
                       '· 空心 = 没开断点 · 实心红 = 已开断点<br><br>'
                       '点一下就能开/关。开启后执行时会在<b>请求发出前</b>暂停。'),
                 anchor='left'),

        TourStep(key='t05-panel',
                 target=lambda: getattr(dlg, 'btn_breakpoints', None),
                 title='断点管理面板（节点观察器）',
                 body=('点 <b>○ 断点 N</b> 打开面板：列出画布上<b>全部</b>元素框，'
                       '没开断点的是灰色空心点，点一下即可切换；「查看」打开详情。'),
                 anchor='below'),

        TourStep(key='t05-detail',
                 target=lambda: getattr(dlg, 'view', None),
                 title='暂停之后：左请求、右响应',
                 body=('停在断点时，详情面板<b>左边是即将发出的请求、右边是响应</b>，'
                       '下面四个动作：放行 / 改包放行 / 丢弃 / 关闭断点。<br><br>'
                       '面板拖到屏幕边缘可吸附隐藏，鼠标再碰边自动滑出。'),
                 anchor='right'),
    ]


# ---------------- 第 6 章：落盘 ----------------

def _steps_06(dlg) -> List[TourStep]:
    return [
        TourStep(key='t06-container',
                 target=lambda: getattr(dlg, 'btn_add_container', None),
                 title='第 6 章 · 容器框：文件存到哪',
                 body=('点 <b>📦 容器框</b> 放一个容器，再点框上的 <b>「选择存储路径」</b> 按钮选目录。<br>'
                       '把上游的输出连到容器的 <b>file</b> 输入点，文件就会落盘。<br><br>'
                       '文件按内容哈希命名，同样内容不会存两份。'),
                 anchor='below'),

        TourStep(key='t06-rule',
                 target=lambda: getattr(dlg, 'view', None),
                 title='规则模式：自动建子文件夹',
                 body=('容器里可以打开「规则」：<br>'
                       '· <b>创建时机路径</b>：用字段值当文件夹名，如 <code>$.title</code><br>'
                       '· <b>时间规则</b>：再套一层日期<br>'
                       '· <b>兜底路径</b>：字段为空时用它'),
                 anchor='right'),

        TourStep(key='t06-db',
                 target=lambda: getattr(dlg, 'btn_add_db', None),
                 title='数据库框：记「处理过哪些」',
                 body=('点 <b>🗄️ 数据库框</b>，会先让你选一个 .csv（可新建），选完节点就出现；<br>'
                       '写入模式 upsert + 主键列（如 id）＝ 有则更新、无则新增。<br><br>'
                       '<b>双击数据库框</b>会用系统默认程序打开它。'),
                 anchor='below'),
    ]
