# 画板 CLI —— 交接文档（给接手的 Agent / 自动化脚本）

> 状态：**可用**（`main@d24b450` 起 `run` 为真正的 headless 整图执行）
> 面向：要**不开 GUI** 就把一张 `.wbt` 图纸跑起来的人/脚本/Agent。
> 相关代码：`portpanel/cli.py`（入口），`portpanel/ui/flow_editor.py`（引擎），
> `tools/run_drawing_service.py`（常驻/定时版，见 §8）。

---

## 1. 一句话用法

在项目根目录（`F:\备份_20261013\D_code\PortPanel`）下：

```bash
python -m portpanel.cli run 图纸.wbt
```

- 自动把 `QT_QPA_PLATFORM=offscreen`（**不弹任何窗口**）；
- 阻塞直到整张图纸执行完（自然结束 或 `--max-seconds` 到点取消）；
- 最后在 stdout 打**一行 JSON 摘要**；
- 退出码见 §5。

常用自动化调用：

```bash
python -m portpanel.cli run 图纸.wbt --max-seconds 1800 --out run.json --log run.log
python -m portpanel.cli run 图纸.wbt --verbose          # 日志同时打到 stderr
```

> 图纸路径可以是绝对路径，也可以相对当前目录。
> 推荐在项目目录里跑；不在项目目录时用 `python portpanel/cli.py run ...`（脚本顶部已加
> `sys.path.insert(ROOT)`，但 `--log/--out` 的相对路径仍相对你的 cwd）。

---

## 1.1 打包版（端口画板.exe）同样能当 CLI 用

打包后的 `端口画板.exe`（`W:\ImageSearchPackage\画板\端口画板.exe`）：

- **不带参数** 双击/运行 → 正常打开 GUI（行为不变）；
- **带参数** → 走 CLI（headless，不弹窗），参数与 `python -m portpanel.cli` 完全一样：

```bat
端口画板.exe run 图纸.wbt --max-seconds 600 --out run.json --log run.log
端口画板.exe nodes 图纸.wbt --json
端口画板.exe exec 图纸.wbt --match /api/items
```

说明：exe 是窗口子系统（本来没有控制台），`port_panel.py::_run_cli` 会用
`AttachConsole(-1)` 接管父进程（cmd/PowerShell）的控制台，所以 JSON 摘要能正常打到
stdout；从「资源管理器双击带参数」不会显示文字（没人给控制台），自动化请从 cmd /
subprocess 调用。注意：打包版 stdout 里可能混有 Qt offscreen 的
 之类提示行，**解析摘要请取最后一行 JSON**。图纸/配置在 `<包目录>\_internal\data\`（`webtree\*.wbt`、`api_config.json` 等）。

---

## 2. 运行环境（必须知道）

| 项 | 值 |
|---|---|
| 解释器 | `C:/Users/zc_cored/AppData/Local/Programs/Python/Python312/python.exe`（Python 3.12 + PySide6 6.9.1） |
| 工作目录 | `F:\备份_20261013\D_code\PortPanel`（有 `portpanel/` 包和 `data/`） |
| GUI 平台变量 | CLI 自己设 `QT_QPA_PLATFORM=offscreen`，调用方不用设 |
| 外网 | 必须走系统代理 `http://127.0.0.1:7890`（`requests` 一般自动继承环境变量；不走会 TLS 失败/超时） |
| 隐私 | `*.wbt` 图纸、`data/api_config.json`、`data/secrets.local.json`、`*.local.json` **绝不入库**；日志只打长度、不打明文 Cookie |

成功加载图纸需要 `data/api_config.json`（图源配置）等**本机数据**存在；CLI 和 GUI 读同一份。
缺了不会崩，只是相应接口节点拿不到配置。

---

## 3. 入口

```python
# 代码内调用（不用起子进程）
from portpanel.cli import main
rc = main(['run', '图纸.wbt', '--max-seconds', '600'])   # 返回退出码

# 命令行
python -m portpanel.cli <子命令> ...
python portpanel/cli.py <子命令> ...      # 等价（已 insert ROOT）
```

`main(argv)` 返回 int 退出码；`python -m portpanel.cli` 把它当 `SystemExit` 码。

---

## 4. 子命令参考

### 4.1 `run` —— headless 跑整张图纸

```
python -m portpanel.cli run <drawing.wbt> [--max-seconds N] [--out FILE] [--log FILE] [--verbose]
```

| 参数 | 说明 |
|---|---|
| `drawing` | `.wbt` 图纸路径（必须） |
| `--max-seconds N` | `0`（默认）= 跑到自然结束；`>0` = 到点把 `dlg._inner_cancel` 置 True 取消，再等 20 秒强制 `os._exit(3)` 兜底 |
| `--out FILE` | 把 JSON 摘要另存到文件（同时仍打印到 stdout） |
| `--log FILE` | 把画板日志（`api_log_text` 收到的全部行）写到文件 |
| `--verbose` | 日志同时打到 stderr（排障用） |

**摘要（stdout 一行 JSON）字段**：

| 字段 | 含义 |
|---|---|
| `ok` | `not error and not cancelled` |
| `drawing` | 文件名 |
| `groups` | 检测到的执行分组 `[[名字, 节点数], ...]`（空 → 直接退出码 2） |
| `seconds` | 从调用 `run_flow()` 到返回的耗时 |
| `requests` | 日志里匹配 `▶ 请求 [..]: METHOD URL` 的条数 |
| `request_failures` | 日志里 `✕ 请求失败` 的条数 |
| `cancelled` | 是否被 `--max-seconds` 取消 |
| `error` | 只在异常时出现（截断 300 字） |
| `log` / `out` | 传了 `--log` / `--out` 才回显 |

**行为细节（要知道的）**：

- 加载：`FlowEditorDialog()._load_flow_from(drawing)`（和 GUI「打开图纸」同一入口）；
- 执行前会用 `_build_group_tree(1, False)` 检查有没有可执行分组，**没有就退出码 2**；
  分组语义：`全局 → main 类 → 触发链上的非 main 类`，`run_flow()` 内部按顺序全部跑；
- 这个 CLI **没有 `--set`**（不会改图纸里的节点/仪表盘参数；要改单节点请用 `exec`）；
- `run_flow()` 是**阻塞**的（内部用 `QApplication.processEvents()` 维持事件循环），
  所以务必放在子进程/线程外单独跑，别在已有 Qt 事件循环的进程里同步调用；
- `run_flow()` 自带重入锁 `_running`：同一 `FlowEditorDialog` 上重复调用会被忽略；
- 取消：`dlg._inner_cancel = True`（流程每轮检查）；`--max-seconds` 通过 `QTimer.singleShot` 触发；
- `request_failures` 只是日志计数，**不代表 `ok=false`**（`ok` 只看有没有抛异常 / 被取消）；
  **自动化要不要把 `request_failures>0` 当失败，由调用方决定**。

### 4.2 `nodes` —— 列出图纸里的节点

```
python -m portpanel.cli nodes <drawing.wbt> [--json]
```

- 文本：`%3d  %-16s %-6s %s [query:n]`（索引 / 类型 / 方法 / 路径或类名 / query 参数个数）；
- `--json` 追加一行 `[{"i":0,"type":"APINode","method":"GET","path":"..."}, ...]`。

### 4.3 `exec` —— 只执行单个 APINode（跳过整图）

```
python -m portpanel.cli exec <drawing.wbt> --match /api/items \
       [--set "page=1;size=20"] [--sign] [--out out.json]
```

| 参数 | 说明 |
|---|---|
| `--match` | 接口路径里的**子串**，找到第一个匹配的 `APINode` |
| `--set` | 覆盖节点 query 参数，`k=v` 用 `;` 或 `,` 分隔 |
| `--sign` | 调 `PORTPANEL_SIGN_URL` 签名服务，把返回的键按同名写回节点参数（`query` 除外） |
| `--out` | 把完整响应 JSON 存文件 |

- stdout 打一行：`{"code":..,"message":..,"count":..,"total":..,"offset":..,"has_more":..}`；
- 退出码：`0` 成功（`code==0`）；`1` 业务失败/返回类型异常；`2` 找不到匹配节点。
- 返回必须是 dict 且 `code==0` 才算成功（B站系风格响应）。

### 4.4 `sign` —— 调签名服务

```
python -m portpanel.cli sign --query "a=1&b=2"
```

需要环境变量 `PORTPANEL_SIGN_URL`（GET 它并带 `?query=...`，返回 JSON）；
没设 → 打印提示并退出码 2。

---

## 5. 退出码总表

| 码 | 含义 |
|---|---|
| 0 | 成功（run：跑完未取消；exec：code==0；nodes/sign：成功） |
| 1 | run：执行抛异常；exec：业务失败/返回类型异常 |
| 2 | 加载失败 / 未检测到可执行分组 / 找不到匹配节点 / 缺 `PORTPANEL_SIGN_URL` |
| 3 | 被 `--max-seconds` 取消后又过了 20s 仍未退出 → 强制 `os._exit(3)` |
| 4 | run 被 `--max-seconds` 取消（正常收尾） |

---

## 6. 自动化接入范式（Python 示例）

```python
import json, subprocess, sys

PY = r"C:/Users/zc_cored/AppData/Local/Programs/Python/Python312/python.exe"
ROOT = r"F:\备份_20261013\D_code\PortPanel"

def run_drawing(wbt_path, max_seconds=1800):
    p = subprocess.run([PY, "-m", "portpanel.cli", "run", wbt_path,
                        "--max-seconds", str(max_seconds),
                        "--out", "last_run.json", "--log", "last_run.log"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    summary = json.loads(p.stdout.strip().splitlines()[-1])   # 最后一行就是摘要
    return p.returncode, summary
```

要点：
- 解析 stdout **最后一行** JSON（前面可能有别的打印）；
- `returncode==0 and summary["ok"]` 才叫成功；
- 子进程 timeout 建议 `max_seconds + 60`（CLI 自己还有 +20s 兜底）；
- 别对同一张图纸同时起两个 `run`（下载类图纸会互相抢文件/清单；串行即可）。

Bash 一行版：

```bash
python -m portpanel.cli run "data/webtree/xxx.wbt" --max-seconds 600 --out run.json | tail -1
```

---

## 7. 常见问题排查

| 现象 | 原因 / 处置 |
|---|---|
| 退出码 2 + `未检测到可执行分组` | 图纸里没有 APINode/步进器/站点解析 等可执行节点，或加载失败 |
| `requests` 很大、`request_failures>0` | 多为外网没走代理 → 确认 `http_proxy=http://127.0.0.1:7890` 可用；demo 图纸用 jsonplaceholder，本机需代理 |
| 报 `QMessageBox`/弹窗卡住 | 不应发生：CLI 在 `_app()` 里把 `QMessageBox.{warning,information,critical}` 置空 |
| 在别处运行报 `ModuleNotFoundError: portpanel` | 用项目目录作 cwd，或 `python <ROOT>/portpanel/cli.py ...` |
| 想跑一会儿就停 | `--max-seconds N`；取消后退出码 4 |
| 需要看画板日志 | `--log run.log`，或 `--verbose` 看 stderr |
| 图纸里 SQL 数据库框设置 | CLI 只读图纸不改它；连不上库时日志里会有 `❌ 失败:...`（见该节点的 `_sql_test` 逻辑） |

**不要做的事**
- 不要在 `run` 期间修改/保存同一 `.wbt`（CLI 不写回图纸，但别的程序可能写）；
- 不要在仓库/提交里带上图纸、`api_config.json`、`secrets.local.json`（隐私）；
- 不要把 `--log` 里的 Cookie/URL 贴到公开地方（可能含敏感 query）。

---

## 8. 相关工具对照（别重复造）

| 工具 | 用途 | 和 CLI 的差别 |
|---|---|---|
| `portpanel/cli.py run` | 一次跑完就把控制权交回（退出码 + JSON） | **自动化首选** |
| `tools/run_drawing_service.py --drawing X.wbt` | 常驻/计划任务版：写心跳 `.private/heartbeat/<name>.json`、把日志落 `.private/service_logs/`、启动时清 24h 前的 `temp/dlpack/*`、`--load-only` 只看分组 | 多了心跳/日志/清理；适合定时任务 |
| `tools/run_drawing_probe.py` | 跑 N 秒自己取消的探针（自测用） | 不是给自动化用的 |
| `tools/run_port_flow.py` | 工业端口节点链路（Modbus/PROFINET 等）专用 runner | 不走整图引擎 |
| `portpanel/cli.py nodes/exec/sign` | 查节点、单接口执行、签名 | 见 §4 |

`tools/run_drawing_service.py` 的关键实现（CLI 的 `run` 与它思路一致）：
`FlowEditorDialog._load_flow_from` → `api_log_text.append` 捕获日志 → `_build_group_tree`
→ `dlg.run_flow()`（阻塞）→ 统计 → JSON。CLI 版没做心跳/文件日志轮转/`dlpack` 清理，
需要那些就用 service 版。

---

## 9. 引擎侧要点（写扩展时别踩）

- `FlowEditorDialog` 需要 `QApplication` 实例（CLI `_app()` 里建 `QApplication.instance() or QApplication(sys.argv)`）；
- `run_flow()` 里会 `api_log_text.clear()` 开头：**CLI 的日志捕获是包了 `append`，清空不影响**（lines 自己累积）；
- 取消标志：`dlg._inner_cancel = True`；停止标志 `_flow_stopped`；运行锁 `_running`；
- 分组：`dlg._build_group_tree(poll_count, global_auto)` 返回 `[(name, [nodes...]), ...]`；
- 画板的 SQL/数据库框等新节点在 headless 下同样工作（仅少了控件绘制）；
- 新图/老图的版本兼容见 `04-wbt-versioning.md`。

---

## 10. 变更记录（CLI 相关）

- **`d24b450`**：`run` 从「只打印提示」升级为真正的 headless 整图执行：
  - 新增 `--max-seconds / --out / --log / --verbose`；
  - 输出 JSON 摘要（ok/drawing/groups/seconds/requests/request_failures/cancelled）；
  - 退出码 0/1/2/3/4；
  - `sys.path.insert(ROOT)`，可 `python portpanel/cli.py` 直接跑；
  - 实测：`run temp/tutorial_demos/演示_firstrun.wbt --max-seconds 20` → 2.0s、requests=1。
- 之前：`nodes / exec / sign` 三个子命令（见 §4.2~4.4）。
