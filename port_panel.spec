# -*- mode: python ; coding: utf-8 -*-
# ---------------------------------------------------------------------------
# 端口画板（PortPanel）· PyInstaller 打包配置
# Copyright (C) 2026 zccored  ·  AGPL-3.0-only（见 LICENSE）
#
# 用法（在项目根目录执行）：
#     python -m PyInstaller --noconfirm --clean port_panel.spec
# 产物：
#     dist_panel/端口画板/端口画板.exe      ← 双击即用（onedir，整目录一起分发/压缩）
#
# 设计取舍：
#   * **onedir 而不是 onefile**：onefile 每次启动都要把 ~200MB 解到临时目录，
#     首启 10 秒起步；而且 PySide6 的插件目录在 onefile 下容易踩坑。onedir 启动快、
#     可增量替换、也方便 image-search 的「切换启动」按路径找到 exe。
#   * **排除用不到的 Qt 模块**：PySide6 装了几十个模块，端口画板只用到
#     Core/Gui/Widgets/Svg/SvgWidgets/Network 这几个；不排的话包会大三四百 MB。
#   * `data/` 一起打进去：`data/node_svg/*.svg` 是悬停提示框的模板（缺了就只剩空白框）。
# ---------------------------------------------------------------------------
import os

ROOT = os.path.dirname(os.path.abspath(SPEC))

# ---- 只打**纯资源**：SVG 模板 ----
#
# ⚠ 明确**不打包任何用户数据**。「图纸 / API 入口内容 / 敏感信息一律不分发」是硬要求：
#
#   · data/webtree/*.wbt     图纸。里面既有 API 入口（api_ref）又有原样存盘的请求头
#                            （真实 Cookie / session），是最敏感的一类；
#   · data/api_config.json   真实图源配置（加密），本来就不能带；
#   · data/manifest/         下载清单 —— 含**用户本机的存储路径、内容标题、文件哈希**；
#   · data/webAPI/           抓取到的名录等（本项目里那份是 8 万多行创分组表）；
#   · data/fonts/…           ⚠ 2026-10-22 起**不再随包**：DIN1451 那只商业字体
#                            name 表里没有版权/许可字段，无再分发授权，且本仓库代码零引用。
#                            它只留在宿主本机的 data/fonts 里。
#
# 曾经踩过的坑：这里原来有一个 `for _extra in ('webAPI', 'manifest')` 的循环，
# 于是**第一次发布的压缩包里真的带上了用户的下载记录与 4.1 MB 创用户名录**。
# 教训：打包清单要**白名单**（只列必须的），不要**黑名单**（排除已知敏感的）——
# 因为 data/ 下面随时会长出新的用户数据目录。下面的写法就是白名单。
datas = []
for _sub in ('node_svg',):
    _p = os.path.join(ROOT, 'data', _sub)
    if os.path.isdir(_p):
        datas.append((_p, os.path.join('data', _sub)))

# 兜底闸门：万一以后有人往上面的白名单里加了用户数据目录，这里直接把构建**挡下来**，
# 而不是等它悄悄进了发布包才发现。
#
# 2026-10-22 加固：不再只看 datas 的**目录名** —— 递归扫一遍要打进包的每个文件，
# 图纸(.wbt) / 分享入口(.apientry.json) / 明文备份 / 私钥 一律挡下。
# 原因：白名单里只要混进一个 `data/webtree` 的子目录、或有人往 datas 里塞单个文件，
# 旧写法就看不见 —— 而这几类恰好都**只该留在使用者本机**。
_FORBIDDEN_NAMES = ('webtree', 'manifest', 'webapi', 'api_config.json',
                    'secure_session.json', 'ui_state.json', 'ui_prefs.json',
                    'fonts')          # 2026-10-22：DIN1451 商业字体无再分发授权
_FORBIDDEN_SUFFIXES = ('.wbt', '.apientry.json', '.plain.backup',
                       '.pem', '.key', '.p12', '.pfx')


def _offending_paths(_datas):
    """列出 datas 里**不该分发**的文件（按文件名 / 目录名 / 后缀判定）。"""
    _hits = []
    for _src in _datas:
        _src = str(_src[0])
        if os.path.isfile(_src):
            _files = [_src]
        else:
            _files = [os.path.join(_r, _n)
                      for _r, _ds, _ns in os.walk(_src) for _n in _ns]
        for _f in _files:
            _low = _f.replace('\\', '/').lower()
            _base = os.path.basename(_low)
            if any(_base == _n or ('/' + _n + '/') in _low for _n in _FORBIDDEN_NAMES):
                _hits.append(_f)
            elif _low.endswith(_FORBIDDEN_SUFFIXES):
                _hits.append(_f)
    return _hits


_bad = _offending_paths(datas)
if _bad:
    raise SystemExit(
        "\n❌ 打包被拒绝：datas 里出现了不该分发的文件 %r\n"
        "   图纸(.wbt) / 分享入口(.apientry.json) / 明文备份 / 私钥 一律只留使用者本机，\n"
        "   请把它们从 datas 里拿掉（打包清单必须是白名单）。\n"
        % (_bad,))

hiddenimports = [
    # Qt 侧：SVG 渲染是悬停提示框的命脉，PyInstaller 不会自动追
    'PySide6.QtSvg', 'PySide6.QtSvgWidgets', 'PySide6.QtNetwork',
    'PySide6.QtPrintSupport',
    # 本项目的包内模块（拆包后按全限定名；不少是延迟 import，静态分析追不到）
    'portpanel', 'portpanel.core', 'portpanel.engine', 'portpanel.cli',   # 打包版 CLI：端口画板.exe run 图纸.wbt
    'portpanel.integration.theme', 'portpanel.integration.logger',
    'portpanel.integration.secure_store', 'portpanel.integration.aliyun_client',
    # 本机 UI 偏好（A1 悬停详情总闸）：函数内 import + try/except 包着 ——
    # 漏了不会崩，但偏好读不到也写不进（总闸会静默退回默认开）
    'portpanel.integration.ui_prefs',
    'portpanel.ui.flow_editor', 'portpanel.ui.image_source',
    # 新手引导层：引擎与脚本都是在方法里**延迟 import** 的，显式列出来最稳
    # （否则 PyInstaller 可能追不到，打包版点「🎓 新手引导」会报模块不可用）
    'portpanel.ui.tour_layer', 'portpanel.ui.tour_script_panel',
    'portpanel.ui.tour_script_image_source',
    # 第三方
    'bs4', 'requests', 'cryptography', 'openpyxl', 'websockets', 'aiohttp',
    'oss2', 'curl_cffi',
]

excludes = [
    # 用不到的 Qt 大件（每一项都是几十 MB 起）
    'PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets', 'PySide6.QtWebEngineQuick',
    'PySide6.QtWebView', 'PySide6.QtQuick', 'PySide6.QtQuick3D', 'PySide6.QtQuickWidgets',
    'PySide6.QtQml', 'PySide6.QtQuickControls2', 'PySide6.QtMultimedia',
    'PySide6.QtMultimediaWidgets', 'PySide6.Qt3DCore', 'PySide6.Qt3DRender',
    'PySide6.Qt3DAnimation', 'PySide6.Qt3DExtras', 'PySide6.Qt3DInput',
    'PySide6.Qt3DLogic', 'PySide6.QtCharts', 'PySide6.QtDataVisualization',
    'PySide6.QtGraphs', 'PySide6.QtGraphsWidgets', 'PySide6.QtDesigner',
    'PySide6.QtUiTools', 'PySide6.QtTest', 'PySide6.QtHelp', 'PySide6.QtSql',
    'PySide6.QtPdf', 'PySide6.QtPdfWidgets', 'PySide6.QtBluetooth', 'PySide6.QtNfc',
    'PySide6.QtPositioning', 'PySide6.QtLocation', 'PySide6.QtSensors',
    'PySide6.QtSerialPort', 'PySide6.QtSerialBus', 'PySide6.QtRemoteObjects',
    'PySide6.QtScxml', 'PySide6.QtStateMachine', 'PySide6.QtSpatialAudio',
    'PySide6.QtTextToSpeech', 'PySide6.QtWebSockets', 'PySide6.QtWebChannel',
    'PySide6.QtNetworkAuth', 'PySide6.QtHttpServer', 'PySide6.QtAxContainer',
    'PySide6.QtDBus', 'PySide6.QtOpenGL', 'PySide6.QtOpenGLWidgets',
    # 与本工具无关的重型库
    'tkinter', 'torch', 'torchvision', 'matplotlib', 'scipy', 'pandas',
    'IPython', 'jupyter', 'notebook', 'pytest', 'setuptools',
    'PyQt5', 'PyQt6', 'PySide2',
]

a = Analysis(
    ['port_panel.py'],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='端口画板',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,                 # GUI 程序：不要黑框
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='端口画板',
)
