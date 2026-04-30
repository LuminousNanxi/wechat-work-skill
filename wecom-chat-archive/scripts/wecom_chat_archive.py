"""
企业微信会话内容存档 Python 接口
需要：Windows SDK (sdk_win_v3.zip) 中的 WeWorkFinanceSdk.dll
"""

import ctypes
import json
import base64
import os
import datetime
from typing import Optional, List, Dict, Any

class Slice_t(ctypes.Structure):
    """SDK 返回数据的结构体"""
    _fields_ = [
        ("buf", ctypes.c_char_p),
        ("len", ctypes.c_uint),
    ]

class WeWorkFinanceSdk_t(ctypes.Structure):
    """SDK 对象"""
    _fields_ = []

class WeComChatArchive:
    """
    企业微信会话内容存档接口封装
    使用前需从官方下载 SDK: https://wwcdn.weixin.qq.com/node/wework/images/sdk_win_v3.zip
    """
    
    def __init__(self, dll_path: str = None):
        if dll_path is None:
            # 自动查找 DLL（与脚本同目录）
            script_dir = os.path.dirname(os.path.abspath(__file__))
            dll_path = os.path.join(script_dir, "WeWorkFinanceSdk.dll")
        
        # Windows 上添加 DLL 搜索路径（Python 3.8+ 需要保持引用）
        dll_dir = os.path.dirname(os.path.abspath(dll_path))
        if os.name == 'nt':
            self._dll_dir_handle = os.add_dll_directory(dll_dir)
        
        self._dll = ctypes.CDLL(dll_path)
        self._sdk = None
        self._setup_prototypes()
    
    def _setup_prototypes(self):
        """设置 DLL 函数原型"""
        self._dll.NewSdk.restype = ctypes.POINTER(WeWorkFinanceSdk_t)
        
        self._dll.Init.argtypes = [
            ctypes.POINTER(WeWorkFinanceSdk_t),
            ctypes.c_char_p,
            ctypes.c_char_p,
        ]
        self._dll.Init.restype = ctypes.c_int
        
        self._dll.GetChatData.argtypes = [
            ctypes.POINTER(WeWorkFinanceSdk_t),
            ctypes.c_ulonglong,
            ctypes.c_uint,
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.POINTER(Slice_t),
        ]
        self._dll.GetChatData.restype = ctypes.c_int
        
        self._dll.DecryptData.argtypes = [
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.POINTER(Slice_t),
        ]
        self._dll.DecryptData.restype = ctypes.c_int
    
    def init(self, corpid: str, secret: str) -> bool:
        """初始化 SDK"""
        self._sdk = self._dll.NewSdk()
        if not self._sdk:
            raise RuntimeError("创建 SDK 对象失败")
        
        ret = self._dll.Init(
            self._sdk,
            corpid.encode('utf-8'),
            secret.encode('utf-8'),
        )
        if ret != 0:
            raise RuntimeError(f"SDK 初始化失败，错误码: {ret}")
        return True
    
    def get_chat_data(
        self,
        seq: int = 0,
        limit: int = 1000,
        proxy: str = "",
        passwd: str = "",
        timeout: int = 30,
    ) -> Optional[Dict[str, Any]]:
        """拉取会话记录"""
        if not self._sdk:
            raise RuntimeError("请先调用 init() 初始化 SDK")
        
        chat_data = Slice_t()
        ret = self._dll.GetChatData(
            self._sdk,
            ctypes.c_ulonglong(seq),
            ctypes.c_uint(limit),
            proxy.encode('utf-8') if proxy else None,
            passwd.encode('utf-8') if passwd else None,
            ctypes.c_int(timeout),
            ctypes.byref(chat_data),
        )
        
        if ret != 0:
            print(f"GetChatData 失败，错误码: {ret}")
            return None
        
        if chat_data.buf and chat_data.len > 0:
            data = ctypes.string_at(chat_data.buf, chat_data.len)
            return json.loads(data.decode('utf-8'))
        return None
    
    def decrypt_data(self, encrypt_key: str, encrypt_msg: str) -> Optional[str]:
        """解密单条消息"""
        msg = Slice_t()
        ret = self._dll.DecryptData(
            encrypt_key.encode('utf-8'),
            encrypt_msg.encode('utf-8'),
            ctypes.byref(msg),
        )
        
        if ret != 0:
            print(f"DecryptData 失败，错误码: {ret}")
            return None
        
        if msg.buf and msg.len > 0:
            data = ctypes.string_at(msg.buf, msg.len)
            return data.decode('utf-8')
        return None
    
    def get_and_decrypt_messages(
        self,
        seq: int = 0,
        limit: int = 1000,
        private_key_pem: str = None,
    ) -> List[Dict[str, Any]]:
        """拉取并解密消息（完整流程）"""
        from Crypto.PublicKey import RSA
        from Crypto.Cipher import PKCS1_v1_5
        
        if not private_key_pem:
            raise ValueError("需要提供 RSA 私钥（PEM格式）来解密 encrypt_random_key")
        
        private_key = RSA.import_key(private_key_pem)
        cipher = PKCS1_v1_5.new(private_key)
        
        raw_data = self.get_chat_data(seq, limit)
        if not raw_data or 'chatdata' not in raw_data:
            return []
        
        decrypted_messages = []
        for item in raw_data['chatdata']:
            try:
                enc_key_b64 = item.get('encrypt_random_key', '')
                enc_key_bytes = base64.b64decode(enc_key_b64)
                
                sentinel = None
                decrypt_key = cipher.decrypt(enc_key_bytes, sentinel)
                
                if not decrypt_key:
                    print(f"RSA 解密失败，消息 seq: {item.get('seq')}")
                    continue
                
                encrypt_msg = item.get('encrypt_chat_msg', '')
                plain_text = self.decrypt_data(
                    decrypt_key.decode('utf-8'),
                    encrypt_msg,
                )
                
                if plain_text:
                    msg_obj = json.loads(plain_text)
                    # 修复：直接访问 seq，如果不存在则用 0
                    msg_obj['_seq'] = item['seq'] if 'seq' in item else 0
                    msg_obj['_msgid'] = item.get('msgid', '')
                    decrypted_messages.append(msg_obj)
                
            except Exception as e:
                print(f"处理消息失败: {e}, seq: {item.get('seq')}")
                continue
        
        return decrypted_messages


def load_config(config_path: str = "config.json"):
    """加载配置文件"""
    import os
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_private_key(key_path: str = "private_key.pem"):
    """加载 RSA 私钥"""
    with open(key_path, 'r', encoding='utf-8') as f:
        return f.read()

if __name__ == "__main__":
    import sys
    
    config = load_config()
    private_key = load_private_key(config.get('private_key_path', 'private_key.pem'))
    
    archive = WeComChatArchive(dll_path="./WeWorkFinanceSdk.dll")
    archive.init(config['corpid'], config['secret'])
    
    seq = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    
    messages = archive.get_and_decrypt_messages(
        seq=seq,
        limit=limit,
        private_key_pem=private_key,
    )
    
    # 生成带时间戳的文件名
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    save_dir = r"C:\Users\Administrator\.openclaw\workspace\wecom_logs"
    os.makedirs(save_dir, exist_ok=True)
    filename = f"wecom_chats_{timestamp}.json"
    save_path = os.path.join(save_dir, filename)
    
    # 保存到文件
    with open(save_path, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    
    # 同时输出到标准输出（保留兼容性）
    print(json.dumps(messages, ensure_ascii=False, indent=2))
    print(f"已保存到: {save_path}", file=sys.stderr)
