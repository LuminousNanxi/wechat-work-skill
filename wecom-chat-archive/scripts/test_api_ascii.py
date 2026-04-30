import ctypes
import json
import os
from ctypes import Structure, c_char_p, c_uint, POINTER, c_ulonglong, c_int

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
print("Initializing SDK...")
print("corpid: " + config['corpid'])

sdk = dll.NewSdk()
ret = dll.Init(sdk, config['corpid'].encode('utf-8'), config['secret'].encode('utf-8'))
print("Init return value: " + str(ret))

if ret == 0:
    print("SDK initialized successfully!")
    
    # 尝试拉取数据
    print("\nFetching chat data...")
    chat_data = Slice_t()
    
    ret = dll.GetChatData(
        sdk,
        c_ulonglong(0),  # seq
        c_uint(1000),    # limit
        None,            # proxy
        None,            # passwd
        c_int(30),       # timeout
        ctypes.byref(chat_data)
    )
    
    print("GetChatData return value: " + str(ret))
    
    if ret == 0:
        if chat_data.buf and chat_data.len > 0:
            data = ctypes.string_at(chat_data.buf, chat_data.len)
            result = json.loads(data.decode('utf-8'))
            print("\nSuccess! Data received:")
            print(json.dumps(result, ensure_ascii=False, indent=2))
            
            # 检查是否有消息
            if 'chatdata' in result:
                print("\nMessage count: " + str(len(result['chatdata'])))
                if len(result['chatdata']) > 0:
                    print("First message seq: " + str(result['chatdata'][0].get('seq', 'N/A')))
        else:
            print("\nWarning: Return data is empty (buf is null or len=0)")
    else:
        print("\nGetChatData failed, error code: " + str(ret))
        if ret == -1:
            print("Error -1: Parameter error")
        elif ret == -2:
            print("Error -2: Network error")
        elif ret == -3:
            print("Error -3: Parse error")
        else:
            print("Unknown error code: " + str(ret))
else:
    print("SDK initialization failed, error code: " + str(ret))
    if ret == -1:
        print("Error -1: corpid or secret error")
    elif ret == -2:
        print("Error -2: Network error (cannot connect to WeCom)")
    elif ret == -3:
        print("Error -3: Parameter error")
    else:
        print("Unknown error code: " + str(ret))
