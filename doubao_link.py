"""Local diagnostics via the documented Windows chat-page deep link."""
from urllib.parse import urlencode, quote
from health_version import VERSION


def chat_link(scheme):
    if scheme not in ("doubao", "doubaowork"):
        raise ValueError("Unsupported app")
    prompt = (
        "请在本机 Windows 上进行一次 CDRSA-AI 连接自检。仅当你支持本地程序执行且我确认后，"
        "使用 PowerShell 调用以下本地命令，不使用网络，不读其他文件，不执行硬件操作。"
        "只报告实际返回的 receipt 和 hardware_commands，若不能执行请明确说明。\n"
        f'& "$env:LOCALAPPDATA\\CDRSA-AI\\Doubao\\{VERSION}\\CDRSA-AI.exe" --local-health'
    )
    return scheme + "://flow/chat/chat_page?" + urlencode(
        {"open_new_conversation":"1", "input_text":prompt}, quote_via=quote)


def registered_scheme():
    import winreg
    for scheme in ("doubaowork", "doubao"):
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, scheme) as key:
                winreg.QueryValueEx(key, "URL Protocol")
            return scheme
        except OSError:
            continue
    return None
