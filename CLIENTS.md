# Windows 多客户端安装与卸载

本地 stdio 服务需要直接访问 Windows COM 端口。仅支持远程 HTTP 的客户端无法直接使用本包。无需管理员权限。安装前让盘端负载与控制板隔离，使用多个智能体时只启用一个客户端控制同一块板。

## 1. 安装一次

下载 [v1.2.0 源码 ZIP](https://github.com/jointnj/CDRSA-AI-MCP/archive/refs/tags/v1.2.0.zip)，完整解压到固定的可写目录，安装 Python 3.11 和 CH347F 双串口驱动。在该目录打开 PowerShell。

```powershell
.\install.cmd COM7
.\agents.cmd --ports
```

第一条创建独立环境、联网安装依赖并生成配置。双击默认 COM7。第二条枚举 CH347F 的端口和序列号，不打开串口。按板卡标识确认 UART0。如果实际为 COM9，运行 `.\agents.cmd COM9` 重新生成，无需重装依赖。不要公开生成的本机配置。

先在空载状态核实接线。默认只提供 UART 两个工具。要启用控制，请按 [README 的白名单步骤](README.md#Windows-快速安装) 在本地登记板卡。输出控制真实生效，客户端退出可能导致断电。不要为硬件工具开启自动批准。

## 2. 任选一个客户端

文件位置均相对于安装目录。所有配置都使用绝对路径。JSON 已有其他服务时仅合并表中对应键下的 CDRSA-AI 项。不要覆盖整个原文件。

| 客户端与官方参考 | 生成的文件 | 使用方法 |
| --- | --- | --- |
| [TRAE](https://docs.trae.cn/ide_add-mcp-servers) | `configs/trae.json` | MCP Servers 中手动添加。原有 `trae-mcp.json` 仍可用 |
| [Codex CLI / IDE](https://developers.openai.com/codex/mcp/) | `configs/codex.toml` 或 `configs/codex.txt` | 将 TOML 段加入用户 config.toml，或复制 txt 内的 PowerShell 命令执行，二选一 |
| [Claude Code](https://code.claude.com/docs/en/mcp) | `configs/claude-code.txt` | 在 PowerShell 中复制执行文件内的用户级注册命令，用 `claude mcp list` 查看 |
| [Claude Desktop](https://github.com/modelcontextprotocol/docs/blob/main/quickstart/user.mdx) | `configs/claude-desktop.json` | Settings → Developer → Edit Config，合并到 claude_desktop_config.json 的 mcpServers |
| [Cursor](https://cursor.com/docs/context/mcp) | `configs/cursor.json` | 合并到 .cursor/mcp.json 的 mcpServers |
| [VS Code / GitHub Copilot](https://code.visualstudio.com/docs/agents/reference/mcp-configuration) | `configs/vscode.json` | 使用 MCP 用户配置或 .vscode/mcp.json 的 servers，类型 stdio |
| [Cline](https://docs.cline.bot/mcp/mcp-overview) | `configs/cline.json` | 在扩展的 MCP 设置内打开配置文件，合并 mcpServers |
| [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/) | `configs/gemini.json` | 合并到 .gemini/settings.json 的 mcpServers |
| [OpenCode](https://opencode.ai/docs/mcp-servers) | `configs/opencode.json` | 合并到 opencode.json 的 mcp，类型 local，command 是数组 |

已有 v1.0 配置时，先确认旧服务没有保持供电任务。请先移除旧条目或手动更新其启动路径，避免重复启动。移动安装目录后重新安装并更新客户端。更新配置后按客户端提示重新连接。

## 3. 可选的 JSON 自动合并

命令在安装目录执行。以下以当前 Windows 用户的 Cursor 为例。第一行只预览，第二行实际合并，第三行用于以后卸载。请逐行选择执行。

```powershell
.\agents.cmd --client cursor --file "$HOME\.cursor\mcp.json"
.\agents.cmd --client cursor --file "$HOME\.cursor\mcp.json" --apply
.\agents.cmd --client cursor --file "$HOME\.cursor\mcp.json" --remove --apply
```

其他示例仅预览。请将路径换成客户端实际使用的文件。确认后在末尾追加 `--apply`。

```powershell
.\agents.cmd --client claude-desktop --file "$env:APPDATA\Claude\claude_desktop_config.json"
.\agents.cmd --client gemini --file "$HOME\.gemini\settings.json"
.\agents.cmd --client vscode --file "$HOME\my-project\.vscode\mcp.json"
.\agents.cmd --client opencode --file "$HOME\.config\opencode\opencode.json"
```

脚本可选 trae、cursor、claude-desktop、cline、gemini、vscode、opencode。仅处理严格 JSON。遇到注释、尾逗号、重复键、不同格式或同名不同配置时停止，请手动合并。写入会重新排版，并在原文件旁保留带时间戳的 .bak。备份可能含其他服务的敏感配置，请勿上传。删除仅匹配同一路径、端口和参数的条目。换端口前请先卸载旧条目。

## 4. 验证与移除

```powershell
.\.venv\Scripts\python.exe -B -m unittest -v test_configure test_offline
```

测试只用临时文件与模拟设备。实际接入后先检查工具列表，未登记应为 2 项，登记后应为 7 项。若没有工具，核实 UART0、同板 UART1、驱动及绝对路径。不要用开关电源测试安装结果。

仅在允许释放控制线时移除服务。Codex 使用 `codex mcp remove CDRSA-AI`，Claude Code 使用 `claude mcp remove --scope user CDRSA-AI`。其余客户端删除相应 JSON 的 CDRSA-AI 一项即可。保留其他服务。
