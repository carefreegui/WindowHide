"""win32.py - Windows API 的 ctypes 封装。

只做"读窗口信息"和"改窗口显示状态"两类事,不向目标程序发任何输入事件。
"""
from __future__ import annotations

import ctypes
import os
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
shell32 = ctypes.windll.shell32
dwmapi = ctypes.windll.dwmapi

# ---------------------------------------------------------------- 常量
GW_OWNER = 4
GWLP_HWNDPARENT = -6
GWL_STYLE = -16
GWL_EXSTYLE = -20
GCLP_HICON = -14
GCLP_HICONSM = -34

WS_VISIBLE = 0x10000000
WS_CAPTION = 0x00C00000
WS_DISABLED = 0x02000000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
WS_EX_NOREDIRECTIONBITMAP = 0x00200000
WS_EX_APPWINDOW = 0x00040000
WS_EX_TOPMOST = 0x00000008

SW_HIDE = 0
SW_SHOWNORMAL = 1
SW_SHOWMINIMIZED = 2
SW_SHOWMAXIMIZED = 3
SW_SHOWNOACTIVATE = 4
SW_SHOW = 5
SW_MINIMIZE = 6
SW_SHOWMINNOACTIVE = 7
SW_SHOWNA = 8
SW_RESTORE = 9
SW_MAX = 11

# SetWindowPos 标志
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
SWP_HIDEWINDOW = 0x0080
SWP_STATECHANGED = 0x8000
# 目标窗口在别的线程时,把这次 SetWindowPos 投递到对方队列就返回,
# 不在这里等它处理。目标无响应时,同步版会一直等下去(实测把整个 UI 冻死)。
SWP_ASYNCWINDOWPOS = 0x4000

MONITOR_DEFAULTTONEAREST = 0x00000002

WM_GETICON = 0x007F
WM_SYSCOMMAND = 0x0112
SC_MINIMIZE = 0xF020
WM_HOTKEY = 0x0312
WM_COPYDATA = 0x004A
WM_QUIT = 0x0012
WM_DESTROY = 0x0002
WM_APP = 0x8000
ICON_SMALL = 0
ICON_BIG = 1
ICON_SMALL2 = 2

HWND_MESSAGE = -3

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_VM_READ = 0x0010
STILL_ACTIVE = 259

ERROR_ACCESS_DENIED = 5

TH32CS_SNAPPROCESS = 0x00000002
MAX_PATH = 260


class PROCESSENTRY32W(ctypes.Structure):
    """toolhelp 进程快照项(64 位布局;本项目只支持 64 位 Windows)。"""
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_ulonglong),   # ULONG_PTR
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("cx", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * MAX_PATH),
    ]


CreateToolhelp32Snapshot = kernel32.CreateToolhelp32Snapshot
CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
CreateToolhelp32Snapshot.restype = wintypes.HANDLE

Process32FirstW = kernel32.Process32FirstW
Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
Process32FirstW.restype = wintypes.BOOL

Process32NextW = kernel32.Process32NextW
Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
Process32NextW.restype = wintypes.BOOL

# ---------------------------------------------------------------- 函数原型
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

EnumWindows = user32.EnumWindows
EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
EnumWindows.restype = wintypes.BOOL

GetWindowTextW = user32.GetWindowTextW
GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
GetWindowTextW.restype = ctypes.c_int

GetClassNameW = user32.GetClassNameW
GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
GetClassNameW.restype = ctypes.c_int

GetWindowThreadProcessId = user32.GetWindowThreadProcessId
GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
GetWindowThreadProcessId.restype = wintypes.DWORD

IsWindowVisible = user32.IsWindowVisible
IsWindowVisible.argtypes = [wintypes.HWND]
IsWindowVisible.restype = wintypes.BOOL

IsWindow = user32.IsWindow
IsWindow.argtypes = [wintypes.HWND]
IsWindow.restype = wintypes.BOOL

IsIconic = user32.IsIconic
IsIconic.argtypes = [wintypes.HWND]
IsIconic.restype = wintypes.BOOL

# Windows 自己的"未响应"判定(任务管理器里那个),比自建超时可靠
IsHungAppWindow = user32.IsHungAppWindow
IsHungAppWindow.argtypes = [wintypes.HWND]
IsHungAppWindow.restype = wintypes.BOOL

GetWindow = user32.GetWindow
GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
GetWindow.restype = wintypes.HWND

GetParent = user32.GetParent
GetParent.argtypes = [wintypes.HWND]
GetParent.restype = wintypes.HWND

GetWindowLongPtrW = getattr(user32, "GetWindowLongPtrW", None) or user32.GetWindowLongW
GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
GetWindowLongPtrW.restype = ctypes.c_ssize_t

GetClassLongPtrW = getattr(user32, "GetClassLongPtrW", None) or user32.GetClassLongW
GetClassLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
GetClassLongPtrW.restype = ctypes.c_ssize_t

DestroyIcon = user32.DestroyIcon
DestroyIcon.argtypes = [wintypes.HICON]
DestroyIcon.restype = wintypes.BOOL

SetWindowLongPtrW = getattr(user32, "SetWindowLongPtrW", None) or user32.SetWindowLongW
SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
SetWindowLongPtrW.restype = ctypes.c_ssize_t

ShowWindow = user32.ShowWindow
ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
ShowWindow.restype = wintypes.BOOL

# 异步版:把显示状态变更投递给目标线程后立刻返回。
# 同步 ShowWindow 跨进程要等目标线程处理完 WM_WINDOWPOSCHANGED,
# 全屏游戏主循环一卡,本工具的 UI 就跟着卡住。
ShowWindowAsync = user32.ShowWindowAsync
ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
ShowWindowAsync.restype = wintypes.BOOL

SetWindowPos = user32.SetWindowPos
SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                         ctypes.c_int, ctypes.c_int, wintypes.UINT]
SetWindowPos.restype = wintypes.BOOL

MonitorFromWindow = user32.MonitorFromWindow
MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
MonitorFromWindow.restype = wintypes.HANDLE

GetMonitorInfoW = user32.GetMonitorInfoW
GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
GetMonitorInfoW.restype = wintypes.BOOL

SetForegroundWindow = user32.SetForegroundWindow
SetForegroundWindow.argtypes = [wintypes.HWND]
SetForegroundWindow.restype = wintypes.BOOL

GetForegroundWindow = user32.GetForegroundWindow
GetForegroundWindow.argtypes = []
GetForegroundWindow.restype = wintypes.HWND

FindWindowW = user32.FindWindowW
FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
FindWindowW.restype = wintypes.HWND

FindWindowExW = user32.FindWindowExW
FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
FindWindowExW.restype = wintypes.HWND

EnumChildWindows = user32.EnumChildWindows
EnumChildWindows.argtypes = [wintypes.HWND, WNDENUMPROC, wintypes.LPARAM]
EnumChildWindows.restype = wintypes.BOOL

SendMessageW = user32.SendMessageW
SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
SendMessageW.restype = wintypes.LPARAM

# 带超时的发送:目标线程无响应时最多等 timeout 毫秒,不会无限期阻塞调用方
SendMessageTimeoutW = user32.SendMessageTimeoutW
SendMessageTimeoutW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    wintypes.UINT, wintypes.UINT, ctypes.POINTER(wintypes.ULONG),
]
SendMessageTimeoutW.restype = wintypes.LPARAM

WM_GETTEXT = 0x000D
SMTO_ABORTIFHUNG = 0x0002
SEND_MSG_TIMEOUT_MS = 100

PostMessageW = user32.PostMessageW
PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
PostMessageW.restype = wintypes.BOOL

RegisterWindowMessageW = user32.RegisterWindowMessageW
RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
RegisterWindowMessageW.restype = wintypes.UINT

RegisterHotKey = user32.RegisterHotKey
RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
RegisterHotKey.restype = wintypes.BOOL

UnregisterHotKey = user32.UnregisterHotKey
UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
UnregisterHotKey.restype = wintypes.BOOL

GetMessageW = user32.GetMessageW
GetMessageW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.UINT]
GetMessageW.restype = wintypes.BOOL

TranslateMessage = user32.TranslateMessage
TranslateMessage.argtypes = [ctypes.c_void_p]
TranslateMessage.restype = wintypes.BOOL

DispatchMessageW = user32.DispatchMessageW
DispatchMessageW.argtypes = [ctypes.c_void_p]
DispatchMessageW.restype = ctypes.c_ssize_t

DefWindowProcW = user32.DefWindowProcW
DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
DefWindowProcW.restype = ctypes.c_ssize_t

RegisterClassW = user32.RegisterClassW
RegisterClassW.argtypes = [ctypes.c_void_p]
RegisterClassW.restype = wintypes.ATOM

UnregisterClassW = user32.UnregisterClassW
UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]
UnregisterClassW.restype = wintypes.BOOL

CreateWindowExW = user32.CreateWindowExW
CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
]
CreateWindowExW.restype = wintypes.HWND

DestroyWindow = user32.DestroyWindow
DestroyWindow.argtypes = [wintypes.HWND]
DestroyWindow.restype = wintypes.BOOL

PostQuitMessage = user32.PostQuitMessage
PostQuitMessage.argtypes = [ctypes.c_int]
PostQuitMessage.restype = None

GetModuleHandleW = kernel32.GetModuleHandleW
GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
GetModuleHandleW.restype = wintypes.HINSTANCE

OpenProcess = kernel32.OpenProcess
OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
OpenProcess.restype = wintypes.HANDLE

CloseHandle = kernel32.CloseHandle
CloseHandle.argtypes = [wintypes.HANDLE]
CloseHandle.restype = wintypes.BOOL

GetExitCodeProcess = kernel32.GetExitCodeProcess
GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
GetExitCodeProcess.restype = wintypes.BOOL

QueryFullProcessImageNameW = kernel32.QueryFullProcessImageNameW
QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
]
QueryFullProcessImageNameW.restype = wintypes.BOOL

GetLastError = kernel32.GetLastError
GetLastError.argtypes = []
GetLastError.restype = wintypes.DWORD


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


GetWindowRect = user32.GetWindowRect
GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
GetWindowRect.restype = wintypes.BOOL


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wintypes.DWORD),
    ]


class WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [
        ("length", wintypes.UINT),
        ("flags", wintypes.UINT),
        ("showCmd", wintypes.UINT),
        ("ptMinPosition", POINT),
        ("ptMaxPosition", POINT),
        ("rcNormalPosition", RECT),
    ]


GetWindowPlacement = user32.GetWindowPlacement
GetWindowPlacement.argtypes = [wintypes.HWND, ctypes.POINTER(WINDOWPLACEMENT)]
GetWindowPlacement.restype = wintypes.BOOL

# SetWindowPlacement 是跨进程"把窗口从最小化拉回来"最可靠的一招:
# 它直接改窗口的显示状态与还原矩形,不依赖目标程序配合处理 WM_SHOWWINDOW。
# (实测永劫无间:ShowWindow(SW_SHOWNORMAL) 发了没反应,走这个能回来)
SetWindowPlacement = user32.SetWindowPlacement
SetWindowPlacement.argtypes = [wintypes.HWND, ctypes.POINTER(WINDOWPLACEMENT)]
SetWindowPlacement.restype = wintypes.BOOL


# ---------------------------------------------------------------- 数据结构
@dataclass(slots=True)
class WindowInfo:
    """一个顶层窗口的快照。"""
    hwnd: int
    pid: int
    title: str
    class_name: str
    visible: bool
    minimized: bool
    ex_style: int
    style: int
    process_name: str = ""
    process_path: str = ""
    rect: tuple[int, int, int, int] = (0, 0, 0, 0)  # left, top, right, bottom
    hung: bool = False        # 线程"未响应"(IsHungAppWindow),界面上要标出来

    @property
    def is_toolwindow(self) -> bool:
        return bool(self.ex_style & WS_EX_TOOLWINDOW)

    @property
    def size(self) -> int:
        l, t, r, b = self.rect
        return max(0, r - l) * max(0, b - t)


# ---------------------------------------------------------------- 基础函数
def get_window_text(hwnd: int) -> str:
    """取窗口标题。

    必须用带超时的 SendMessageTimeoutW 而不是 GetWindowTextW:
    GetWindowTextW 内部向目标窗口所在线程发 WM_GETTEXT,遇到无响应的
    进程会无限期阻塞调用方(曾导致隐藏操作整个卡死)。

    **慢窗口记忆**:不 pump 消息的窗口每问一次都要等满 100ms,而列表
    每 1.5s 全量刷新一轮 —— 实测 3 个这种窗口就让刷新从 31ms 变成
    349ms,点界面像卡住。所以第一次发现"问标题很慢"就把 hwnd 记下来,
    之后 30 秒内直接返回空串、一次 IPC 都不发。
    """
    if is_known_slow(hwnd):
        return ""
    buf = ctypes.create_unicode_buffer(512)
    result = wintypes.ULONG(0)
    started = time.monotonic()
    n = SendMessageTimeoutW(hwnd, WM_GETTEXT, 512,
                            ctypes.cast(buf, ctypes.c_void_p).value,
                            SMTO_ABORTIFHUNG, SEND_MSG_TIMEOUT_MS,
                            ctypes.byref(result))
    cost = time.monotonic() - started
    # 判"慢"只看耗时,不看结果空不空:空标题的窗口是瞬间返回的,
    # 而卡住的窗口必然吃满超时。用耗时判定才不会把空标题误标成无响应。
    if cost >= SLOW_TITLE_SECONDS:
        _mark_slow(hwnd)
        return ""
    _forget_slow(hwnd)
    return buf.value if n > 0 else ""


# ---------------------------------------------------------------- 慢窗口缓存
SLOW_TITLE_SECONDS = 0.04     # 一次取标题超过 40ms 就当"这窗口不值得再问"
SLOW_TITLE_TTL = 30.0         # 记多久;过期后重试一次(它可能已经恢复了)
_slow_until: dict[int, float] = {}
_slow_lock = threading.Lock()


def _mark_slow(hwnd: int) -> None:
    with _slow_lock:
        _slow_until[hwnd] = time.monotonic() + SLOW_TITLE_TTL
        if len(_slow_until) > 512:
            now = time.monotonic()
            for h in [h for h, t in _slow_until.items() if t < now]:
                del _slow_until[h]


def _forget_slow(hwnd: int) -> None:
    with _slow_lock:
        _slow_until.pop(hwnd, None)


def is_known_slow(hwnd: int) -> bool:
    """这个窗口近期是否被记成"问标题要等很久"。"""
    with _slow_lock:
        until = _slow_until.get(hwnd)
        if until is None:
            return False
        if until < time.monotonic():
            del _slow_until[hwnd]
            return False
        return True


def clear_slow_cache() -> None:
    with _slow_lock:
        _slow_until.clear()


def get_class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    n = GetClassNameW(hwnd, buf, 256)
    return buf.value if n > 0 else ""


def get_window_pid(hwnd: int) -> int:
    pid = wintypes.DWORD(0)
    GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return int(pid.value)


# 桌面/任务栏的窗口类名。这些属于 explorer,按进程隐藏会连桌面一起藏掉
# (用户实测踩过一次"点一下连桌面都没了")。列表不显示、隐藏也拦一道。
SHELL_WINDOW_CLASSES = ("Progman", "WorkerW", "Shell_TrayWnd",
                        "Shell_SecondaryTrayWnd")


def is_shell_window(hwnd: int) -> bool:
    """是不是桌面/任务栏这类外壳窗口。"""
    return get_class_name(hwnd) in SHELL_WINDOW_CLASSES


def get_window_styles(hwnd: int) -> tuple[int, int]:
    return GetWindowLongPtrW(hwnd, GWL_STYLE), GetWindowLongPtrW(hwnd, GWL_EXSTYLE)


def is_maximized(hwnd: int) -> bool:
    """窗口是不是**真的**最大化(`IsZoomed`,看 WS_MAXIMIZE 位)。

    不能拿 `GetWindowPlacement().showCmd` 当唯一判据:自绘标题栏 / 伪最大化
    的程序(Chromium 系、部分 Qt 程序)会给出 SW_SHOWNORMAL 却把窗口铺满
    屏幕;反过来,窗口一旦被隐藏,showCmd 又会变成 SW_HIDE。两种都会让
    "恢复"把最大化弄丢。
    """
    if not IsWindow(hwnd):
        return False
    try:
        return bool(user32.IsZoomed(wintypes.HWND(hwnd)))
    except Exception:
        return False


def get_window_placement_cmd(hwnd: int) -> int:
    wp = WINDOWPLACEMENT()
    wp.length = ctypes.sizeof(WINDOWPLACEMENT)
    if not GetWindowPlacement(hwnd, ctypes.byref(wp)):
        return SW_SHOWNORMAL
    cmd = int(wp.showCmd)
    # 隐藏 / 最小化状态下 IsZoomed 一定是 False,别把这些状态改写成最大化
    if cmd in (SW_HIDE, SW_SHOWMINIMIZED, SW_MINIMIZE, SW_SHOWMINNOACTIVE):
        return cmd
    # 可见状态下以 IsZoomed 为准:showCmd 说"普通"但窗口其实占满屏幕的,
    # 记成普通的话恢复时就缩回去了(用户实测"藏一下最大化就没了")
    return SW_SHOWMAXIMIZED if is_maximized(hwnd) else cmd


def get_window_rect(hwnd: int) -> tuple[int, int, int, int]:
    r = RECT()
    # GetWindowRect 用 int 指针即可
    if user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return (r.left, r.top, r.right, r.bottom)
    return (0, 0, 0, 0)


def process_image_path(pid: int) -> str:
    """取进程可执行文件完整路径;失败返回空串。"""
    h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(1024)
        if QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return buf.value
        return ""
    finally:
        CloseHandle(h)


def process_is_alive(pid: int) -> bool:
    h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return False
    try:
        code = wintypes.DWORD(0)
        if GetExitCodeProcess(h, ctypes.byref(code)):
            return code.value == STILL_ACTIVE
        return False
    finally:
        CloseHandle(h)


def process_is_higher_integrity(pid: int) -> bool:
    """目标进程权限是否比本进程高(UIPI 会静默吃掉所有窗口操作)。

    `PROCESS_VM_READ` 是受完整性级别检查的权限:普通权限进程拿管理员权限
    进程的这个权限必然得到 ACCESS_DENIED。

    为什么必须在动手前问这一句(用户实测踩的坑):永劫无间以管理员权限
    运行时,`SetWindowLongPtrW`(加 TOOLWINDOW)、`SetWindowPlacement`
    (拉回窗口)全部静默失败,只有 `ShowWindowAsync(SW_MINIMIZE)` 生效 ——
    结果就是把窗口最小化成"没有任务栏按钮、Alt+Tab 也没有"的状态,
    用户再也点不回来,游戏卡死。宁可不藏,也不能把窗口丢在这个状态里。
    """
    if pid == os.getpid():
        return False
    h = OpenProcess(PROCESS_VM_READ, False, pid)
    if h:
        CloseHandle(h)
        return False
    return GetLastError() == ERROR_ACCESS_DENIED


def process_descendants(pid: int, same_name: bool = False) -> set[int]:
    """返回 pid 的所有子孙进程 id(不含自身)。

    用途:Chromium 系浏览器(Edge/Chrome)的音频不在主进程放,而在
    audio service 子进程放 —— 按主窗口 pid 静音找不到会话,必须把
    整个进程树都算上。快照失败时返回空集合(调用方按单进程处理)。

    **`same_name=True` 只保留映像名与目标相同的子孙**,这是静音时必须用的。
    原因:explorer.exe 是桌面所有程序的父进程(实测一台普通机器上就有 84 个
    子孙,含 19 个 msedge.exe)。按整棵树静音 explorer,等于把桌面上所有
    正在放声音的程序一起掐掉 —— 用户实测"藏一个 D 盘文件夹,浏览器视频
    没声了"。而 Chromium 的多进程模型下**子进程的映像名和主进程一模一样**
    (都是 msedge.exe / chrome.exe),所以"同名"既够用又不会误伤。
    """
    snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap in (0, -1) or snap == wintypes.HANDLE(-1).value:
        return set()
    children: dict[int, list[int]] = {}
    names: dict[int, str] = {}
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            child = int(entry.th32ProcessID)
            children.setdefault(int(entry.th32ParentProcessID), []).append(child)
            names[child] = str(entry.szExeFile).lower()
            ok = Process32NextW(snap, ctypes.byref(entry))
    finally:
        CloseHandle(snap)

    target = names.get(pid, "")
    out: set[int] = set()
    seen: set[int] = set()
    queue = list(children.get(pid, ()))
    while queue:
        cur = queue.pop()
        if cur == pid or cur in seen:
            continue
        seen.add(cur)
        # 不同名的仍然继续往下走(可能有同名孙进程),只是不计入结果
        if not same_name or not target or names.get(cur, "") == target:
            out.add(cur)
        queue.extend(children.get(cur, ()))
    return out


def enum_top_level_windows(pid: int | None = None) -> list[WindowInfo]:
    """枚举所有顶层窗口(parent==0),包含隐藏窗口。

    pid 非 None 时只收集该进程的窗口 —— 在回调里就按 pid 过滤,
    避免对全系统窗口逐个取标题(既慢又会放大无响应窗口的影响面)。

    **process_name 一定要在这里填好**。以前留给调用方自己补,结果规则匹配
    (`TargetRule.matches` 比较进程名)在控制器里悄悄全部失配 —— 场景切了
    一个窗口都没藏,还不报错。按 pid 缓存,同一进程只查一次,可忽略成本。
    """
    result: list[WindowInfo] = []
    names: dict[int, str] = {}
    paths: dict[int, str] = {}

    @WNDENUMPROC
    def _cb(hwnd, _lparam):
        if not IsWindow(hwnd):
            return True
        # 注意:GetParent 的 restype 是 HWND(c_void_p),无父窗口时返回 None
        if GetParent(hwnd):
            return True  # 只收顶层
        wpid = get_window_pid(hwnd)
        if pid is not None and wpid != pid:
            return True
        try:
            style, ex_style = get_window_styles(hwnd)
            title = get_window_text(hwnd)
            if wpid not in paths:
                # 全路径留着:分类要靠它的「文件说明」认微信/QQ 这类改了进程名
                # 的程序(见 classify.py)。同一 pid 只查一次。
                paths[wpid] = process_image_path(wpid)
                names[wpid] = paths[wpid].rsplit("\\", 1)[-1]
            result.append(WindowInfo(
                hwnd=int(hwnd),
                pid=wpid,
                title=title,
                class_name=get_class_name(hwnd),
                visible=bool(IsWindowVisible(hwnd)),
                minimized=bool(IsIconic(hwnd)),
                ex_style=ex_style,
                style=style,
                rect=get_window_rect(hwnd),
                process_name=names[wpid],
                process_path=paths[wpid],
                # 界面上要能看出"这窗口无响应",否则用户只会看到标题空着,
                # 以为是工具没刷新出来。
                # 只在"标题取不到"时才问内核:有标题就说明它活着,而
                # IsHungAppWindow 对 188 个窗口逐个查要多花 ~20ms。
                hung=is_known_slow(int(hwnd))
                     or (not title and bool(IsHungAppWindow(hwnd))),
            ))
        except Exception:
            pass
        return True

    EnumWindows(_cb, 0)
    return result


def enum_process_windows(pid: int) -> list[WindowInfo]:
    """枚举指定进程的所有顶层窗口(含隐藏、无标题的托盘回调窗口)。"""
    return enum_top_level_windows(pid)


def enum_process_windows_all(pid: int) -> list[WindowInfo]:
    """枚举进程的全部窗口,包括 EnumWindows 看不到的消息窗口(HWND_MESSAGE)。

    托盘回调窗口经常是消息窗口(Shell_NotifyIcon 的 hWnd 就挂在它上面),
    删除/恢复托盘图标必须用这个全量枚举。消息窗口只能用
    FindWindowExW(HWND_MESSAGE, ...) 遍历到。
    """
    result: list[WindowInfo] = []
    seen: set[int] = set()

    def _collect(hwnd: int) -> None:
        if hwnd in seen or not IsWindow(hwnd):
            return
        if get_window_pid(hwnd) != pid:
            return  # 先按 pid 过滤,只对目标进程的窗口取标题等详情
        seen.add(hwnd)
        try:
            style, ex_style = get_window_styles(hwnd)
            result.append(WindowInfo(
                hwnd=int(hwnd),
                pid=get_window_pid(hwnd),
                title=get_window_text(hwnd),
                class_name=get_class_name(hwnd),
                visible=bool(IsWindowVisible(hwnd)),
                minimized=bool(IsIconic(hwnd)),
                ex_style=ex_style,
                style=style,
                rect=get_window_rect(hwnd),
            ))
        except Exception:
            pass

    @WNDENUMPROC
    def _cb_toplevel(hwnd, _lparam):
        if GetParent(hwnd):
            return True
        _collect(hwnd)
        return True

    EnumWindows(_cb_toplevel, 0)
    # 消息窗口:FindWindowExW(HWND_MESSAGE, childAfter, NULL, NULL) 逐个遍历
    child = 0
    while True:
        child = FindWindowExW(wintypes.HWND(HWND_MESSAGE),
                              wintypes.HWND(child) if child else None, None, None)
        if not child:
            break
        _collect(child)
    return [w for w in result if w.pid == pid]


# ---------------------------------------------------------------- 全屏判定
_blocked_warned: dict[str, int] = {}
_blocked_lock = threading.Lock()


def _warn_blocked(what: str, hwnd: int) -> None:
    """记录"某个同步窗口调用卡住了",同一种只记前几次(避免刷屏)。"""
    with _blocked_lock:
        n = _blocked_warned.get(what, 0) + 1
        _blocked_warned[what] = n
    if n > 5:
        return
    try:
        from ..log import write
        write(f"{what} 在 hwnd={hwnd:#x} 上超过预期时间没有返回"
              f"(目标不处理窗口消息),已按失败处理、不再等它。第 {n} 次。")
    except Exception:       # noqa: BLE001
        pass


def set_ex_style(hwnd: int, add: int = 0, remove: int = 0,
                 timeout: float = 0.4) -> int:
    """安全地增删窗口扩展样式,返回修改后的样式。

    ⚠ 这个调用会给目标窗口发 `WM_STYLECHANGING` 并**等它处理完**。
    实测(挂起窗口,6 秒超时都等不到):

        set_ex_style(add TOOLWINDOW)      → 永远不返回
        set_placement_cmd                → 永远不返回
        ShowWindow(SW_HIDE)              → 永远不返回
        ShowWindow(SW_SHOWNORMAL)        → 立即返回

    所以**绝不能同步调用它**。它位于隐藏和恢复的第一步,一旦卡住,
    整个"隐藏/恢复"任务就永远不结束,`_busy` 标志永不释放,用户之后
    按的每一次恢复都只是"排队后丢弃" —— 表现为"点了完全没反应,
    连托盘都不管用"。这就是用户踩到的"藏了回不来"的最终原因。

    超时按"没改成"处理:调用返回旧样式,由调用方用 `get_window_styles()`
    判断真实结果。宁可样式没摘掉,也不能把调用方拖死。
    """
    old = GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    new = (old | add) & ~remove
    if new == old:
        return old
    done = threading.Event()

    def run() -> None:
        try:
            if IsWindow(hwnd):
                SetWindowLongPtrW(hwnd, GWL_EXSTYLE, new)
        except Exception:       # noqa: BLE001
            pass
        finally:
            done.set()

    threading.Thread(target=run, daemon=True,
                     name=f"wh-style-{hwnd:x}").start()
    if done.wait(timeout):
        return GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    _warn_blocked("SetWindowLongPtr(GWL_EXSTYLE)", hwnd)
    return old


def screen_area() -> int:
    """主屏幕的像素面积。用来判断"这个窗口是不是大得像游戏。"""
    try:
        w = user32.GetSystemMetrics(0)
        h = user32.GetSystemMetrics(1)
        return max(0, w) * max(0, h)
    except Exception:       # noqa: BLE001
        return 0


def monitor_rect(hwnd: int) -> tuple[int, int, int, int]:
    """窗口所在显示器的物理矩形;失败返回全 0。"""
    hmon = MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    if not hmon:
        return (0, 0, 0, 0)
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if GetMonitorInfoW(hmon, ctypes.byref(mi)):
        r = mi.rcMonitor
        return (r.left, r.top, r.right, r.bottom)
    return (0, 0, 0, 0)


def is_fullscreen_window(hwnd: int) -> bool:
    """窗口是否处于全屏(无边框且铺满整块显示器)。

    判定标准:没有标题栏 + 覆盖所在显示器 95% 以上 + 是个正常可激活的
    应用窗口。三条都要满足。

    排除项全是实测踩出来的坑 —— 系统里有不少"铺满屏幕但不是游戏"的窗口:
    - 带 WS_CAPTION 的最大化浏览器/编辑器;
    - `Windows 输入体验`(WS_EX_NOREDIRECTIONBITMAP)、`NVIDIA GeForce
      Overlay`(WS_EX_NOACTIVATE|LAYERED)这类覆盖层:全是不可激活的假窗口;
    - 桌面 `Program Manager`(Progman):WS_DISABLED + 铺满整个虚拟桌面。
    把它们误判成全屏的代价是隐藏时白等一次最小化,还可能把覆盖层弄乱。
    """
    style, ex_style = get_window_styles(hwnd)
    if style & (WS_CAPTION | WS_DISABLED):
        return False
    if ex_style & (WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_LAYERED
                   | WS_EX_NOREDIRECTIONBITMAP):
        return False
    l, t, r, b = get_window_rect(hwnd)
    ml, mt, mr, mb = monitor_rect(hwnd)
    mw, mh = mr - ml, mb - mt
    if mw <= 0 or mh <= 0:
        return False
    return (r - l) >= mw * 0.95 and (b - t) >= mh * 0.95


def is_offscreen(hwnd: int) -> bool:
    """窗口是否已经不在屏幕上了(隐藏,或已最小化)。

    最小化也算 —— 最小化的窗口 IsWindowVisible 仍是 True,但用户看不见它。
    旧的失败判据只用 IsWindowVisible,会把"全屏游戏被最小化"误报成失败。
    """
    if not IsWindowVisible(hwnd):
        return True
    return bool(IsIconic(hwnd))


def is_hung(hwnd: int) -> bool:
    """窗口所属线程是否已经"未响应"(和任务管理器里显示的一致)。

    硬性前置检查:对未响应的窗口做**同步**窗口操作
    (`SetWindowLongPtr` / `SetWindowPlacement` / 同步 `SetWindowPos`)会把
    调用线程一起拖住 —— 实测工具整个界面变成"未响应",用户只能强杀。
    窗口不存在也返回 True(没什么可操作的)。
    """
    if not IsWindow(hwnd):
        return True
    return bool(IsHungAppWindow(hwnd))


def set_placement_cmd(hwnd: int, show_cmd: int, timeout: float = 0.4) -> bool:
    """直接把窗口的显示状态改成 show_cmd(SetWindowPlacement)。

    比 `ShowWindow` 可靠的地方:不依赖目标程序处理 `WM_SHOWWINDOW`,
    是真正改窗口放置状态。对"被最小化的全屏游戏"这是唯一拉得回来的招
    (实测:永劫无间对 `ShowWindow(SW_SHOWNORMAL)` 完全没反应)。

    ⚠ 但它是**同步**的:会给目标发消息并等回复。目标不 pump 消息时
    永久阻塞(实测 6 秒都等不到),所以必须带超时 —— 超时按失败处理。
    """
    wp = WINDOWPLACEMENT()
    wp.length = ctypes.sizeof(WINDOWPLACEMENT)
    if not GetWindowPlacement(hwnd, ctypes.byref(wp)):
        return False
    wp.showCmd = show_cmd
    box: dict[str, bool] = {"ok": False}
    done = threading.Event()

    def run() -> None:
        try:
            box["ok"] = bool(SetWindowPlacement(hwnd, ctypes.byref(wp)))
        except Exception:       # noqa: BLE001
            box["ok"] = False
        finally:
            done.set()

    threading.Thread(target=run, daemon=True,
                     name=f"wh-place-{hwnd:x}").start()
    if done.wait(timeout):
        return box["ok"]
    _warn_blocked("SetWindowPlacement", hwnd)
    return False


def force_foreground(hwnd: int) -> None:
    """把窗口抢到前台并置顶。

    后台进程直接 `SetForegroundWindow` 常被系统拒绝(前台锁),
    标准绕法是 AttachThreadInput 把自己的输入队列接到当前前台线程上。
    """
    fg = GetForegroundWindow()
    t_fg = GetWindowThreadProcessId(fg, None) if fg else 0
    t_self = kernel32.GetCurrentThreadId()
    attached = False
    try:
        if t_fg and t_fg != t_self:
            attached = bool(user32.AttachThreadInput(t_self, t_fg, True))
        user32.BringWindowToTop(wintypes.HWND(hwnd))
        SetForegroundWindow(wintypes.HWND(hwnd))
    finally:
        if attached:
            user32.AttachThreadInput(t_self, t_fg, False)


def hide_plan(hwnd: int, allow_minimize: bool = False) -> str:
    """隐藏策略。

    `allow_minimize=True`(设置里的「强制隐藏全屏游戏」)时,全屏窗口走
    "先最小化再隐藏";**默认关闭**。

    为什么默认不走这条路:独占全屏的游戏由 D3D/DXGI 直接把画面翻转输出到
    显示器,不看 WS_VISIBLE,所以得先最小化让它掉出独占全屏。但实测永劫
    无间最小化后主线程就不再处理消息,后续调用全部卡死、游戏自己回不来 ——
    比"藏不掉"糟得多。默认只做安全的那一半:SW_HIDE + 工具窗样式,
    藏不住如实告诉用户,不动它的最小化状态。
    """
    if not allow_minimize:
        return "hide"
    return "minimize_then_hide" if is_fullscreen_window(hwnd) else "hide"


def _wait_offscreen(hwnd: int, timeout: float) -> bool:
    """轮询等待窗口离开屏幕,最多 timeout 秒。返回是否已离开。"""
    deadline = time.monotonic() + timeout
    while True:
        if is_offscreen(hwnd):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.05)


def wait_offscreen(hwnd: int, timeout: float = 0.3) -> bool:
    """等窗口真的离开屏幕(隐藏或最小化)。给上层判成败用。"""
    return _wait_offscreen(hwnd, timeout)


def _wait_hidden(hwnd: int, timeout: float) -> bool:
    """轮询等待 SW_HIDE 真正生效(WS_VISIBLE 被清掉)。

    和 `_wait_offscreen` 的区别:最小化立刻就算"离开屏幕",但异步的
    SW_HIDE 要等目标线程处理完才落地。判"藏干净了"必须等这一个。
    """
    deadline = time.monotonic() + timeout
    while True:
        if not IsWindowVisible(hwnd):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.05)


def minimize_window(hwnd: int) -> None:
    """让窗口最小化(两条路一起走,谁先生效算谁的)。

    - PostMessage(WM_SYSCOMMAND, SC_MINIMIZE):和点最小化按钮同一条路径,
      游戏普遍会在这里暂停渲染并交出全屏。异步发送,不阻塞调用方。
    - ShowWindowAsync(SW_MINIMIZE):目标线程消息循环忙时的兜底。
    """
    PostMessageW(hwnd, WM_SYSCOMMAND, SC_MINIMIZE, 0)
    ShowWindowAsync(hwnd, SW_MINIMIZE)


def hide_window(hwnd: int, allow_minimize: bool = False) -> tuple[int, int]:
    """隐藏窗口:先加 WS_EX_TOOLWINDOW(移出任务栏/Alt+Tab),再隐藏。

    返回 (原扩展样式, 原显示命令),供恢复用。

    两条铁律(用户实测"点一下整个界面未响应"之后加的):
    1. **目标未响应就别碰** —— `SetWindowLongPtr`、同步 `SetWindowPos`
       都要等目标线程处理,目标是死的就一起卡死。这种窗口直接返回,
       让上层报"目标无响应",退出状态一律不动。
    2. **能用异步就不用同步** —— `ShowWindowAsync` / `SWP_ASYNCWINDOWPOS`
       把请求投递到对方队列就返回,绝不阻塞调用方线程。
    """
    ex_style = GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    show_cmd = get_window_placement_cmd(hwnd)
    if is_hung(hwnd):
        return ex_style, show_cmd      # 上层用 is_offscreen 判失败

    # 必须先判定策略再加样式:is_fullscreen_window 会把 WS_EX_TOOLWINDOW
    # 当作"辅助窗口"排除,先加样式的话自己就把判断废掉了。
    plan = hide_plan(hwnd, allow_minimize)
    set_ex_style(hwnd, add=WS_EX_TOOLWINDOW)

    if plan == "minimize_then_hide":
        minimize_window(hwnd)
        _wait_offscreen(hwnd, 0.8)      # 等它真的掉出独占全屏
        ShowWindowAsync(hwnd, SW_HIDE)  # 退出全屏后隐藏才有效
        SetWindowPos(hwnd, None, 0, 0, 0, 0,
                     SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER
                     | SWP_NOACTIVATE | SWP_HIDEWINDOW | SWP_ASYNCWINDOWPOS)
        # 等 SW_HIDE 落地:异步投递后立刻检查会看到"还是可见"的旧状态,
        # 误判成"藏不住"就白白回滚了(实测被自己的异步坑过)。
        if not _wait_hidden(hwnd, 0.6) and IsIconic(hwnd):
            # 最小化生效了、隐藏没生效 = 半残状态:窗口在最小化里,而
            # WS_POPUP 的游戏窗口没有任务栏按钮、也不在 Alt+Tab 里,
            # 用户根本点不回来(永劫无间实测就是这么卡死的)。
            # 全有或全无 —— 撤回到原样,让上层如实报"没藏掉"。
            undo_hide(hwnd, ex_style, show_cmd)
        return ex_style, show_cmd

    ShowWindowAsync(hwnd, SW_HIDE)
    if not _wait_hidden(hwnd, 0.4):
        # 兜底:再投一次(异步,不会等目标线程)。投完再等一小会儿 ——
        # 异步操作立刻检查必然是"还没生效",上层会把成功当失败上报
        # (实测日志里全是"未能隐藏 ... 失败 1/1",其实窗口已经藏了)。
        SetWindowPos(hwnd, None, 0, 0, 0, 0,
                     SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER
                     | SWP_NOACTIVATE | SWP_HIDEWINDOW | SWP_ASYNCWINDOWPOS)
        _wait_hidden(hwnd, 0.3)
    return ex_style, show_cmd


SOFT_HIDE_POS = -32000      # 软隐藏时把窗口挪到这里(远在虚拟桌面之外)
GA_ROOT = 2                 # GetAncestor:取最顶层祖先(判断"这点上是谁")

# 空窗口区域:SetWindowRgn 到"空区域"= 这块画面什么都不画,而窗口本身
# 完全不知情(位置、大小、WS_VISIBLE、样式全都原样)。这是对付"钉死自己
# 位置的全屏游戏"的手段 —— 位置改不动,区域它管不着。
#
# 注意:**它必须跨进程可用**。实测 `SetWindowRgn` 对别的进程的全屏窗口
# 返回成功、画面真的消失、清空区域后复原。(对照:DWMWA_CLOAK 只对自己
# 进程的窗口有效,对别人的窗口返回 0x80070005/0x80070006 —— 别再试它。)


def _gdi():
    return ctypes.windll.gdi32


def has_region(hwnd: int) -> bool:
    """窗口现在有没有被设过区域(非 NULL)。"""
    gdi = _gdi()
    probe = gdi.CreateRectRgn(0, 0, 0, 0)
    try:
        # 返回 0(ERROR)= 没有区域(或区域为空);非 0 = 有区域
        return bool(user32.GetWindowRgn(wintypes.HWND(hwnd), probe))
    finally:
        gdi.DeleteObject(probe)


def set_empty_region(hwnd: int) -> bool:
    """把窗口可见区域设成空 —— 画面上什么都不出现。"""
    gdi = _gdi()
    rgn = gdi.CreateRectRgn(0, 0, 0, 0)
    # 成功后 region 归系统所有,不能再 DeleteObject
    return bool(user32.SetWindowRgn(wintypes.HWND(hwnd), wintypes.HANDLE(rgn), True))


def clear_region(hwnd: int) -> bool:
    """还原成默认区域(整扇窗都画)。

    代价说明:如果程序原本自己设过复杂区域(圆角/异形窗),我们会把它还原成
    矩形而不是原样 —— 所以 hide_region 里记了 `had_region`,遇到这种窗口
    就不碰它,免得把人家外观弄坏。
    """
    return bool(user32.SetWindowRgn(wintypes.HWND(hwnd), None, True))


def covers_screen_center(hwnd: int) -> bool:
    """这个窗口现在还占着**屏幕上的要害位置**吗?(= 用户其实还看得见它)

    为什么要这一条:"把窗口挪出屏幕"改的是窗口对象里的坐标,但真·独占全屏
    的程序是由显卡直接输出画面、根本不理窗口坐标 —— 矩形改了,屏幕上的画面
    纹丝不动。只看矩形会得到一个漂亮的假成功:记录写了、界面显示"已隐藏",
    用户眼前还是游戏。

    `WindowFromPoint` 直接问系统"这个像素点上是谁",绕不过去,而且很便宜。

    采 5 个点而不是只取正中:本工具自己的窗口经常就盖在屏幕中央,只看中心
    会把"游戏还铺满屏幕"误判成"已经藏好了"。只要有任何一点还属于目标窗口,
    就说明它没真的让开。
    """
    if not IsWindow(hwnd):
        return False
    sw = user32.GetSystemMetrics(0)
    sh = user32.GetSystemMetrics(1)
    target_root = user32.GetAncestor(hwnd, GA_ROOT)
    target_root = int(target_root) if target_root else int(hwnd)

    for fx, fy in ((0.5, 0.5), (0.25, 0.25), (0.75, 0.25),
                   (0.25, 0.75), (0.75, 0.75)):
        pt = wintypes.POINT(int(sw * fx), int(sh * fy))
        hit = user32.WindowFromPoint(pt)
        if not hit:
            continue
        hit = int(hit)
        if hit == int(hwnd):
            return True
        root = user32.GetAncestor(hit, GA_ROOT)
        root = int(root) if root else hit
        if root == target_root:
            return True
    return False


def push_offscreen(hwnd: int, sync: bool = False) -> bool:
    """把窗口挪到屏幕外。**只动位置,不碰任何可见性/样式**。

    这是软隐藏的主力动作,也是"看门狗"反复补刀用的那一下。它一定要
    便宜、一定要能反复调用:某些引擎(实测全屏游戏)在失去焦点、收到
    `WM_ACTIVATE`、或者每帧重排时,会**把自己的窗口位置重新设回全屏**,
    一次挪走根本不够,得有人盯着。

    `sync=False` 走 `SWP_ASYNCWINDOWPOS`,只投递不等目标处理 —— 目标
    卡住也不会把调用线程拖死(这条链上任何一个同步调用都能冻住整个队列,
    血泪见 restore_window 的注释)。
    """
    flags = (SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
    if not sync:
        flags |= SWP_ASYNCWINDOWPOS
    ok = bool(SetWindowPos(hwnd, None, SOFT_HIDE_POS, SOFT_HIDE_POS,
                           0, 0, flags))
    if not ok:
        # 记下来:全屏游戏"挪不动"有两种完全不同的原因 —— 调用本身被拒
        # (权限/独占显示),或者调用成功但窗口把位置钉死了。混淆这两者
        # 会让人往完全错误的方向修。日志里必须有这个返回值。
        try:
            from ..log import write
            write(f"SetWindowPos 挪窗口失败 hwnd={hwnd:#x} "
                  f"err={kernel32.GetLastError()}")
        except Exception:       # noqa: BLE001
            pass
    return ok


def settle_offscreen(hwnd: int, timeout: float = 0.55,
                     hold: float = 0.3) -> bool:
    """等窗口"稳定地待在屏幕外":先等它挪过去,再等 `hold` 秒确认没弹回来。

    只判断"挪过去了"是不够的 —— 全屏游戏把位置抢回去往往就在几十毫秒内,
    只看一眼会得到一个假的成功:记录写了、界面显示"已隐藏",而屏幕上
    游戏还在。所以必须**再观察一小会儿**。
    """
    if not wait_moved_away(hwnd, timeout):
        return False
    time.sleep(hold)
    return is_moved_away(hwnd)


def soft_hidden_ok(hwnd: int, timeout: float = 0.55,
                   hold: float = 0.3) -> bool:
    """软隐藏成功的判据:**挪出屏幕 + 屏幕上真的看不到它了**。

    两条缺一不可。只看坐标会骗人:真·独占全屏的程序由显卡直接输出画面,
    窗口坐标改了、屏幕上的画面纹丝不动 —— 那样记一个"已隐藏"就是骗用户。
    """
    if not settle_offscreen(hwnd, timeout, hold):
        return False
    return not covers_screen_center(hwnd)


# 任务栏/Alt+Tab 的两个"开关"位。这条规则很反直觉:
#   · `WS_EX_TOOLWINDOW` 让窗口不进任务栏 / Alt+Tab
#   · **但 `WS_EX_APPWINDOW` 优先级更高** —— 两个位同时存在时,Windows 按
#     "要在任务栏显示"处理,任务栏按钮照旧。
#
# 实测(2026-12-15,用户截图):PotPlayer 的 ex_style = 0x40018,自带 APPWINDOW。
# 软隐藏(挪出屏幕)时只加了 TOOLWINDOW → 窗口画面是"藏"了,任务栏图标还在。
# 所以软隐藏/区域隐藏这类**窗口仍然 visible** 的隐藏方式,必须同时把
# APPWINDOW 摘掉;恢复时按原值加回来(它可能是程序自己显式要的)。
_HIDE_EX_MASK = WS_EX_TOOLWINDOW | WS_EX_APPWINDOW


def _enter_tool_mode(hwnd: int) -> None:
    """让窗口从任务栏/Alt+Tab 消失:加 TOOLWINDOW + **摘掉 APPWINDOW**。"""
    set_ex_style(hwnd, add=WS_EX_TOOLWINDOW, remove=WS_EX_APPWINDOW)


def _restore_ex_bits(hwnd: int, orig_ex: int) -> None:
    """把 TOOLWINDOW / APPWINDOW 两个位恢复成隐藏前的样子。

    🔴 两个参数不能重叠:`set_ex_style` 是 `(old | add) & ~remove`,
    add 和 remove 里都出现的位会被 remove 抹掉 —— 那样 add 等于白加。
    所以 add 给"原值里有的",remove 给"原值里没有的"。
    """
    keep = orig_ex & _HIDE_EX_MASK
    set_ex_style(hwnd, add=keep, remove=_HIDE_EX_MASK & ~keep)


def hide_region(hwnd: int) -> tuple[int, tuple[int, int, int, int], bool]:
    """区域隐藏:把窗口可见区域设成空。返回 (原样式, 原矩形, 成功?)。

    这是"钉死自己位置的全屏游戏"的出路。实测永劫无间全屏时 `SetWindowPos`
    一次都改不动(矩形全程 `(0,0,2560,1440)` 不变,它在 `WM_WINDOWPOSCHANGING`
    里就把位置钉死了),而窗口区域是**窗口管理器**的事,应用拦不住。

    窗口本身完全不知情:不改位置、不改大小、不改 `WS_VISIBLE`,
    引擎照常渲染,恢复 = 清空区域让它重新露面。

    本来自己就设过区域(异形窗/圆角窗)的**不碰** —— 那种窗口我们没法
    原样还原,弄坏了外观比藏不住更糟。
    """
    ex = GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    rect = get_window_rect(hwnd)
    if has_region(hwnd):
        return ex, rect, False
    if not set_empty_region(hwnd):
        try:
            from ..log import write
            write(f"SetWindowRgn 失败 hwnd={hwnd:#x} err={kernel32.GetLastError()}")
        except Exception:       # noqa: BLE001
            pass
        return ex, rect, False
    # 加上 TOOLWINDOW 一起做:否则 Alt+Tab / 任务栏里还留着它的名字
    _enter_tool_mode(hwnd)
    time.sleep(0.15)
    ok = not covers_screen_center(hwnd)
    if not ok:
        # 区域设了却还占着画面(独占 flip 模式下有可能):如实回滚
        clear_region(hwnd)
        _restore_ex_bits(hwnd, ex)
        try:
            from ..log import write
            write(f"设了空区域但画面没变(hwnd={hwnd:#x}),这条对它无效")
        except Exception:       # noqa: BLE001
            pass
    return ex, rect, ok


def restore_region(hwnd: int, ex_style: int) -> bool:
    """取消区域隐藏:清空区域让它重新露面 + 摘掉 TOOLWINDOW、还原 APPWINDOW。"""
    if not IsWindow(hwnd):
        return False
    ok = clear_region(hwnd)
    _restore_ex_bits(hwnd, ex_style)
    return ok


def hide_soft(hwnd: int) -> tuple[int, tuple[int, int, int, int], bool]:
    """软隐藏:把窗口挪到屏幕外 + 退出任务栏,**绝不碰 WS_VISIBLE**。

    为什么需要它:Unity / Unreal 引擎一旦收到"窗口不可见",会**整个停掉
    渲染循环和消息泵**。实测(永劫无间,UnityWndClass):藏完之后进程还在、
    内存还占着 3GB,但 CPU 从几十% 掉到 0.3%,之后 `SetWindowLongPtr` /
    `SetWindowPlacement` / `ShowWindow` 全部超时 —— 窗口再也回不来,
    用户看到的就是"游戏打不开,任务管理器里还占着内存"。

    软隐藏让窗口对引擎来说**始终是"显示中"**:渲染照常跑,交换链不中断,
    恢复只是把它挪回原位。代价是它还在用 GPU(本来也没打算省)。

    全屏窗口的额外麻烦:它会自己把位置抢回去。所以这里分三步 ——
    先异步挪;稳定不了再同步挪;还不行就**连续补刀几次**,看有没有哪一次
    能站住。真正的长期看门狗在 HideController 里(它会一直盯着)。

    返回 (原扩展样式, 原矩形, 是否真的挪走并稳定住了)。
    """
    ex = GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    rect = get_window_rect(hwnd)
    # 加 TOOLWINDOW 之外还要摘 APPWINDOW —— 否则任务栏图标还在(见 _HIDE_EX_MASK)
    _enter_tool_mode(hwnd)

    # ① 异步挪:正常窗口这一步就结束了
    push_offscreen(hwnd)
    if soft_hidden_ok(hwnd, 0.55, 0.3):
        return ex, rect, True

    # ② 同步挪:对付"收到消息就把位置改回去"的窗口。目标是活的,
    #    不会有永久阻塞的风险;万一它真卡住,外面还有任务看门狗兜着。
    if IsWindow(hwnd):
        push_offscreen(hwnd, sync=True)
    if soft_hidden_ok(hwnd, 0.4, 0.25):
        return ex, rect, True

    # ③ 连推几次。有些引擎在"刚失去焦点"那一小段时间会连续重排窗口,
    #    等它消停了就能压住。每次只看"这一下有没有站住"。
    for _ in range(8):
        if not IsWindow(hwnd):
            break
        push_offscreen(hwnd, sync=True)
        time.sleep(0.12)
        if is_moved_away(hwnd) and not covers_screen_center(hwnd):
            time.sleep(0.18)
            if is_moved_away(hwnd) and not covers_screen_center(hwnd):
                return ex, rect, True
    return ex, rect, False


def is_moved_away(hwnd: int) -> bool:
    """窗口是不是已经被挪到屏幕外了(软隐藏的判据)。"""
    if not IsWindow(hwnd):
        return False
    r = get_window_rect(hwnd)
    if r[2] <= 0 or r[3] <= 0:
        return True
    return r[0] <= SOFT_HIDE_POS + 1000 or r[1] <= SOFT_HIDE_POS + 1000


def wait_moved_away(hwnd: int, timeout: float = 0.6) -> bool:
    """等窗口真的被挪走(异步 SetWindowPos 投递后要等它落地)。"""
    deadline = time.monotonic() + timeout
    while True:
        if is_moved_away(hwnd):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.04)


def restore_soft(hwnd: int, ex_style: int,
                 rect: tuple[int, int, int, int]) -> bool:
    """软隐藏的恢复:挪回原来的位置和大小 + 摘掉 TOOLWINDOW。

    返回是否确认回到了屏幕内。
    """
    if not IsWindow(hwnd):
        return False
    x, y, right, bottom = rect
    w, h = max(1, right - x), max(1, bottom - y)
    # 两个位都恢复成隐藏前的样子(隐藏时摘了 APPWINDOW,见 _HIDE_EX_MASK)
    _restore_ex_bits(hwnd, ex_style)
    SetWindowPos(hwnd, None, x, y, w, h,
                 SWP_NOZORDER | SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS)
    deadline = time.monotonic() + 1.2
    while time.monotonic() < deadline:
        if not is_moved_away(hwnd):
            return True
        time.sleep(0.04)
    return not is_moved_away(hwnd)


def undo_hide(hwnd: int, ex_style: int, show_cmd: int) -> None:
    """把没藏干净的操作撤回原样(去样式 + 拉回显示)。"""
    if not is_hung(hwnd):
        set_ex_style(hwnd, remove=WS_EX_TOOLWINDOW,
                     add=ex_style & WS_EX_TOOLWINDOW)
        if set_placement_cmd(hwnd, SW_SHOWNORMAL):
            return
    ShowWindowAsync(hwnd, SW_RESTORE)
    SetWindowPos(hwnd, None, 0, 0, 0, 0,
                 SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE
                 | SWP_SHOWWINDOW | SWP_ASYNCWINDOWPOS)


def _wait_visible(hwnd: int, timeout: float) -> bool:
    """等窗口真的回到可见状态,最多 timeout 秒。"""
    deadline = time.monotonic() + timeout
    while True:
        if IsWindowVisible(hwnd):
            return True
        if not IsWindow(hwnd):
            return False
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.04)


# 每个 hwnd 最多一个在途的 "同步 ShowWindow" 任务。
_show_jobs: set[int] = set()
_show_lock = threading.Lock()


def _show_detached(hwnd: int, cmd: int) -> None:
    """在独立线程里调同步 `ShowWindow`,不等它。

    为什么必须单独开线程:`ShowWindow` 会给目标发 `WM_SHOWWINDOW` 并
    **等它处理**,目标卡住时这里会一直阻塞到超时。但它又非调不可 ——
    `ShowWindowAsync` 只是把请求投递进目标的消息队列,目标不 pump 消息
    就永远不处理,窗口永远回不来(这就是"藏了回不来"的第二层原因)。

    同步 `ShowWindow` 对 `WS_VISIBLE` 的修改是在 USER32 内部完成的,
    不等目标;真正会阻塞的只是后面那句通知。所以把它丢到独立线程,
    状态早就改好了,恢复流程也不用陪它一起等。
    """
    with _show_lock:
        if hwnd in _show_jobs:
            return          # 已经有一个在跑,别堆
        _show_jobs.add(hwnd)

    def run() -> None:
        try:
            if IsWindow(hwnd):
                ShowWindow(hwnd, cmd)
        except Exception:           # noqa: BLE001 - 后台线程,什么都不能抛
            pass
        finally:
            with _show_lock:
                _show_jobs.discard(hwnd)

    threading.Thread(target=run, daemon=True,
                     name=f"wh-show-{hwnd:x}").start()


def restore_window(hwnd: int, ex_style: int, show_cmd: int) -> bool:
    """恢复窗口:还原扩展样式,再按记录的命令显示。**返回是否确认已可见**。

    三条铁律,都是"藏了回不来"之后补的:

    1. **样式无条件还原**。`SetWindowLongPtr(GWL_EXSTYLE)` 只是改窗口对象
       里的一个字段,由 USER32 自己改,不需要目标线程处理任何消息 —— 所以
       它绝不该跟着 `is_hung` 一起跳过。以前恰恰把它关在 `if not is_hung`
       里面:游戏被藏起来之后就不再 pump 消息(`IsHungAppWindow` 返回 True
       是常态),于是 TOOLWINDOW 永远摘不掉,就算窗口显示出来也永远不在
       任务栏和 Alt+Tab 里。

    2. **必须校验真的回来了**。异步投递对"不 pump 消息的目标"完全无效,
       投完就当成功、记录一清,这个窗口就再也找不回来了(用户原话:
       "在工具里直接看不到它的进程了,任务管理器里还在跑")。

    3. **同步 ShowWindow 放到独立线程**。它是唯一能叫醒"不 pump 消息"的
       窗口的手段,但它会阻塞;放在恢复流程里就会让一次恢复卡 6~7 秒,
       用户狂按按钮、全部排队(日志里全是"上一个动作还没结束,已排队")。
    """
    from ..log import write

    cmd = show_cmd
    if cmd in (SW_HIDE, SW_SHOWMINNOACTIVE, SW_MINIMIZE):
        cmd = SW_SHOWNORMAL
    elif cmd == SW_SHOWMINIMIZED:
        cmd = SW_RESTORE  # 原来是最小化的,恢复成普通显示
    elif cmd in (SW_SHOWNOACTIVATE, SW_SHOWNA):
        cmd = SW_SHOWNOACTIVATE

    already = IsWindowVisible(hwnd) and not IsIconic(hwnd)

    # ① 还样式。**可能有超时**(见 set_ex_style 注释:对不处理消息的目标
    #    SetWindowLongPtr 会永久阻塞),所以放在最前面并带超时 ——
    #    即使没摘掉也不影响后面把窗口显示出来。
    set_ex_style(hwnd, remove=WS_EX_TOOLWINDOW,
                 add=ex_style & WS_EX_TOOLWINDOW)

    # ② 还放置状态(显示 + 最大化/最小化)。这一步要排在 ShowWindow 前面:
    #    先显示成普通窗口再设最大化,窗口的 rcNormalPosition 会被当前大小
    #    污染,恢复完尺寸差一条标题栏。
    if not already:
        if set_placement_cmd(hwnd, cmd):
            ensure_maximized(hwnd, cmd)

    # ③ 兜底显示:只用**不会阻塞**的调用。
    #    ShowWindow(SW_SHOW*) 只置 WS_VISIBLE,不等目标回复
    #    (会阻塞的是 SW_HIDE)。
    if not IsWindowVisible(hwnd):
        ShowWindow(hwnd, cmd)
        if not _wait_visible(hwnd, 0.4):
            ShowWindowAsync(hwnd, cmd)
            SetWindowPos(hwnd, None, 0, 0, 0, 0,
                         SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER
                         | SWP_NOACTIVATE | SWP_SHOWWINDOW
                         | SWP_ASYNCWINDOWPOS)
            if not _wait_visible(hwnd, 0.6):
                _show_detached(hwnd, cmd)
                _wait_visible(hwnd, 0.8)

    if not IsWindow(hwnd):
        return False
    visible = bool(IsWindowVisible(hwnd))

    # ④ 窗口可见之后再补一次样式。第 ① 步在"窗口还藏着、目标不处理消息"
    #    的状态下很可能超时,而窗口一旦可见,目标更可能恢复处理消息,
    #    这时摘样式才摘得掉。只有真的还带着 TOOLWINDOW 才多这一次。
    ex_now = get_window_styles(hwnd)[1]
    if visible and (ex_now & WS_EX_TOOLWINDOW) and not (ex_style & WS_EX_TOOLWINDOW):
        set_ex_style(hwnd, remove=WS_EX_TOOLWINDOW)
        ensure_maximized(hwnd, cmd)

    if not visible:
        write(f"恢复失败 hwnd={hwnd:#x}:窗口没能回到可见状态"
              f"(存在={bool(IsWindow(hwnd))} iconic={bool(IsIconic(hwnd))})")
    return visible


def is_hidden(hwnd: int) -> bool:
    return not IsWindowVisible(hwnd)


def ensure_maximized(hwnd: int, cmd: int, timeout: float = 0.3) -> None:
    """记录的是最大化,恢复后却没最大化 —— 补一刀。

    `SetWindowPlacement(SW_SHOWMAXIMIZED)` 偶尔不落地:目标程序会在
    `WM_WINDOWPOSCHANGING` 里把自己的 bounds 改回去(Chromium 系常见),
    于是窗口回来是"普通大小但占满过屏幕前的样子"。用户看到的只是
    "藏一下,窗口尺寸就变了",完全无从排查 —— 所以不靠这一层运气。
    """
    if cmd != SW_SHOWMAXIMIZED or not IsWindow(hwnd):
        return
    if is_maximized(hwnd):
        return
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        time.sleep(0.03)
        if is_maximized(hwnd):
            return
    if not is_hung(hwnd):
        ShowWindowAsync(hwnd, SW_SHOWMAXIMIZED)


# ---------------------------------------------------------------- 图标
SHGFI_ICON = 0x00000100
SHGFI_LARGEICON = 0x00000000
SHGFI_SMALLICON = 0x00000001
SHGFI_USEFILEATTRIBUTES = 0x00000010


class SHFILEINFOW(ctypes.Structure):
    _fields_ = [
        ("hIcon", wintypes.HICON),
        ("iIcon", ctypes.c_int),
        ("dwAttributes", wintypes.DWORD),
        ("szDisplayName", wintypes.WCHAR * 260),
        ("szTypeName", wintypes.WCHAR * 80),
    ]


SHGetFileInfoW = shell32.SHGetFileInfoW
SHGetFileInfoW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD,
                           ctypes.POINTER(SHFILEINFOW), wintypes.UINT,
                           wintypes.UINT]
SHGetFileInfoW.restype = ctypes.c_size_t


def window_icon_handle(hwnd: int, big: bool = True) -> int:
    """取窗口自己的图标句柄(0 = 没有)。返回的句柄**不属于调用方**,不要销毁。

    两条路都要走:Chromium/Electron 系只设 `WM_GETICON`,传统 Win32 程序
    多数只在**窗口类**上挂图标(`GCLP_HICON`)。只查前者会几乎全空 ——
    列表里就只剩一片灰色色块(用户反馈"看起来太素"就是这个)。
    """
    if not IsWindow(hwnd) or is_hung(hwnd):
        return 0
    r = wintypes.ULONG(0)
    for kind in ((1, 0) if big else (0, 2)):   # ICON_BIG / ICON_SMALL(,SMALL2)
        n = SendMessageTimeoutW(hwnd, WM_GETICON, kind, 0, SMTO_ABORTIFHUNG,
                                SEND_MSG_TIMEOUT_MS, ctypes.byref(r))
        if n > 0 and r.value:
            return int(r.value)
    h = GetClassLongPtrW(hwnd, GCLP_HICON if big else GCLP_HICONSM)
    return int(h or 0)


def file_icon_handle(path: str, big: bool = True) -> int:
    """按 exe 路径取系统文件图标。返回的句柄**归调用方**,用完要 DestroyIcon。"""
    if not path:
        return 0
    info = SHFILEINFOW()
    flags = SHGFI_ICON | (SHGFI_LARGEICON if big else SHGFI_SMALLICON)
    ok = SHGetFileInfoW(path, 0, ctypes.byref(info), ctypes.sizeof(info), flags)
    return int(info.hIcon) if ok else 0


# ---------------------------------------------------------------- 文件说明
# 进程名靠不住:微信 4.x 把 WeChat.exe 改名成了 Weixin.exe;企业微信是
# WXWork.exe;QQ 系一堆 QQMusic/QQBrowser/QQGame 共享前缀。真正给人看的
# 是 exe 版本资源里的「文件说明」(资源管理器 属性 → 详细信息 那一栏)。
# 读它只是解析磁盘上的字符串资源,不加载目标进程、不碰内存。
version = ctypes.WinDLL("version", use_last_error=True)

_GetFileVersionInfoSizeW = version.GetFileVersionInfoSizeW
_GetFileVersionInfoSizeW.argtypes = [wintypes.LPCWSTR,
                                     ctypes.POINTER(wintypes.DWORD)]
_GetFileVersionInfoSizeW.restype = wintypes.DWORD

_GetFileVersionInfoW = version.GetFileVersionInfoW
_GetFileVersionInfoW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD,
                                 wintypes.DWORD, ctypes.c_void_p]
_GetFileVersionInfoW.restype = wintypes.BOOL

_VerQueryValueW = version.VerQueryValueW
_VerQueryValueW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR,
                            ctypes.POINTER(ctypes.c_void_p),
                            ctypes.POINTER(wintypes.UINT)]
_VerQueryValueW.restype = wintypes.BOOL

_DESC_CACHE: dict[str, str] = {}
_DESC_CACHE_MAX = 512


def _read_version_strings(path: str) -> dict[str, str]:
    """一次读出版本资源里的 FileDescription / ProductName。"""
    size = _GetFileVersionInfoSizeW(path, None)
    if not size:
        return {}
    buf = ctypes.create_string_buffer(size)
    block = ctypes.cast(buf, ctypes.c_void_p)
    if not _GetFileVersionInfoW(path, 0, size, block):
        return {}
    pv = ctypes.c_void_p()
    n = wintypes.UINT(0)
    if not _VerQueryValueW(block, "\\VarFileInfo\\Translation",
                           ctypes.byref(pv), ctypes.byref(n)) \
            or not pv.value or n.value < 4:
        return {}
    # 一个 exe 可能带多套语言块(中/英/日…),逐个试,谁先有就用谁
    words = ctypes.cast(pv, ctypes.POINTER(wintypes.WORD))
    out: dict[str, str] = {}
    for i in range(n.value // 4):
        lang, codepage = words[i * 2], words[i * 2 + 1]
        for key in ("FileDescription", "ProductName"):
            if out.get(key):
                continue
            sub = f"\\StringFileInfo\\{lang:04x}{codepage:04x}\\{key}"
            sp = ctypes.c_void_p()
            sn = wintypes.UINT(0)
            if _VerQueryValueW(block, sub, ctypes.byref(sp),
                               ctypes.byref(sn)) and sp.value and sn.value:
                out[key] = ctypes.wstring_at(sp)
    return out


def file_description(path: str) -> str:
    """exe 的「文件说明」(没有就退回产品名)。取不到返回 ""。

    结果按路径缓存 —— 列表每 1.5 秒重建一次,每次都读磁盘会明显拖慢枚举。
    """
    if not path:
        return ""
    key = path.lower()
    if key in _DESC_CACHE:
        return _DESC_CACHE[key]
    info = _read_version_strings(path)
    text = " ".join((info.get("FileDescription")
                     or info.get("ProductName") or "").split())
    if len(_DESC_CACHE) >= _DESC_CACHE_MAX:
        _DESC_CACHE.clear()
    _DESC_CACHE[key] = text
    return text


def clear_description_cache() -> None:
    _DESC_CACHE.clear()


# ---------------------------------------------------------------- 鼠标侧键
# 为什么用低级钩子(WH_MOUSE_LL)而不是 RegisterHotKey:
# RegisterHotKey 只认键盘虚拟键码,压根没有"鼠标侧键"这个概念。想接管
# XBUTTON1/2 只有两条路 —— Raw Input(要建隐藏窗口接收 WM_INPUT,还得
# 抢注册)或者低级鼠标钩子。钩子更简单,而且能**决定是否放行**。
#
# 代价:装了钩子之后每个鼠标事件都会进我们的回调。回调里必须第一时间
# 用纯比较挡掉绝大多数事件(见 hotkeys.py 的 _hook_proc),不然 1000Hz
# 的游戏鼠标会把 Python 回调打满。
WH_MOUSE_LL = 14
HC_ACTION = 0
WM_XBUTTONDOWN = 0x020B
WM_XBUTTONUP = 0x020C
XBUTTON1 = 0x0001
XBUTTON2 = 0x0002

# SetWindowsHookExW / UnhookWindowsHookEx 的签名必须显式声明:
# 钩子句柄(HHOOK)在 64 位下是指针,按默认 int 返回会被截断成 32 位,
# 之后 Unhook 传进去就是无效句柄 —— 表现为"钩子卸载不掉,一直占着"。
SetWindowsHookExW = user32.SetWindowsHookExW
SetWindowsHookExW.argtypes = [ctypes.c_int, ctypes.c_void_p,
                              wintypes.HINSTANCE, wintypes.DWORD]
SetWindowsHookExW.restype = ctypes.c_void_p

UnhookWindowsHookEx = user32.UnhookWindowsHookEx
UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
UnhookWindowsHookEx.restype = wintypes.BOOL

CallNextHookEx = user32.CallNextHookEx
CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int,
                           wintypes.WPARAM, wintypes.LPARAM]
CallNextHookEx.restype = ctypes.c_ssize_t


# ---------------------------------------------------------------- 键盘"旁听"
# 纯 Shift 组合(Shift+Enter 换行、Shift+字母大写)和单个 F 键,用户明确要求
# 可以拿来当热键 —— 但 `RegisterHotKey` 是**系统层截获**,注册成功原程序就
# 再也收不到那个键。想做到"两个都触发",只能不走 RegisterHotKey,改用
# `WH_KEYBOARD_LL` 旁听:看到就发信号,然后**无条件放行**给下面的程序。
#
# 代价:这个钩子挂在全系统的键盘输入通路上,回调必须立即返回。所以回调里
# 只有几次整数比较 + 一个字典查找,绝不碰文件、锁、阻塞调用。
WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105


class MSLLHOOKSTRUCT(ctypes.Structure):
    """低级鼠标钩子回调里的 lParam 指过来的结构。"""
    _fields_ = [
        ("pt", POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


def xbutton_of(lparam: int) -> int:
    """从钩子的 lParam 里取出是哪个侧键;不是 XBUTTON 消息返回 0。

    侧键编号藏在 mouseData 的**高 16 位**(低 16 位是滚轮增量,别搞混)。
    """
    data = ctypes.cast(lparam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
    n = (int(data.mouseData) >> 16) & 0xFFFF
    return n if n in (XBUTTON1, XBUTTON2) else 0


class KBDLLHOOKSTRUCT(ctypes.Structure):
    """低级键盘钩子回调里的 lParam 指过来的结构。"""
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


def kb_vk_of(lparam: int) -> int:
    """钩子事件里的虚拟键码。

    注意这里给的是**具体键**:左 Shift 是 `VK_LSHIFT(0xA0)` 而不是
    `VK_SHIFT(0x10)`;修饰键必须先归一化再和配置里的位掩码比。
    """
    kb = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
    return int(kb.vkCode)


# 鼠标捕获的应急释放。
#
# **为什么必须直接调 Win32,而不是 Qt 的 `QWidget.releaseMouse()`**:
# `releaseMouse()` 只释放通过 `grabMouse()` 拿到的**显式**捕获。
# 真正卡住用户鼠标的是平台层的**隐式** SetCapture(Qt 在收到任何按下时
# 自己调的那个),它只认 `ReleaseCapture`。
#
# 不释放会怎样:所有鼠标消息都发给本进程的某个窗口,用户点桌面、点任务
# 管理器全都没反应,只剩下那个窗口还能点 —— 看着就像"电脑鼠标坏了"。
ReleaseCapture = user32.ReleaseCapture
ReleaseCapture.argtypes = []
ReleaseCapture.restype = wintypes.BOOL

# 当前线程正持有鼠标捕获的窗口句柄;没有捕获返回 0。
#
# 判"捕获是不是泄漏了",这个比问 Qt 准:Qt 的 `mouseButtons()` 可能已经
# 自己清干净了,而系统层的 SetCapture 还挂着 —— 那种情况下 Qt 看起来一切
# 正常,用户却点哪都没反应。
GetCapture_ = user32.GetCapture
GetCapture_.argtypes = []
GetCapture_.restype = wintypes.HWND

# 物理按键的真实状态。用来判断"Qt 说按着、系统说没按"这种卡死。
# 顺序:左、右、中、侧键1、侧键2
_MOUSE_BUTTON_VKS = (0x01, 0x02, 0x04, 0x05, 0x06)
GetAsyncKeyState = user32.GetAsyncKeyState
GetAsyncKeyState.argtypes = [ctypes.c_int]
GetAsyncKeyState.restype = ctypes.c_short


def any_mouse_button_physically_down() -> bool:
    """有没有任何一个鼠标按键**真的**被按着(问系统,不问 Qt)。"""
    return any(GetAsyncKeyState(vk) & 0x8000 for vk in _MOUSE_BUTTON_VKS)
