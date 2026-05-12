"""BLE 设备连接、断开与服务发现"""
import asyncio
from dataclasses import dataclass, field
from typing import Callable
from winrt.windows.devices.bluetooth import (
    BluetoothLEDevice,
    BluetoothConnectionStatus,
    BluetoothCacheMode,
    BluetoothAddressType,
)
from winrt.windows.devices.bluetooth.genericattributeprofile import (
    GattDeviceService,
    GattCharacteristic,
    GattCharacteristicProperties,
    GattCommunicationStatus,
)
from .exceptions import ConnectionError, DiscoveryError


@dataclass
class BleCharacteristic:
    """特征值数据对象"""
    uuid: str
    name: str = ""
    properties: list[str] = field(default_factory=list)
    handle: object = None

    @property
    def can_read(self) -> bool:
        return "read" in self.properties

    @property
    def can_write(self) -> bool:
        return "write" in self.properties or "write_without_response" in self.properties

    @property
    def can_notify(self) -> bool:
        return "notify" in self.properties

    @property
    def can_indicate(self) -> bool:
        return "indicate" in self.properties


@dataclass
class BleService:
    """BLE 服务数据对象"""
    uuid: str
    name: str = ""
    characteristics: list[BleCharacteristic] = field(default_factory=list)
    handle: object = None


ConnectionCallback = Callable[[str, str | None], None]


class BleDeviceConnection:
    """管理单个 BLE 设备的连接与发现"""

    def __init__(self, on_status_change: ConnectionCallback | None = None):
        self._device: BluetoothLEDevice | None = None
        self._services: list[BleService] = []
        self._on_status_change = on_status_change
        self._is_connected = False
        self._connection_params: dict = {}

    @property
    def is_connected(self) -> bool:
        return self._is_connected

    @property
    def services(self) -> list[BleService]:
        return self._services

    @property
    def connection_params(self) -> dict:
        return dict(self._connection_params)

    async def connect(self, mac: str, address_type: int = 0) -> list[BleService]:
        """连接设备并发现服务。address_type: 0=public, 1=random (BluetoothAddressType)"""
        mac_int = self._mac_to_int(mac)
        addr_type = BluetoothAddressType(address_type) if address_type else BluetoothAddressType.PUBLIC
        try:
            self._device = await BluetoothLEDevice.from_bluetooth_address_async(mac_int, addr_type)
        except Exception as e:
            raise ConnectionError(f"无法连接设备 {mac}: {e}")
        if self._device is None:
            raise ConnectionError(f"未找到设备 {mac}")
        self._device.add_connection_status_changed(self._on_connection_changed)
        self._is_connected = True
        self._connection_params = {
            "connection_interval": 30,
            "connection_latency": 0,
            "connection_timeout": 400,
        }
        if self._on_status_change:
            self._on_status_change("connected", None)
        services = await self._discover_services()
        return services

    async def disconnect(self):
        if self._device:
            try:
                self._device.remove_connection_status_changed(self._on_connection_changed)
            except Exception:
                pass
            self._device.dispose()
            self._device = None
        self._is_connected = False
        self._services.clear()
        if self._on_status_change:
            self._on_status_change("disconnected", "主动断开")

    async def _discover_services(self) -> list[BleService]:
        if not self._device:
            raise DiscoveryError("设备未连接")
        self._services.clear()
        try:
            result = await self._device.get_gatt_services_async(BluetoothCacheMode.UNCACHED)
        except Exception as e:
            raise DiscoveryError(f"服务发现失败: {e}")
        if result.status != GattCommunicationStatus.SUCCESS:
            raise DiscoveryError(f"服务发现通信失败: {result.status}")
        for svc in result.services:
            service = await self._parse_service(svc)
            self._services.append(service)
        return self._services

    async def _parse_service(self, svc: GattDeviceService) -> BleService:
        uuid = svc.uuid.to_string().lower() if svc.uuid else ""
        service = BleService(uuid=uuid, handle=svc)
        try:
            chars_result = await svc.get_characteristics_async(BluetoothCacheMode.UNCACHED)
            if chars_result.status == GattCommunicationStatus.SUCCESS:
                for ch in chars_result.characteristics:
                    characteristic = self._parse_characteristic(ch)
                    service.characteristics.append(characteristic)
        except Exception:
            pass
        return service

    @staticmethod
    def _parse_characteristic(ch: GattCharacteristic) -> BleCharacteristic:
        uuid = ch.uuid.to_string().lower() if ch.uuid else ""
        props = _decode_properties(ch.characteristic_properties)
        return BleCharacteristic(uuid=uuid, properties=props, handle=ch)

    def _on_connection_changed(self, sender, args):
        if args == BluetoothConnectionStatus.DISCONNECTED:
            self._is_connected = False
            if self._on_status_change:
                self._on_status_change("disconnected", "远端设备断开")

    @staticmethod
    def _mac_to_int(mac: str) -> int:
        return int(mac.replace(":", "").replace("-", ""), 16)


def _decode_properties(flags) -> list[str]:
    props = []
    if not flags:
        return props
    mapping = {
        GattCharacteristicProperties.BROADCAST: "broadcast",
        GattCharacteristicProperties.READ: "read",
        GattCharacteristicProperties.WRITE_WITHOUT_RESPONSE: "write_without_response",
        GattCharacteristicProperties.WRITE: "write",
        GattCharacteristicProperties.NOTIFY: "notify",
        GattCharacteristicProperties.INDICATE: "indicate",
        GattCharacteristicProperties.AUTHENTICATED_SIGNED_WRITES: "signed_write",
    }
    for flag, name in mapping.items():
        if flags & flag:
            props.append(name)
    return props
