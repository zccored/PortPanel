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
    fn = {
        '01': _steps_01, '02': _steps_02, '03': _steps_03,
        '04': _steps_drag,          # 新：输出树拖数据
        '05': _steps_04, '06': _steps_05, '07': _steps_06,
        '08': _steps_07, '09': _steps_08, '10': _steps_09,
        '11': _steps_11,
    }.get(prefix)
    return fn(dlg) if fn else []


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


# ---------------- 第 4 章：从输出树拖数据 ----------------

def _drag_trees(dlg):
    """右侧「输出」选项卡里已经生成的 JSON 树（执行之后才会有）。"""
    try:
        from portpanel.ui.flow_editor import SourceJSONTreeWidget
        return list(dlg.findChildren(SourceJSONTreeWidget))
    except Exception:
        return []


def _drag_tree_has_data(dlg) -> bool:
    for t in _drag_trees(dlg):
        try:
            if t.topLevelItemCount() > 0:
                return True
        except Exception:
            pass
    return False


def _drag_tree_expanded(dlg) -> bool:
    for t in _drag_trees(dlg):
        try:
            for i in range(t.topLevelItemCount()):
                it = t.topLevelItem(i)
                if it.isExpanded() or getattr(it, 'childCount', lambda: 0)() > 0 and any(
                        it.child(j).isExpanded() for j in range(it.childCount())):
                    return True
        except Exception:
            continue
    return False


def _drag_param_bound(dlg) -> bool:
    """有参数已被拖入路径（API 节点 params 里的 source_path 非空）。"""
    try:
        for n in getattr(getattr(dlg, 'scene', None), 'nodes', []):
            for p in (getattr(n, 'params', None) or []):
                if isinstance(p, dict) and p.get('source_path'):
                    return True
    except Exception:
        pass
    return False


def _steps_drag(dlg) -> List[TourStep]:
    """第 4 章：临时 API 节点 → 执行一次 → 展开输出树 → 把子节点拖进元素框。"""
    return [
        TourStep(key='t04-demo',
                 target=lambda: getattr(dlg, 'view', None),
                 title='第 4 章 · 这张图纸只有一个「临时 API 节点」',
                 body=('它指向公共示例接口 <code>https://jsonplaceholder.typicode.com/posts</code>，'
                       '带一个查询参数 <code>userId=1</code>。<br><br>'
                       '它是<b>临时模板</b>，不是你「📷 图源配置」里存的接口。<br>'
                       '这一章只干一件事：<b>执行一次 → 得到输出树 → 把树枝拖进元素框</b>。'),
                 anchor='right'),

        TourStep(key='t04-run',
                 target=lambda: getattr(dlg, 'btn_run', None),
                 title='先点一次「▶ 执行」，树才会出现',
                 body=('点 <b>▶ 执行</b>，等它跑完。<br><br>'
                       '右侧「输出」选项卡里会出现一棵<b>键 / 值 / 类型</b> 三列的树 —— '
                       '这就是刚才这次请求的结果。<br>'
                       '<b>没执行过 = 没有树可拖</b>。'),
                 anchor='below',
                 done=lambda: _drag_tree_has_data(dlg),
                 hint='点「▶ 执行」并等它跑完，出现输出树后自动继续'),

        TourStep(key='t04-expand',
                 target=lambda: (getattr(dlg, 'log_tabs', None).tabBar()
                                 if getattr(dlg, 'log_tabs', None) is not None else None),
                 title='切到「输出」选项卡，点 ▸ 展开一层',
                 body=('点底部/右侧的 <b>「输出」</b> 选项卡切过去，<br>'
                       '然后点树节点前面的 <b>▸</b> 把它展开。<br><br>'
                       '<b>只有展开过的节点，子节点才能拖。</b>'),
                 anchor='left',
                 done=lambda: _drag_tree_expanded(dlg),
                 hint='点「输出」选项卡，点 ▸ 展开一个节点后自动继续'),

        TourStep(key='t04-drag',
                 target=lambda: (_drag_trees(dlg)[0] if _drag_trees(dlg)
                                 else getattr(dlg, 'view', None)),
                 title='把子节点拖到 API 的「参数输入框」上',
                 body=('高亮的就是刚才那棵<b>输出树</b>：从里面按住一个子节点'
                       '（例如 <code>title</code>），拖到左侧 API 节点的<b>参数输入框</b>上松手。<br><br>'
                       '会发生什么：<br>'
                       '· 参数框里显示成那条路径（如 <code>$.title</code>）<br>'
                       '· 如果这个参数原来连着线，会在中间自动插入一个<b>数据处理</b>框<br>'
                       '· 程序记住 <code>source_path</code>，下次执行按路径取值'),
                 anchor='right',
                 done=lambda: _drag_param_bound(dlg),
                 hint='把树里的子节点拖到左侧 API 的参数框上，成功后自动继续'),

        TourStep(key='t04-rules',
                 target=lambda: getattr(dlg, 'view', None),
                 title='拖入规范：一共 4 个可落点',
                 body=('① <b>API 参数输入框</b> → 绑定路径，必要时插数据处理框<br>'
                       '② <b>API 拼合栏</b>（拼文字的输入框）→ 填数据并自动接上游，数组路径驱动内轮询<br>'
                       '③ <b>容器框「创建时机」行</b> → 用这个字段的值当子文件夹名<br>'
                       '④ <b>容器框「规则拼合栏」</b> → 填数据并自动接上游<br><br>'
                       '拖到画布空白 / 标题行 = <b>什么也不会发生</b>（正常）。<br>'
                       '路径是带下标的：<code>$.data.items[0].id</code>。'),
                 anchor='right'),
    ]


# ---------------- 第 5 章：第一次执行 ----------------

def _steps_04(dlg) -> List[TourStep]:
    return [
        TourStep(key='t04-run',
                 target=lambda: getattr(dlg, 'btn_run', None),
                 title='第 5 章 · 点一下执行',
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

# ---------------- 第 6 章：调试 ----------------

def _steps_05(dlg) -> List[TourStep]:
    return [
        TourStep(key='t05-hover',
                 target=lambda: getattr(dlg, 'btn_hover_tip', None),
                 title='第 6 章 · 悬停说明',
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


# ---------------- 第 7 章：落盘 ----------------

def _steps_06(dlg) -> List[TourStep]:
    return [
        TourStep(key='t06-container',
                 target=lambda: getattr(dlg, 'btn_add_container', None),
                 title='第 7 章 · 容器框：文件存到哪',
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


# ---------------- 第 8 章：完整工作流 ----------------

def _steps_07(dlg) -> List[TourStep]:
    return [
        TourStep(key='t07-pipeline',
                 target=lambda: getattr(dlg, 'view', None),
                 title='第 8 章 · 一条完整流水线（5 个框、4 条线）',
                 body=('这张演示图纸已经替你连好了：<br>'
                       '① API <code>/api/items</code>　→　② 数据处理 <code>$.data.items[*].id</code><br>'
                       '③ API <code>/api/items/{id}</code>　→　④ 数据处理 <code>$.data.file</code><br>'
                       '⑤ 容器框 <code>temp/tutorial_demos/files</code><br><br>'
                       '从左到右 = 列表 → 逐项详情 → 取文件 → 落盘。'),
                 anchor='right'),

        TourStep(key='t07-fanout',
                 target=lambda: getattr(dlg, 'view', None),
                 title='② 里的 [*]：一个列表变 N 次请求',
                 body=('数据处理路径 <code>$.data.items[*].id</code> 里的 <code>[*]</code> '
                       '表示「列表里每一项都取一遍」——下游的 ③ 会被执行 N 次，每次换一个 id。<br><br>'
                       '日志里会出现 <code>🔄 参数 \'id\' 检测到 N 个数组值，将逐一轮询</code>。'),
                 anchor='left'),

        TourStep(key='t07-container',
                 target=lambda: getattr(dlg, 'view', None),
                 title='⑤ 容器框：改到你自己的目录',
                 body=('点 ⑤ 容器框上的 <b>「选择存储路径」</b> 换一个你找得到的文件夹。<br><br>'
                       '执行后日志里 <code>📦 容器: 已存: …</code> 表示落盘成功；'
                       '<code>⏸ 跳过存盘</code> 会写明原因（比如同内容已存在）。'),
                 anchor='left'),

        TourStep(key='t07-run',
                 target=lambda: getattr(dlg, 'btn_run', None),
                 title='跑一遍，看日志',
                 body=('点 <b>▶ 执行</b>：<br>'
                       '· 先看 ② 数出几个 id<br>'
                       '· 再看 ③ 有没有逐个发详情请求<br>'
                       '· 最后看 ⑤ 有没有 📦 已存<br><br>'
                       '出问题就按第 6 章的办法：开断点、悬停看值。'),
                 anchor='below'),
    ]


# ---------------- 第 9 章：逻辑门 ----------------

def _switch_in_gate(dlg):
    """画布上的逻辑门节点（第 9 章演示里只有一个）。"""
    for n in getattr(getattr(dlg, 'scene', None), 'nodes', []):
        if type(n).__name__ == 'SwitchNode':
            return n
    return None


def _gate_connected(dlg, param, source_path=None):
    """判断：逻辑门的某个输入（in1 / in2 / data）是否已连上指定来源。"""
    sw = _switch_in_gate(dlg)
    if sw is None:
        return False
    for c in getattr(getattr(dlg, 'scene', None), 'connections', []):
        if getattr(c, 'end_obj', None) is not sw:
            continue
        if getattr(c, 'end_param', '') != param:
            continue
        if source_path is None:
            return True
        if getattr(c.start_obj, 'source_path', '') == source_path:
            return True
    return False


def _steps_08(dlg) -> List[TourStep]:
    """第 9 章：不预先连线 —— 指引带着用户把三根线画出来，画对才进下一步。"""
    return [
        TourStep(key='t08-layout',
                 target=lambda: getattr(dlg, 'view', None),
                 title='第 9 章 · 先认清这 4 个框',
                 body=('画布上已经放好了、但<b>还没连线</b>：<br>'
                       '· 左下 <b>API</b>（提供数据）<br>'
                       '· 上方 <b>数据处理</b> <code>$.data.ok</code> → 接门的 <b>in1</b><br>'
                       '· 下方 <b>数据处理</b> <code>$.data.ready</code> → 接门的 <b>in2</b><br>'
                       '· 右边绿色框 = <b>与门 AND</b>，左侧有 in1 / in2 / data 三个输入点<br><br>'
                       '接下来我们一根线一根线地连。'),
                 anchor='right'),

        TourStep(key='t08-wire-in1',
                 target=lambda: getattr(dlg, 'view', None),
                 title='画第一根线：把 in1 接上',
                 body=('1. 找到<b>上方</b>那个 <b>数据处理</b> 框（<code>$.data.ok</code>）<br>'
                       '2. 按住它右侧的<b>红点</b>（输出口），拖到<b>与门</b>左侧的<b>绿点</b>上松手<br>'
                       '3. 弹出的参数选择里选 <b>in1</b>'),
                 anchor='left',
                 done=lambda: _gate_connected(dlg, 'in1', '$.data.ok'),
                 hint='把上方数据处理框的红点拖到门的 in1 上，连对会自动继续'),

        TourStep(key='t08-wire-in2',
                 target=lambda: getattr(dlg, 'view', None),
                 title='画第二根线：把 in2 接上',
                 body=('同样地，把<b>下方</b>那个 <b>数据处理</b> 框（<code>$.data.ready</code>）<br>'
                       '的红点拖到与门的 <b>in2</b> 上。'),
                 anchor='left',
                 done=lambda: _gate_connected(dlg, 'in2', '$.data.ready'),
                 hint='把下方数据处理框的红点拖到门的 in2 上'),

        TourStep(key='t08-wire-data',
                 target=lambda: getattr(dlg, 'view', None),
                 title='画第三根线：把要放行的数据接到 data',
                 body=('把左下角 <b>API</b> 框的红点拖到与门的 <b>data</b> 上。<br><br>'
                       '这根线是「条件成立时要放行的那份数据」。'),
                 anchor='left',
                 done=lambda: _gate_connected(dlg, 'data'),
                 hint='把 API 框的红点拖到门的 data 上'),

        TourStep(key='t08-ports',
                 target=lambda: getattr(dlg, 'view', None),
                 title='连好了！再看右边的两个输出',
                 body=('现在三根线都在了：in1、in2 是条件，data 是数据。<br><br>'
                       '门右侧有两个输出：<br>'
                       '· <b>OUT</b> → 条件是否成立（true / false）<br>'
                       '· <b>data</b> → 原样透传的数据<br><br>'
                       '下游想「只在条件成立时执行」→ 从 <b>OUT</b> 接；只是要数据 → 从 <b>data</b> 接。'),
                 anchor='right'),

        TourStep(key='t08-modes',
                 target=lambda: getattr(dlg, 'btn_add_switch', None),
                 title='三种门：工具栏「🔀 开关」',
                 body=('· <b>与门 AND</b>：in1 且 in2 都为 true 才放行<br>'
                       '· <b>非门 NOT</b>：in1 为 false 时放行<br>'
                       '· <b>异或门 XOR</b>：一真一假才放行<br><br>'
                       '输入只认字符串 <code>true</code> / <code>false</code>；'
                       '缺值 / 空值 → 门会<b>等</b>，不会拿旧值乱跑。'),
                 anchor='below'),
    ]


# ---------------- 第 10 章：Alpha 工业线 ----------------

def _steps_09(dlg) -> List[TourStep]:
    return [
        TourStep(key='t09-node',
                 target=lambda: getattr(dlg, 'view', None),
                 title='第 10 章 · 端口节点（Modbus 示例）',
                 body=('工业协议不用 HTTP，用的是<b>端口节点</b>。<br>'
                       '画布上已放入一个 <b>Modbus TCP</b> 端口节点（示例）。<br><br>'
                       '双击它（或从端口工具里新建）可以配置：协议、监听地址、从站号、'
                       '功能码/寄存器、槽位表（PROFINET）或 ws 路径（WebSocket）。'),
                 anchor='right'),

        TourStep(key='t09-console',
                 target=lambda: getattr(dlg, 'btn_port_console', None),
                 title='🖥 端口工具：统一管理所有端口',
                 body=('点 <b>🖥 端口工具</b> 打开端口查看器：<br>'
                       '· 列出已有端口（协议 / 监听地址 / 从站号）<br>'
                       '· 新建、编辑、删除<br>'
                       '· 起动/停止某个端口，并实时看它收发的帧'),
                 anchor='below'),

        TourStep(key='t09-heartbeat',
                 target=lambda: getattr(dlg, 'btn_run', None),
                 title='消息池与心跳',
                 body=('端口收到的帧会进<b>消息池</b>（环形缓冲，下游按序取）；<br>'
                       '<b>心跳同步</b>可暂停 / 单次放行 / 恢复，用来模拟设备在线状态。<br><br>'
                       '试试点 <b>▶ 执行</b>：日志里会打印端口的启停与帧收发情况。'),
                 anchor='below'),
    ]


# ---------------- 第 11 章：图纸压缩包 ----------------

def _steps_11(dlg) -> List[TourStep]:
    return [
        TourStep(key='t11-why',
                 target=lambda: getattr(dlg, 'view', None),
                 title='第 11 章 · 把图纸连 json 一起打包发给别人',
                 body=('一张图纸可以导出成一个 <b>.zip 压缩包</b>：<br>'
                       '· <code>&lt;图纸名&gt;.wbt</code> —— 图纸本体<br>'
                       '· <code>portpanel_bundle.json</code> —— 清单（格式/版本/图纸名/时间）<br><br>'
                       '导入压缩包时会先<b>校验内容结构</b>，夹带可执行文件直接拒收。'),
                 anchor='right'),

        TourStep(key='t11-export',
                 target=lambda: getattr(dlg, 'flow_list', None),
                 title='导出：右键图纸 → 「📦 导出压缩包…」',
                 body=('在左侧「📁 已保存流程图」里 <b>右键</b> 任意一张图纸 → '
                       '选 <b>「📦 导出压缩包…」</b> → 选位置保存成 .zip。<br><br>'
                       '不用去文件夹里翻 .wbt —— 右键哪张就导哪张。'),
                 anchor='right'),

        TourStep(key='t11-import',
                 target=lambda: getattr(dlg, 'btn_import_drawing', None),
                 title='导入：点「⇪ 导入图纸」选 .wbt 或 .zip',
                 body=('点 <b>⇪ 导入图纸</b>，文件选择框可以选 <code>*.wbt</code> 或 <code>*.zip</code>。<br><br>'
                       '选 zip 时会先校验：只允许 <code>.wbt</code> / <code>.json</code>，'
                       '出现 .exe/.bat/.ps1 等 → 整包拒绝并说明原因；'
                       '也拒绝 .. 路径、符号链接、超大文件。'),
                 anchor='below'),

        TourStep(key='t11-drop',
                 target=lambda: getattr(dlg, 'view', None),
                 title='也可以把 zip 直接拖进画布',
                 body=('从资源管理器把 <b>.zip 拖到画布上松手</b>，和在「导入图纸」里选它效果一样：<br>'
                       '· 通过校验 → 导入，图纸进「已保存流程图」<br>'
                       '· 不通过 → 弹「压缩包校验失败」，什么都不写盘<br><br>'
                       '你自己试：右键任意图纸导出 zip → 再拖回来导入。'),
                 anchor='right'),
    ]
