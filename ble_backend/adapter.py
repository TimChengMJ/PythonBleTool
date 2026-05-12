"""蓝牙适配器枚举与管理"""
import asyncio
from winrt.windows.devices.bluetooth import BluetoothAdapter
from .exceptions import AdapterError


class AdapterManager:
    """管理本地蓝牙适配器"""

    def __init__(self):
        self._adapter: BluetoothAdapter | None = None

    async def get_default(self) -> BluetoothAdapter:
        """获取默认适配器，失败抛 AdapterError"""
        if self._adapter is None:
            self._adapter = await BluetoothAdapter.get_default_async()
        if self._adapter is None:
            raise AdapterError("未找到蓝牙适配器，请确认蓝牙已开启")
        return self._adapter

    async def get_adapters(self) -> list[BluetoothAdapter]:
        """获取所有可用适配器列表"""
        adapter = await self.get_default()
        return [adapter] if adapter else []

    async def is_available(self) -> bool:
        """检查蓝牙是否可用"""
        adapter = await BluetoothAdapter.get_default_async()
        return adapter is not None

    async def get_radio(self):
        """获取适配器无线电状态"""
        adapter = await self.get_default()
        radio = await adapter.get_radio_async()
        return radio

    async def get_state(self) -> str:
        """返回适配器状态: 'on' | 'off' | 'unknown'"""
        try:
            radio = await self.get_radio()
            if radio is None:
                return "unknown"
            return "on" if radio.state == 1 else "off"  # RadioState.on == 1
        except Exception:
            return "unknown"

    @property
    def adapter(self) -> BluetoothAdapter | None:
        return self._adapter
