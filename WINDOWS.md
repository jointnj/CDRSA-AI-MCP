# Windows 一键安装助手 · v1.2.0

[下载 Windows x64 安装程序](https://github.com/jointnj/CDRSA-AI-MCP/releases/download/v1.2.0/CDRSA-AI-Setup.exe) · [校验值与版本记录](https://github.com/jointnj/CDRSA-AI-MCP/releases/tag/v1.2.0)

## 三步接入

1. 安装 CH347F 驱动，只接控制板，先隔离实际盘端负载。关闭正在使用板卡的客户端前，确认允许释放控制线。双击 CDRSA-AI-Setup.exe。程序已内置服务，无需安装 Python、Node 或管理员权限。发布文件未签名，请核对 SHA-256 及来源。
2. 确认控制板。驱动必须报告同一序列号的一对 SERIAL-A、SERIAL-B，VID/PID 为 1A86/55DE。UART0 使用 A 口，UART1 使用 B 口。多板必须选择一块。默认两个 UART 工具。若需要全部七项，确认接线后勾选“启用电源和 ROM 短接控制”。该操作将选定板卡绑定到所安装的服务。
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
| 豆包桌面版 | 识别安装痕迹，导出本地连接器，不直接写客户端内部数据 |

### 豆包

勾选豆包后自动生成并打开本地连接器目录和服务目录。若该版本支持导入本地 stdio 配置，请选择生成的 mcp.json。若可选择可执行文件，直接选 CDRSA-AI.exe，参数留空。若已知该版本使用的真实 mcpServers 配置文件，可用“指定 MCP 文件”合并。

[豆包开放平台](https://open.doubao.com/document) 的插件文档描述的是远程 MCP。仅有 URL 或云端插件入口的版本不能启动本地服务。程序不架设公网转发，也不会把文件生成视为豆包已经接入。导入后的条目需在豆包中自行移除。

## 更新、移除与隐私

- 文件存于当前用户 %LOCALAPPDATA%/CDRSA-AI 下。板卡序列号只写入该目录的 board.json；智能体配置只引用本地 EXE 路径。重插后启动服务会重新寻找相同板卡。不要公开 board.json 或客户端配置备份。
- 若已有不同的同名项，默认停止。选择“允许备份后替换”会整体替换该服务条目，原有自定义权限等也会随之替换。先核实其他客户端未保持供电。更换板卡或切换控制权限后请重新安装所需条目。
- 配置需使用严格 JSON 或有效 TOML。先在内存规划整批修改，写入前在原文件旁保存 .cdrsa-时间戳.bak，发生异常尝试回滚。备份可能含其他服务的隐私信息。脚本不合并带注释的 JSON 或重复键。
- 断开任务后勾选客户端并点“移除配置”。仅移除指向本安装器目录的服务项，保留共享程序与备份。恢复旧配置可在客户端退出后对照备份。确认所有客户端均已解绑再手动清理安装目录。
- 控制输出会真实影响电源与短接。打开串口、退出客户端、USB 掉线都可能改变电平。返回值不代表实测电压。软件未提供多进程互锁，请勿并发控制。

## 从源码构建

在完整安装 Python 3.11 x64（含 Tcl/Tk）的 Windows 主机执行。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-win.txt
.\.venv\Scripts\python.exe -B -m unittest -v
.\build_windows.ps1
```

输出为 dist/CDRSA-AI-Setup.exe。命令行参数 --check 只初始化隐藏界面、枚举客户端与板卡并检查服务载荷，不写客户配置。自动测试覆盖临时配置与模拟设备，客户端版本适配仍需在相应软件中验收。
