import ctypes
import json
import os
from ctypes import Structure, c_char_p, c_uint, POINTER, c_ulonglong, c_uint, c_char_p, c_int

# 加载 DLL
dll_path = r'C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\WeWorkFinanceSdk.dll'
dll_dir = os.path.dirname(os.path.abspath(dll_path))
if os.name == 'nt':
    os.add_dll_directory(dll_dir)

dll = ctypes.CDLL(dll_path)

# 定义结构体
class Slice_t(Structure):
    _fields_ = [("buf", c_char_p), ("len", c_uint)]

class WeWorkFinanceSdk_t(Structure):
    _fields_ = []

# 设置函数原型
dll.NewSdk.restype = POINTER(WeWorkFinanceSdk_t)
dll.Init.argtypes = [POINTER(WeWorkFinanceSdk_t), c_char_p, c_char_p]
dll.Init.restype = c_int

dll.GetChatData.argtypes = [POINTER(WeWorkFinanceSdk_t), c_ulonglong, c_uint, c_char_p, c_char_p, c_int, POINTER(Slice_t)]
dll.GetChatData.restype = c_int

# 读取配置
with open(r'C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\config.json') as f:
    config = json.load(f)

# 初始化
print(f"初始化 SDK...")
print(f"corpid: {config['corpid']}")

sdk = dll.NewSdk()
ret = dll.Init(sdk, config['corpid'].encode('utf-8'), config['secret'].encode('utf-8'))
print(f"Init 返回值: {ret}")

if ret == 0:
    print("✅ SDK 初始化成功！")
    
    # 尝试拉取数据
    print("\n正在拉取聊天记录...")
    chat_data = Slice_t()
    
    ret = dll.GetChatData(
        sdk,
        c_ulonglong(0),  # seq
        c_uint(1000),     # limit
        None,             # proxy
        None,             # passwd
        c_int(30),        # timeout
        ctypes.byref(chat_data)
    )
    
    print(f"GetChatData 返回值: {ret}")
    
    if ret == 0:
        if chat_data.buf and chat_data.len > 0:
            data = ctypes.string_at(chat_data.buf, chat_data.len)
            result = json.loads(data.decode('utf-8'))
            print(f"\n✅ 成功拉取数据！")
            print(f"返回的数据: {json.dumps(result, ensure_ascii=False, indent=2)}")
        else:
            print("\n⚠️ 返回数据为空")
    else:
        print(f"\n❌ GetChatData 失败，错误码: {ret}")
        # 错误码说明
        if ret == -1:
            print("错误 -1: 参数错误")
        elif ret == -2:
            print("错误 -2: 网络错误")
        elif ret == -3:
            print("错误 -3: 解析失败")
        else:
            print(f"未知错误码: {ret}")
else:
    print(f"❌ SDK 初始化失败，错误码: {ret}")
    if ret == -1:
        print("错误 -1: corpid 或 secret 错误")
    elif ret == -2:
        print("错误 -2: 网络错误（无法连接企业微信）")
    elif ret == -3:
        print("错误 -3: 参数错误")
    else:
        print(f"未知错误码: {ret}")
