import os
import ctypes

# 使用纯 ASCII，避免编码问题
dll_path = r'C:\Users\Administrator\AppData\Local\Programs\Python\Python312\WeWorkFinanceSdk.dll'

print('Testing DLL load...')
print(f'DLL path: {dll_path}')
print(f'DLL exists: {os.path.exists(dll_path)}')

try:
    # 尝试加载
    dll = ctypes.CDLL(dll_path)
    print('SUCCESS! DLL loaded.')
    print(f'Handle: {dll._handle}')
except Exception as e:
    print(f'FAILED: {e}')
    
    # 尝试用 winmode=0
    try:
        print('Trying winmode=0...')
        dll = ctypes.CDLL(dll_path, winmode=0)
        print('SUCCESS with winmode=0!')
    except Exception as e2:
        print(f'FAILED again: {e2}')
