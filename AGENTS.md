# Winc 二开开发手册

本仓库维护 Winc 的功能补丁、自研插件和 Windows 打包流程。上游仓库是 `https://github.com/DEEIX-AI/winc`，以父仓库记录的子模块提交为基准。

## 协作约定

- 默认用中文沟通。代码、代码注释和检索词用英文，本手册用中文。
- 可以直接执行任务所需的检查、构建和测试命令，无需逐次询问。用户指定自行打包或发布时，保留这些步骤给用户。提交、推送和发布按用户当次要求执行。
- 不写 PowerShell 脚本。自动化用 Python，入口集中在根目录 `justfile`。只增加用户要求的命令。
- 保留用户已有改动。区分代码检查、编译通过、自动化测试和实际界面验证，未执行的验证要明确说明。
- 不把个人配置、工作区历史、壁纸、终端会话、凭据或构建产物提交到 Git 或打入分发包。

## 目录与职责

| 路径 | 用途 |
| --- | --- |
| `winc/` | 上游 Git 子模块，保持源码工作区干净 |
| `patches/` | 按功能拆分的 Rust、配置和界面补丁，索引见 [补丁手册](patches/README.md) |
| `plugins/<id>/` | 每个自研插件单独一个目录，以 `plugin.json` 为入口 |
| `scripts/workspace.py` | 从上游锁定提交生成应用补丁后的构建副本 |
| `scripts/run.py` | 启动开发版，使用本地独立配置 |
| `scripts/pack.py`、`scripts/pack_plugins.py` | Windows Siph 打包和独立插件 ZIP 打包 |
| `tests/` | 自研插件测试。宿主回归测试随功能补丁维护 |
| `.build/`、`winc/target/` | 临时源码副本、构建缓存和日志，均不提交 |
| `.winc-conf/` | 开发版个人配置，禁止作为内置插件来源 |
| `dist/` | 本地生成的 Siph 包和插件 ZIP |

## 常用入口

在父仓库根目录操作。Windows 开发环境需要 Git、just、Python、Rust 和 MSVC 工具链。Rust 版本由上游 `rust-toolchain.toml` 指定。打包主程序还需要 Siph。

| 命令 | 行为 |
| --- | --- |
| `just` | 列出命令和说明 |
| `just run` | 构建并运行开发版，使用 `.winc-conf` |
| `just pack` | 构建 Windows x64 Release，默认使用上游 `VERSION` |
| `just pack 0.3.1031` | 仅本次指定 Siph 包版本，也可用 `0.3.1031-rc.1` |
| `just pack-plugins` | 为每个自研插件生成独立 ZIP |

手动版本只写入本次打包的 `siph.toml`。程序内部版本、插件版本、子模块文件和下一次无参数打包的默认值均保持不变。发布前核对包版本，尤其是上游多个提交共用同一版本号时。

开发版和发行版共用 Cargo 缓存，产物分别位于 `winc/target/debug` 和 `winc/target/release`。根目录 `.cargo/config.toml` 关闭开发和测试配置的调试信息及增量编译，以节省磁盘。Rust 界面改动需要重新编译启动。

## 修改宿主和维护补丁

1. 优先判断能否用现有插件接口实现。项目解析、特定命令和插件默认布局放在插件内。宿主负责通用布局、渲染、输入、进程与权限。
2. 一个功能或修复对应一个补丁。修改已有功能时更新原补丁，新功能按顺序新增 `NN-description.patch`，同步更新 `patches/README.md`。不同功能改到同一个文件时也要分开维护。
3. `patched_source()` 读取父仓库 Git 索引中的 `:winc`，按文件名排序应用 `patches/*.patch`。上游提交、补丁名或内容改变时会生成新的 `.build/winc-<key>`。旧副本中的手工修改不会自动迁移。
4. 用以下命令定位当前构建副本。不要直接在 `winc/` 中开发。

   ```sh
   python -c "from scripts.workspace import patched_source; print(patched_source())"
   ```

5. 在构建副本中，现有补丁已经暂存。新增独立功能时先确认未暂存差异只包含本次修改。新增文件用 `git add -N` 让它进入差异。使用 Git 自带的 `--output` 导出，避免终端重定向改变编码。

   ```sh
   git diff --check
   git diff --binary --full-index --no-renames --src-prefix=a/ --dst-prefix=b/ --output=../../patches/14-example.patch
   ```

   示例编号需按当前补丁列表调整。不要把相对 `HEAD` 的整套差异导出成一个补丁。修改旧补丁时，在临时副本中先应用它之前的补丁，记录基线，再应用并修改目标补丁，只导出该步差异，最后重放后续补丁。

6. 更新上游时先记录旧提交，拉取 `origin/dev`，在独立副本里逐个试应用。遇到冲突先检查上游接口变动和已合入的修复，再调整对应补丁。确认兼容后更新子模块指针并在父仓库暂存 `winc`，否则构建仍会使用旧提交。
7. 验证新副本能依次应用完整补丁，且 `git -C winc status --porcelain` 为空。提交父仓库时让子模块指针与适配后的补丁一起进入提交。

## 插件开发

详细协议见 [插件开发指南](SKILLs.md) 和 [悬浮交互约定](FLOATING.md)。旧文档可能描述官方发行版，实际能力以当前锁定提交加补丁后的源码为准。

- 简单命令优先用声明式插件。需要动态原生页面、状态或交互时使用代码插件，通过 Winc 的 JSON-RPC 协议通信。协议进程的标准输出只写协议消息，诊断写标准错误。
- 插件目录名与清单 `id` 保持一致，版本写在各自的 `plugin.json`。声明需要的进程、工作区文件等权限。检查清单与资源时使用二开版 `winc.exe plugin check <插件目录>`。
- `plugins/dotnet-explorer` 是原生树形页面示例，需要 Python 3.12+。匹配本地 .NET 工作区后用 Ctrl+B 打开。单击选中，点箭头或双击项目展开，双击普通文件打开并收起。项目节点目前没有直接编辑项目文件的入口。
- `plugins/terminal-float` 是原生终端示例。Ctrl+J 切换整组终端，`nativeShell` 让首个标签和新增标签使用相同的终端设置。用户可自行启动 Codex，不维护专用 Codex 悬浮插件。
- 开发时可在“设置 → 插件 → 添加插件 → 加载开发插件”选择源码目录，修改后重新加载。已安装 ZIP 是副本，需要重新安装才能更新。

### 悬浮交互

- 在 `contributes.keybindings` 声明 `priority`、`when` 和 `floating`。用 `when.projectFiles` 限制项目类型，未激活时保留原生快捷键。优先级快捷键在终端有焦点时也应响应。
- 宿主支持原生插件页面和终端。样式参考 Ctrl+P，无独立标题栏、最小化或关闭按钮，不提供手动拖动与缩放。每个主窗口一次只显示一个业务悬浮层。
- 再次触发快捷键会隐藏并保留会话。默认 Esc 隐藏，`hide: null` 将 Esc 交给内容。隐藏后恢复原焦点，普通文件标签不得占用悬浮终端。
- 宽高支持百分比或逻辑像素，`maxWidth` 与 `maxHeight` 限制最大尺寸。窗口变化后重新布局，并让页面尺寸回调与实际内容区一致。
- 用户在插件详情“设置”中覆盖尺寸和不透明度，保存到 `keyboard.floating[命令标识]`。不透明度优先使用用户单插件覆盖，其次是清单默认值，最后是 `ui.floatingOpacity`。主窗口背景和壁纸混合分别由 `ui.windowOpacity`、`ui.backgroundOpacity` 控制。

## Windows 打包与发布

- `just pack` 输出 `dist/windows/winc.siph/`。它是完整离线包目录，包含 `manifest.json` 与 `files/`。再次打包成功后替换同一路径的旧包。
- 复用上游 `release/windows/winc.cmd` 作为 `bin/winc.cmd`，Siph 入口设置为 `entry = "bin/winc.cmd"` 和 `runtime = "cmd"`。保留 `--launcher` 与全部命令行参数，让 `winc .` 返回后窗口可独立运行。直接注册 `winc.exe` 时，Siph 硬链接可能使程序在错误目录查找终端组件和内置插件。
- `winc.exe`、`winc-pty.exe`、`conpty.dll`、`OpenConsole.exe` 同目录分发。微软终端组件版本和校验值与上游 `release/windows/conpty.ps1` 核对，由 Python 下载和校验。
- 主程序包自动收集 `plugins/*/plugin.json`，将清单摘要通过 `WINC_BUNDLED_MANIFESTS` 编入宿主。打包时由二开版 CLI 校验插件并解到 `bundled-plugins/<id>/`，无需提前运行 `just pack-plugins`。清单变更后要重新构建宿主。
- 发行版默认开启插件模块及内置插件，保留用户手动关闭的选择。内置权限与普通安装版隔离。同 ID 时开发版优先，其次比较兼容版本，版本相同时优先内置版。不删除用户安装的旧文件。
- 独立插件输出到 `dist/<id>/<id>-<version>.zip`。新增插件无需修改打包列表。删除废弃插件时检查对应源码、文档和旧产物。
- 试装使用临时 `SIPH_HOME`，避免改动用户正在使用的安装。只在用户明确要求发布后执行 `siph publish .\dist\windows\winc.siph`。本地打包、Git 推送和 Siph 发布是三项独立操作。

## 验证要点

按授权和改动范围选择验证。Rust 命令在应用补丁后的构建副本中运行，Python 插件测试在父仓库运行。

- 宿主与编辑器回归用 `cargo test --locked -p winc-app -p winc-editor --lib --no-fail-fast`。
- 真实终端测试需先构建同一版本的 `winc-pty`，将 `WINC_PTY` 临时指向对应程序，再运行 `cargo test --locked -p winc-app --lib floating_live_pty_roundtrip -- --ignored`。验证普通安装时取消该临时覆盖，避免掩盖路径问题。
- .NET 插件用 `python -B tests/dotnet-explorer/test_protocol.py` 检查协议。文件打开问题还需确认编辑器真的出现目标标签，重复打开不会重复建标签，悬浮窗按预期收起。
- 发行包核对入口、平台、版本、插件清单及个人数据排除情况。试装后从含空格的项目目录执行 `winc .`，检查启动控制台退出、窗口继续运行、终端能启动、内置插件能发现且同名用户插件优先。
