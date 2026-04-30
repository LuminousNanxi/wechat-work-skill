import os
import ctypes

dll_path = r'C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\WeWorkFinanceSdk.dll'
dll_dir = os.path.dirname(os.path.abspath(dll_path))

print(f'DLL路径: {dll_path}')
print(f'DLL目录: {dll_dir}')
print(f'DLL存在: {os.path.exists(dll_path)}')

# 检查依赖DLL
for f in os.listdir(dll_dir):
    if f.endswith('.dll'):
        print(f'  找到: {f}')

# 尝试添加目录
if os.name == 'nt':
    print(f'\n正在添加DLL搜索路径: {dll_dir}')
    handle = os.add_dll_directory(dll_dir)
    print('添加成功')

# 尝试加载
print(f'\n尝试加载DLL...')
try:
    dll = ctypes.CDLL(dll_path, winmode=0)
    print('✅ DLL加载成功！')
except Exception as e:
    print(f'❌ 加载失败: {e}')
