# CDRSA-AI MCP

Local stdio MCP server for a CH347F dual-UART bench fixture. Supports serial capture, UART exchange, drive power and ROM short control. Windows · Python 3.11 · MIT.

用于 TRAE、Codex 等 MCP 客户端的本地硬件助手。提供两路 UART 和两路控制输出。项目不包含 SSD 固件、Loader、磁盘镜像或客户数据。

## Windows 图形安装程序

[直接下载 CDRSA-AI-Setup.exe](https://github.com/jointnj/CDRSA-AI-MCP/releases/latest/download/CDRSA-AI-Setup.exe) · [安装说明与支持范围](WINDOWS.md)

自动配对 CH347F 双串口。勾选 WorkBuddy、TRAE 国内版、Kimi Code CLI、Qwen Code、Codex 等客户端即可配置。内置服务，无需 Python。可先勾选“只安装连接自检工具”，无需连接硬件。豆包支持本地自检和对话预填，尚未验证原生 MCP 注册。请先断开盘端负载。安装器不改变控制线。

## 命令行安装

[九种客户端安装、配置合并与卸载指南](CLIENTS.md) · [下载稳定版源码 v1.2.0](https://github.com/jointnj/CDRSA-AI-MCP/archive/refs/tags/v1.2.0.zip)

Run `install.cmd COM7` on Windows to generate local stdio profiles in `configs/` for TRAE, Codex, Claude Code, Claude Desktop, Cursor, VS Code / GitHub Copilot, Cline, Gemini CLI and OpenCode. Use only one client per board.

## Windows 快速安装

1. 安装 Python 3.11 和 CH347F 驱动。先断开负载，只接控制板 USB。确认系统能枚举同一块板的两个串口，设备 VID/PID 为 `1A86:55DE`。
2. 下载并解压仓库，在目录中运行 `install.cmd COM7`，把 COM7 换成本机 UART0。双击默认 COM7。安装器联网安装依赖，在 `configs/` 生成各客户端配置，同时保留 `trae-mcp.json`，不会启动硬件控制。
3. 运行下方枚举命令，在本机确认 UART0、UART1 和 USB 序列号。不要仅按端口编号猜测接线。
4. 只用串口可跳过白名单。若要启用控制功能，复制 `hardware.example.json` 为 `hardware.local.json`，将内容写为 JSON 字符串数组，例如 `["YOUR_BOARD_SERIAL"]`。使用本机实际 USB 序列号，保留前导零。不要提交此文件。
5. 其他客户端请按[安装指南](CLIENTS.md)选择对应配置。TRAE 用户在 [TRAE MCP 管理](https://docs.trae.cn/ide_add-mcp-servers) 中手动添加，粘贴生成的 JSON。已有配置时仅合并 `mcpServers` 下的 `CDRSA-AI`。同一块板只交给一个客户端。修改白名单后需在允许释放输出时重启服务。

```powershell
.\.venv\Scripts\python.exe -m serial.tools.list_ports -v
```

其他 stdio 客户端可将命令设为虚拟环境内 Python 的绝对路径，参数依次为 `ch347_io_mcp.py` 的绝对路径、`--port`、UART0 端口名、`--led-test`。默认波特率 115200，可用 `--uart1` 明确指定同板第二个端口。

## 工具

| 工具 | 用途 |
| --- | --- |
| uart_capture | 采集 uart0 或 uart1，返回十六进制和 UTF-8 |
| uart_send | 发送十六进制字节并采集响应 |
| control_output | 对 drive_power、rom_short 或 both 指定开关与可选定时 |
| hold_outputs | 同时打开两路 1 到 300 秒后关闭 |
| outputs_off | 取消定时器并关闭两路 |
| set_power | 控制 IO2 / DTR 电源使能 |
| pulse_relay | IO1 / RTS 短接脉冲，1 到 2000 毫秒 |

未登记的板只注册两个 UART 工具。控制工具会再次核对同一序列号的两个端口。无板或无法匹配双串口时启动失败。

## 接线与状态边界

- `--led-test` 是原程序的必需启动参数，**仍会真实驱动引脚**。DTR/RTS 是控制信号，需配套驱动电路。先用空载指示灯确认极性和通道，再接实际设备。
- 即便只调用 UART，打开串口也可能改变控制线。正常退出会释放已打开端口的输出。客户端重启、掉线或进程异常时不能依赖软件保持电平或按时释放。
- 定时结束执行相反动作。例如定时关电到期会重新开电。返回值为命令状态，无法证明触点或盘端供电状态。请限制客户端自动调用控制工具及 UART 发送。
- 本机白名单用于区分设备。它不提供客户端身份认证。请勿将服务公开到网络。

## 离线自检

运行 `.\.venv\Scripts\python.exe test_offline.py`。测试以模拟双串口完成 MCP 初始化和工具枚举，禁止打开串口，验证未登记和已登记两种模式。硬件时序、电平及触点需另行实测。

[MIT License](LICENSE)
