"""BLE 设备扫描器"""
import asyncio
import time
from dataclasses import dataclass, field
from typing import Callable
from winrt.windows.devices.bluetooth.advertisement import (
    BluetoothLEAdvertisementWatcher,
    BluetoothLEAdvertisementReceivedEventArgs,
    BluetoothLEScanningMode,
    BluetoothLEAdvertisementType,
    BluetoothLEAdvertisement,
)
from winrt.windows.devices.bluetooth import BluetoothAddressType


@dataclass
class BleDevice:
    """扫描到的 BLE 设备信息"""
    name: str = ""
    mac: str = ""
    rssi: int = 0
    is_connectable: bool = False
    is_bonded: bool = False
    address_type: str = "public"
    address_type_value: int = 0          # raw BluetoothAddressType enum value for connection
    service_uuids: list[str] = field(default_factory=list)
    manufacturer_data: bytes | None = None
    raw_advertisement: bytes | None = None
    first_seen: float = 0.0
    last_seen: float = 0.0

    def __hash__(self):
        return hash(self.mac)

    def __eq__(self, other):
        return isinstance(other, BleDevice) and self.mac == other.mac


DeviceCallback = Callable[[BleDevice], None]


class BleScanner:
    """BLE 设备扫描器，基于 BluetoothLEAdvertisementWatcher"""

    def __init__(self, on_device_found: DeviceCallback | None = None):
        self._watcher: BluetoothLEAdvertisementWatcher | None = None
        self._devices: dict[str, BleDevice] = {}
        self._on_device_found = on_device_found
        self._is_scanning = False
        self._start_time = 0.0
        self._rssi_threshold: int | None = None
        self._name_filter: str | None = None

    @property
    def is_scanning(self) -> bool:
        return self._is_scanning

    @property
    def devices(self) -> list[BleDevice]:
        return sorted(self._devices.values(), key=lambda d: d.rssi, reverse=True)

    @property
    def elapsed_seconds(self) -> float:
        if not self._is_scanning:
            return 0.0
        return time.time() - self._start_time

    def set_rssi_threshold(self, threshold: int | None):
        self._rssi_threshold = threshold

    def set_name_filter(self, keyword: str | None):
        self._name_filter = keyword.lower() if keyword else None

    def start(self):
        if self._is_scanning:
            return
        self._devices.clear()
        self._is_scanning = True
        self._start_time = time.time()
        self._watcher = BluetoothLEAdvertisementWatcher()
        self._watcher.scanning_mode = BluetoothLEScanningMode.ACTIVE
        self._watcher.add_received(self._on_received)
        self._watcher.start()

    def stop(self):
        if not self._is_scanning:
            return
        self._is_scanning = False
        if self._watcher:
            self._watcher.stop()
            self._watcher.remove_received(self._on_received)
            self._watcher = None

    def _on_received(self, sender, args: BluetoothLEAdvertisementReceivedEventArgs):
        if not self._is_scanning:
            return
        rssi = args.raw_signal_strength_in_dbm
        if self._rssi_threshold is not None and rssi < self._rssi_threshold:
            return
        mac = self._format_mac(args.bluetooth_address)
        now = time.time()
        if mac in self._devices:
            existing = self._devices[mac]
            existing.rssi = rssi
            existing.last_seen = now
            self._update_service_uuids(existing, args.advertisement)
            if self._on_device_found:
                self._on_device_found(existing)
            return
        device = self._parse_device(args, mac, now)
        if self._name_filter and self._name_filter not in device.name.lower():
            return
        self._devices[mac] = device
        if self._on_device_found:
            self._on_device_found(device)

    def _parse_device(self, args, mac: str, now: float) -> BleDevice:
        ad = args.advertisement
        name = ad.local_name or "Unknown"
        device = BleDevice(
            name=name, mac=mac, rssi=args.raw_signal_strength_in_dbm,
            is_connectable=args.advertisement_type != BluetoothLEAdvertisementType.NON_CONNECTABLE_UNDIRECTED,
            address_type="random" if args.bluetooth_address_type == BluetoothAddressType.RANDOM else "public",
            address_type_value=int(args.bluetooth_address_type) if args.bluetooth_address_type else 0,
            first_seen=now, last_seen=now,
            raw_advertisement=bytes(ad.raw_data) if hasattr(ad, 'raw_data') else None,
        )
        self._update_service_uuids(device, ad)
        self._update_manufacturer_data(device, ad)
        return device

    def _update_service_uuids(self, device: BleDevice, ad: BluetoothLEAdvertisement):
        uuids = []
        if ad.service_uuids:
            for u in ad.service_uuids:
                uuids.append(u.to_string())
        if uuids:
            device.service_uuids = uuids

    def _update_manufacturer_data(self, device: BleDevice, ad: BluetoothLEAdvertisement):
        if ad.manufacturer_data and ad.manufacturer_data.size > 0:
            data = ad.manufacturer_data[0]
            raw = bytes(data.data) if data.data else None
            if raw:
                device.manufacturer_data = raw

    @staticmethod
    def _format_mac(bluetooth_address: int) -> str:
        return ":".join(f"{(bluetooth_address >> (i * 8)) & 0xFF:02X}" for i in range(5, -1, -1))
