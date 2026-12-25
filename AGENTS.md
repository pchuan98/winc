# Winc 二开指南

## 协作

- 保留用户改动。检查、构建和测试可直接执行。提交、推送、发布按当次要求分别执行。用户说自行打包时留给用户操作。
- 自动化用 Python，入口放在根目录 `justfile`，只增加用户要求的命令。不写 PowerShell 脚本。
- 个人配置、历史、壁纸、会话和凭据不提交、不打包。构建缓存和产物不提交。

## 开发与验证

- 在根目录用 `just` 查看命令。功能做好后用 **`just run`** 启动开发版给用户查看，沿用本地 `.winc-conf/`，保持正式版配置不变。Rust 界面改动需重新编译启动。
- 按改动范围验证，说明实际完成的检查、编译、测试和界面验证。启动成功不代表交互已验证。
- 宿主回归在构建副本运行 `cargo test --locked -p winc-app -p winc-editor --lib --no-fail-fast`。根目录运行 `python -B tests/dotnet-explorer/test_protocol.py` 检查 .NET 插件协议。

## 宿主补丁

- 保持上游子模块 `winc/` 干净。按[补丁手册](patches/README.md)定位 `.build/winc-<key>/` 并导出修改。构建基于父仓库索引中的 `:winc`，更换副本前先导出改动。
- 每个功能或修复单独维护。已有功能更新原补丁，只导出该步差异。新增补丁按序命名为 `patches/NN-description.patch`，同步更新索引。
- 更新上游时先在独立副本对 `origin/dev` 重放补丁，适配后暂存子模块指针。验证完整补丁序列可应用，且 `git -C winc status --porcelain` 为空。

## 插件

- 项目解析、专用命令和默认布局放在 `plugins/<id>/`，目录名与 `plugin.json` 的 `id` 一致。通用布局、输入、渲染、进程和权限由宿主负责。
- 参考[插件协议](SKILLs.md)和[悬浮交互](FLOATING.md)，以应用补丁后的源码为准。JSON-RPC 标准输出只写协议消息，诊断写标准错误。
- Ctrl+B 仅在匹配的 .NET 工作区打开项目树，其他情况保留原快捷键。Ctrl+J 切换悬浮终端组，隐藏保留会话，Esc 交给终端。文件标签不得占用悬浮终端。

## Windows 打包

- `just pack [版本号]` 生成 Windows x64 包 `dist/windows/winc.siph/`。默认取上游 `VERSION`，指定版本仅影响本次 Siph 包。试装用临时 `SIPH_HOME`。
- 保留 `bin/winc.cmd`、`runtime = "cmd"`、`--launcher` 和全部参数，确保 `winc .` 可脱离控制台。将 `winc.exe`、`winc-pty.exe`、`conpty.dll` 和 `OpenConsole.exe` 同目录分发。
- 自动收集 `plugins/*/plugin.json` 并将摘要编入宿主，清单变化需重编。内置插件默认开启，尊重用户手动关闭。同 ID 优先开发版，再选最高兼容版本，同版本优先内置版。`just pack-plugins` 单独生成插件 ZIP。
