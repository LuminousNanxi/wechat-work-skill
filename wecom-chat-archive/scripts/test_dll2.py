import os
import ctypes
from ctypes.wintypes import HMODULE, LPCWSTR

# 定义 LoadLibraryExW
kernel32 = ctypes.windll.kernel32
LoadLibraryExW = kernel32.LoadLibraryExW
LoadLibraryExW.argtypes = [LPCWSTR, ctypes.c_void_p, ctypes.c_uint]
LoadLibraryExW.restype = HMODULE

# 定义标志
LOAD_WITH_ALTERED_SEARCH_PATH = 0x00000008

dll_path = r'C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\WeWorkFinanceSdk.dll'

print(f'尝试用 LoadLibraryExW 加载...')
handle = LoadLibraryExW(dll_path, None, LOAD_WITH_ALTERED_SEARCH_PATH)

if handle:
    print(f'✅ 成功！句柄: {handle}')
    # 可以尝试用这个句柄创建 ctypes.CDLL
else:
    error = ctypes.GetLastError()
    print(f'❌ 失败！错误码: {error}')
    # 错误码解释
    if error == 126:
        print('错误 126: 模块未找到（可能是依赖项缺失）')
    elif error == 193:
        print('错误 193: 不是有效的 Win32 应用程序（可能是 32/64 位不匹配）')
    else:
        print(f'Windows 错误码: {error}')
