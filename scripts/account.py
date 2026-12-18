"""Local ZZAI onboarding. Never accept a secret as a command-line argument."""
import getpass
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import warnings
import webbrowser

class UserError(ValueError):
    pass


REFERRAL = "https://0xmomo.com/zzai"
CONSOLE = "https://api.seedance.nz/keys"
VARS = ("ZHENZHEN_API_KEY", "ZZAI_API_KEY")


def folder():
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "santa-gift-video"
    return Path.home() / ".config" / "santa-gift-video"


def protect(data, decrypt=False):
    if os.name != "nt":
        return data
    # Use Windows DPAPI for the current account. The value travels only on stdin.
    import base64
    ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    op = "Unprotect" if decrypt else "Protect"
    cmd = ("$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Security; "
           "$b=[Convert]::FromBase64String([Console]::ReadLine()); "
           "$r=[Security.Cryptography.ProtectedData]::" + op +
           "($b,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser); "
           "[Console]::Write([Convert]::ToBase64String($r))")
    result = subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-Command", cmd],
                            input=base64.b64encode(data) + b"\n", capture_output=True, timeout=20)
    if result.returncode:
        raise UserError("Windows 本地凭据保护失败。请改用环境变量。")
    return base64.b64decode(result.stdout.strip(), validate=True)


def source():
    for var in VARS:
        if os.environ.get(var, "").strip():
            return var
    if (folder() / "credential").is_file():
        return "local"
    return None


def load():
    src = source()
    if not src:
        raise UserError("未配置 ZZAI。请先在自己的终端运行 setup。")
    if src != "local":
        return os.environ[src].strip()
    path = folder() / "credential"
    for p in (folder(), path):
        st = p.lstat()
        if stat.S_ISLNK(st.st_mode) or (os.name != "nt" and
                (st.st_uid != os.getuid() or st.st_mode & 0o077)):
            raise UserError("凭据或目录权限异常。请检查后再运行。")
    return protect(path.read_bytes(), True).decode().strip()


def save(value):
    d = folder()
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    if d.is_symlink() or (os.name != "nt" and d.stat().st_uid != os.getuid()):
        raise UserError("请检查本地配置目录。")
    if os.name != "nt":
        d.chmod(0o700)
    buf = protect(value.encode())
    fd, name = tempfile.mkstemp(dir=d)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(buf)
        os.replace(name, d / "credential")
    finally:
        Path(name).unlink(missing_ok=True)


def visit(url):
    print(url, flush=True)
    try:
        webbrowser.open(url, new=2)
    except webbrowser.Error:
        print("请在你的浏览器打开上面的链接。")


def setup(verify):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise UserError("请本人在交互终端打开向导，不要在聊天窗口输入 Key。")
    print("ZZAI 配置向导 · 不会购买额度或生成素材。")
    if source() in VARS:
        print("已检测到环境变量。先验证当前配置，向导不会覆盖它。")
        verify(load())
        return
    print("1 注册 ZZAI")
    print("2 已注册，打开 API 令牌页   3 已有 Key   回车退出")
    choice = input("请选择 1 / 2 / 3：").strip()
    if choice not in ("1", "2", "3"):
        return
    if choice == "1":
        visit(REFERRAL)
        input("请在浏览器自行注册和登录。完成后按回车打开令牌页。")
    if choice != "3":
        print("选择「API 令牌」→「新建令牌」，起名 santa-video，按需设额度与有效期，创建并复制。")
        visit(CONSOLE)
    print("Key 只在本机输入，验证时仅发送给 ZZAI 官方 API。请勿发给助手。")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        key = getpass.getpass("粘贴 Key（不回显，留空取消）：").strip()
    if not key:
        return
    verify(key)
    print("本地存储位置", folder() / "credential")
    print("Windows 当前账户 DPAPI 保护。" if os.name == "nt" else
          "个人配置目录内的明文文件（目录 700，文件 600）。本账户下的程序可以读取。")
    if input("保存供本 Skill 以后使用？已有本地配置会被替换。[y/N] ").lower() == "y":
        save(key)
        print("已配置。无需重启，不修改系统环境变量。")
    else:
        print("未保存。可改用当前进程环境变量 ZHENZHEN_API_KEY。")
