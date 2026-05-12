"""BLE 后端统一异常体系"""

class BleError(Exception):
    """所有 BLE 异常的基类"""
    pass

class AdapterError(BleError):
    """蓝牙适配器不可用或未开启"""
    pass

class ConnectionError(BleError):
    """设备连接失败或意外断开"""
    pass

class DiscoveryError(BleError):
    """服务/特征发现失败"""
    pass

class GattError(BleError):
    """GATT 读写/订阅操作失败"""
    pass
