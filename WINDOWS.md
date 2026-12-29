# Windows 一键安装助手 · v1.3.0

[下载 Windows x64 安装程序](https://github.com/jointnj/CDRSA-AI-MCP/releases/latest/download/CDRSA-AI-Setup.exe) · [校验值与版本记录](https://github.com/jointnj/CDRSA-AI-MCP/releases/latest)

## 三步接入

1. 安装 CH347F 驱动，只接控制板，先隔离实际盘端负载。关闭正在使用板卡的客户端前，确认允许释放控制线。双击 CDRSA-AI-Setup.exe。程序已内置服务，无需安装 Python、Node 或管理员权限。发布文件未签名，请核对 SHA-256 及来源。
2. 确认控制板。驱动必须报告同一序列号的一对 SERIAL-A、SERIAL-B，VID/PID 为 1A86/55DE。UART0 使用 A 口，UART1 使用 B 口。多板必须选择一块。默认提供连接自检和两个 UART 工具。若需要全部八项，确认接线后勾选“启用电源和 ROM 短接控制”。该操作将选定板卡绑定到所安装的服务。
3. 勾选客户端，可用“查看路径”确认目标，点击“安装到所选客户端”后确认。重连客户端，查看工具列表。安装器不自动重启客户端，不调用硬件工具。首次使用可按客户端提示确认信任。同一时刻只允许一个客户端实际操作同一块控制板。

## 支持范围

检测依据包括用户配置目录、应用目录和 PATH 中的命令。已检测表示发现安装痕迹，卸载残留也可能出现。未检测时仍可手动勾选。多用户、漫游配置、其他发行渠道及企业策略可能改变实际配置路径。可通过“指定 MCP 文件”选择已有 mcpServers 对象的 JSON 文件。请勿选择与 MCP 无关的文件。

| 客户端 | 默认配置入口 |
| --- | --- |
| TRAE / TRAE CN / TRAE SOLO / TRAE SOLO CN | %APPDATA% 下相应产品的 User/mcp.json |
| [腾讯 WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/MCP-Guide) | ~/.workbuddy/mcp.json，用户级 |
| [通义 Qwen Code](https://qwenlm.github.io/qwen-code-docs/en/developers/tools/mcp-server/) | ~/.qwen/settings.json |
| [Kimi Code CLI](https://moonshotai.github.io/kimi-code/en/customization/mcp) | ~/.kimi/mcp.json |
| Codex | CODEX_HOME 或 ~/.codex 下的 config.toml |
| Claude Desktop / Claude Code | %APPDATA%/Claude/claude_desktop_config.json 或 ~/.claude.json |
| Cursor / Gemini CLI | ~/.cursor/mcp.json 或 ~/.gemini/settings.json |
| VS Code / Cline | VS Code 的 User/mcp.json 或插件的 cline_mcp_settings.json |
| OpenCode | ~/.config/opencode/opencode.json |
| 豆包桌面版 | 本地自检，可选择打开对话并预填摘要 |

### 在 TRAE 或 WorkBuddy 验证实际调用

1. 无需连接控制板。勾选“只安装连接自检工具”，取消电源控制，选择客户端并安装。独立服务 CDRSA-AI-Check 仅提供 cdrsa_health，不会替换 CDRSA-AI。已有其他硬件服务仍会保留。
2. 确保客户端已登录，按需重连 MCP，在新任务发送“仅调用 CDRSA-AI-Check 的 cdrsa_health 一次，只返回 receipt，不执行其他工具”。
3. 在安装器点“调用回执”，核对最新时间及 12 位十六进制回执。客户端显示已连接只证明握手成功。若登录失效，先在客户端重新登录。移除时保持勾选自检模式。
4. 每次自检在程序旁的 health.jsonl 追加 UTC 时间、版本、客户端自报名称、随机回执和该次调用的硬件命令数。回执用于核对本次调用，不能认证客户端身份。退出相关程序后可自行删除日志。

### WorkBuddy 显示已连接但搜索不到工具

WorkBuddy 5.5.3 中依次点击「专家·技能·连接器」→「连接器」→ 右上角「自定义连接器」，打开「MCP 服务管理」。在「我的 MCP」下找到 CDRSA-AI-Check。若显示灰点和「首次连接此 MCP 服务需要您的信任确认」，请先核对配置。仅自检时核对服务名 CDRSA-AI-Check、当前用户 CDRSA-AI 安装目录下的 check- 开头子目录、程序 CDRSA-AI.exe 和唯一参数 --check-only。确认来源后由本人按客户端提示信任此项，再新建任务。安装器不会修改 WorkBuddy 信任设置。

WorkBuddy 的自检入口使用独立轻量程序，只声明 cdrsa_health，不包含串口控制。现有普通服务与自检服务的信任状态分别管理。升级后路径变化时请重新核对。若日志先有 doConnect OK，随后出现 skipping untrusted server 和 serverManager.delete，表示服务已被移出任务，重复发送提示词无法恢复。若仅有超时或登录错误，不应据此推断信任状态。

### 豆包

单独勾选豆包，点击安装。安装器部署本机助手，启动一次隔离的 stdio 会话，检查工具列表并调用 cdrsa_health。无需连接板卡或粘贴 JSON。回执显示 CDRSA-local-check，证明本机服务可运行。

普通豆包请点“复制并打开豆包网页版”，在输入框按 Ctrl+V。网页地址不含回执。也可只复制摘要，在现有客户端粘贴。实测普通桌面版会把对话链接转成无效的 chrome://flow 地址，因此默认走网页。豆包工作版注册 doubaowork 协议后，可尝试[预填新对话](https://open.doubao.com/document/plugin-docs-center/build/mcp-server-development/plugin-development-spec/doubao-deep-link-and-direct-navigation)，此路径尚未实机验证。摘要包含版本、随机回执、硬件命令数和固定说明。发送前请自行核对。助手自检不能证明豆包已注册或直接调用 MCP。

[豆包开放平台插件](https://open.doubao.com/apps-plugin/docs/release/package-and-submit)采用远程服务。本程序不公开串口或电源接口，不创建远程服务，不写入豆包内部配置。退出自检后可手动移除 %LOCALAPPDATA%/CDRSA-AI/Doubao 下的辅助程序。

## 更新、移除与隐私

- 文件存于当前用户 %LOCALAPPDATA%/CDRSA-AI 下。板卡序列号只写入该目录的 board.json；智能体配置只引用本地 EXE 路径。重插后启动服务会重新寻找相同板卡。不要公开 board.json 或客户端配置备份。
- 若已有不同的同名项，默认停止。选择“允许备份后替换”会整体替换该服务条目，原有自定义权限等也会随之替换。先核实其他客户端未保持供电。更换板卡或切换控制权限后请重新安装所需条目。
- 配置需使用严格 JSON 或有效 TOML。先在内存规划整批修改，写入前在原文件旁保存 .cdrsa-时间戳.bak，发生异常尝试回滚。备份可能含其他服务的隐私信息。脚本不合并带注释的 JSON 或重复键。
- 断开任务后勾选客户端并点“移除配置”。仅移除指向本安装器目录的服务项，保留共享程序与备份。恢复旧配置可在客户端退出后对照备份。确认所有客户端均已解绑再手动清理安装目录。
- 控制输出会真实影响电源与短接。打开串口、退出客户端、USB 掉线都可能改变电平。返回值不代表实测电压。软件未提供多进程互锁，请勿并发控制。

## Windows 自检实测

v1.3.0 已在 WorkBuddy 5.5.3 和 TRAE CN 中通过聊天调用验证。WorkBuddy 首次信任后新建任务，发送“仅调用一次 CDRSA-AI-Check 的 cdrsa_health，返回 receipt 和 hardware_commands”。将回复中的 receipt 与安装目录对应自检子目录的 health.jsonl 最新一条记录核对。两者一致且 hardware_commands 为 0，表示本次 MCP 自检成功。该结果不验证串口、电源或短接控制。豆包网页版只接收本地自检摘要。

## 从源码构建

在完整安装 Python 3.11 x64（含 Tcl/Tk）的 Windows 主机执行。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-win.txt
.\.venv\Scripts\python.exe -B -m unittest -v
.\build_windows.ps1
```

输出为 dist/CDRSA-AI-Setup.exe。命令行参数 --check 只初始化隐藏界面、枚举客户端与板卡并检查服务载荷，不写客户配置。自动测试覆盖临时配置与模拟设备，客户端版本适配仍需在相应软件中验收。
