import zipfile
import os
import shutil

zip_path = r'C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\sdk_win_v3.zip'
extract_path = r'C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\temp_sdk'
dll_dest = r'C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\WeWorkFinanceSdk.dll'

print('开始解压...')
with zipfile.ZipFile(zip_path, 'r') as zip_ref:
    zip_ref.extractall(extract_path)
print('解压完成')

# 查找并复制 DLL
for root, dirs, files in os.walk(extract_path):
    for file in files:
        if file.lower() == 'weworkfinancesdk.dll':
            src = os.path.join(root, file)
            shutil.copy2(src, dll_dest)
            print(f'DLL 已复制到: {dll_dest}')
            break

# 清理临时目录
shutil.rmtree(extract_path, ignore_errors=True)
os.remove(zip_path)
print('清理完成')
print('步骤3完成！')
