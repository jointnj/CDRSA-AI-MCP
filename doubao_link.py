"""Local diagnostics via the documented Windows chat-page deep link."""
import re
from urllib.parse import urlencode, quote
from health_version import VERSION


def summary(receipt):
    if not isinstance(receipt, str) or not re.fullmatch("[0-9a-f]{12}", receipt):
        raise ValueError("Invalid local receipt")
    return (
        f"CDRSA-AI {VERSION} 安装器已在本机调用 cdrsa_health，"
        f"receipt={receipt}，hardware_commands=0。"
        "请解释此自检结果及其验证范围。豆包仅接收摘要，未直接调用 MCP。"
        "无需执行命令或操作硬件。"
    )


def chat_link(scheme, receipt):
    if scheme not in ("doubao", "doubaowork"):
        raise ValueError("Unsupported app")
    prompt = summary(receipt)
    if scheme == "doubao":
        return "https://www.doubao.com/chat/"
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
