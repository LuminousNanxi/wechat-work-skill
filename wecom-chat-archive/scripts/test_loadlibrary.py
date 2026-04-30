import ctypes
import os

# 使用 Windows API 直接加载
kernel32 = ctypes.windll.kernel32

# 定义参数类型
kernel32.LoadLibraryExW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_uint32]
kernel32.LoadLibraryExW.restype = ctypes.c_void_p

# 设置标志：从 DLL 目录搜索依赖
LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR = 0x00000100
LOAD_LIBRARY_SEARCH_DEFAULT_DIRS = 0x00001000

dll_path = r'C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\WeWorkFinanceSdk.dll'

print(f'Loading with LoadLibraryExW...')
print(f'DLL: {dll_path}')

# 尝试加载
handle = kernel32.LoadLibraryExW(
    dll_path,
    None,
    LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_DEFAULT_DIRS
)

if handle:
    print(f'SUCCESS! Handle: {hex(handle)}')
    
    # 尝试用 ctypes.CDLL 包装
    try:
        dll = ctypes.CDLL(dll_path, handle=handle)
        print('ctypes.CDLL created successfully!')
    except Exception as e:
        print(f'ctypes wrap failed: {e}')
else:
    error = kernel32.GetLastError()
    print(f'FAILED! Error code: {error}')
    
    # 常见错误码解释
    if error == 126:
        print('Error 126: Module not found (missing dependencies)')
    elif error == 193:
        print('Error 193: Not a valid Win32 application (32/64-bit mismatch)')
    elif error == 1114:
        print('Error 1114: DLL initialization failed')
    else:
        print(f'Windows error: {error}')
