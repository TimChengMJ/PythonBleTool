"""主应用窗口 —— 页面路由 + BLE 后端协调"""
import asyncio
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox

from config import (
    WINDOW_TITLE, WINDOW_WIDTH, WINDOW_HEIGHT,
    APPEARANCE_MODE, COLOR_THEME,
    STANDARD_SERVICE_NAMES, STANDARD_CHAR_NAMES,
)
from ble_backend.adapter import AdapterManager
from ble_backend.scanner import BleScanner, BleDevice
from ble_backend.device import BleDeviceConnection, BleCharacteristic
from ble_backend.gatt import GattOperator
from ble_backend.exceptions import BleError

from .scan_view import ScanView
from .detail_view import DetailView


class BleApp(ctk.CTk):
    """主应用类"""

    def __init__(self):
        super().__init__()
        self.title(WINDOW_TITLE)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(700, 500)
        ctk.set_appearance_mode(APPEARANCE_MODE)
        ctk.set_default_color_theme(COLOR_THEME)

        self._adapter = AdapterManager()
        self._scanner: BleScanner | None = None
        self._connection: BleDeviceConnection | None = None
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

        self._scan_view: ScanView | None = None
        self._detail_view: DetailView | None = None
        self._connected_device: BleDevice | None = None

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._show_scan_view()

    def _run_loop(self):
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _run_async(self, coro, callback=None):
        async def _wrapper():
            try:
                result = await coro
                if callback:
                    self.after(0, callback, result, None)
            except Exception as e:
                if callback:
                    self.after(0, callback, None, e)
        asyncio.run_coroutine_threadsafe(_wrapper(), self._loop)

    # ---- Page routing ----

    def _show_scan_view(self):
        if self._detail_view:
            self._detail_view.destroy()
            self._detail_view = None
        self._scan_view = ScanView(
            self,
            on_start_scan=self._on_start_scan,
            on_stop_scan=self._on_stop_scan,
            on_device_click=self._on_device_click,
            on_device_double_click=self._on_device_double_click,
            on_connect=self._on_device_double_click,
        )
        self._scan_view.pack(fill="both", expand=True)

        # Detect adapter name
        async def _detect():
            try:
                adapter = await self._adapter.get_default()
                return adapter.bluetooth_address
            except Exception:
                return None
        def _set_name(result, error):
            if error or result is None:
                self._scan_view.set_adapter_name("Not detected")
            else:
                self._scan_view.set_adapter_name(f"BtAddr 0x{result:X}")
        self._run_async(_detect(), _set_name)

    def _show_detail_view(self):
        if self._scan_view:
            self._scan_view.destroy()
            self._scan_view = None
        self._detail_view = DetailView(
            self,
            on_back=self._on_back_to_scan,
            on_disconnect=self._on_disconnect,
            on_read=self._on_read,
            on_write=self._on_write,
            on_subscribe=self._on_subscribe,
            on_unsubscribe=self._on_unsubscribe,
            on_export_log=self._on_export_log,
        )
        self._detail_view.pack(fill="both", expand=True)

    # ---- Scanning ----

    def _on_start_scan(self):
        self._scanner = BleScanner(on_device_found=self._on_device_found)
        threshold = self._scan_view.get_rssi_threshold() if self._scan_view else None
        self._scanner.set_rssi_threshold(threshold)
        self._scanner.start()
        if self._scan_view:
            self._scan_view.set_scanning_state(True)

    def _on_stop_scan(self):
        if self._scanner:
            self._scanner.stop()
            self._scanner = None
        if self._scan_view:
            self._scan_view.set_scanning_state(False)

    def _on_device_found(self, device: BleDevice):
        self.after(0, lambda: self._scan_view.update_device(device) if self._scan_view else None)

    # ---- Device interaction ----

    def _on_device_click(self, device: BleDevice):
        if self._scan_view:
            self._scan_view.set_selected_device(device.mac)
            services = ", ".join(f"0x{s[4:8].upper()}" for s in device.service_uuids[:4]) if device.service_uuids else "无"
            self._scan_view.update_status(f"{device.name} | {device.mac} | {device.rssi} dBm | 服务: {services}")

    def _on_device_double_click(self, device: BleDevice):
        if not device.is_connectable:
            messagebox.showinfo("Cannot connect", "This device is not connectable")
            return
        if self._scan_view:
            self._scan_view.set_connecting(True)
        if self._scanner:
            self._scanner.stop()
        self._show_detail_view()
        self._detail_view.set_device(device)
        self._detail_view.set_connected_state(True)
        self._detail_view.set_connecting(True)
        self._connected_device = device
        self._connection = BleDeviceConnection(on_status_change=self._on_connection_status_change)

        async def _connect():
            services = await self._connection.connect(device.mac, device.address_type_value)
            return services

        def _on_connected(services, error):
            self._detail_view.set_connecting(False)
            if error:
                messagebox.showerror("连接失败", f"{error}")
                self._on_back_to_scan()
                return
            if services is None or len(services) == 0:
                messagebox.showwarning("警告", "连接成功但未发现任何服务")
                return
            for svc in services:
                svc.name = STANDARD_SERVICE_NAMES.get(svc.uuid, "")
                for ch in svc.characteristics:
                    ch.name = STANDARD_CHAR_NAMES.get(ch.uuid, "")
            self._detail_view.set_services(services)
            self._detail_view.set_connection_params(self._connection.connection_params)

        self._run_async(_connect(), _on_connected)

    # ---- Connection status ----

    def _on_connection_status_change(self, status: str, reason: str | None):
        self.after(0, lambda: self._handle_status(status, reason))

    def _handle_status(self, status: str, reason: str | None):
        if status == "disconnected":
            if self._detail_view:
                self._detail_view.set_connected_state(False)
            messagebox.showwarning("连接断开", reason or "设备已断开连接")

    # ---- GATT operations ----

    def _on_read(self, char: BleCharacteristic):
        async def _read():
            return await GattOperator.read(char.handle)
        def _done(data, error):
            if error:
                messagebox.showerror("读取失败", str(error))
                return
            self._detail_view.data_panel.show_read_value(data)
        self._run_async(_read(), _done)

    def _on_write(self, char: BleCharacteristic, data: bytes, with_response: bool):
        async def _write():
            await GattOperator.write(char.handle, data, with_response)
        def _done(result, error):
            if error:
                messagebox.showerror("写入失败", str(error))
        self._run_async(_write(), _done)

    def _on_subscribe(self, char: BleCharacteristic):
        def _on_notify(data: bytes):
            self.after(0, lambda: self._detail_view.data_panel.append_notify_log(data, "NTF"))
        async def _subscribe():
            await GattOperator.subscribe(char.handle, _on_notify)
        def _done(result, error):
            if error:
                messagebox.showerror("订阅失败", str(error))
                return
            self._detail_view.data_panel.set_subscribed_state(True)
        self._run_async(_subscribe(), _done)

    def _on_unsubscribe(self, char: BleCharacteristic):
        async def _unsubscribe():
            await GattOperator.unsubscribe(char.handle)
        def _done(result, error):
            self._detail_view.data_panel.set_subscribed_state(False)
        self._run_async(_unsubscribe(), _done)

    # ---- Navigation ----

    def _on_back_to_scan(self):
        self._disconnect_and_cleanup()
        self._show_scan_view()

    def _on_disconnect(self):
        self._disconnect_and_cleanup()
        self._on_back_to_scan()

    def _disconnect_and_cleanup(self):
        if self._connection:
            async def _dc():
                await self._connection.disconnect()
            self._run_async(_dc(), None)
            self._connection = None
        self._connected_device = None

    # ---- Export log ----

    def _on_export_log(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text", "*.txt"), ("CSV", "*.csv")]
        )
        if not path:
            return
        log_text = self._detail_view.data_panel._log_textbox.get("1.0", "end-1c")
        with open(path, "w", encoding="utf-8") as f:
            f.write(log_text)
        messagebox.showinfo("导出", "日志已导出")

    # ---- Cleanup ----

    def _on_close(self):
        if self._scanner:
            self._scanner.stop()
        self._disconnect_and_cleanup()
        self._loop.call_soon_threadsafe(self._loop.stop)
        self.destroy()
