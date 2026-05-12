"""设备详情视图 —— 服务树 + 数据面板"""
import customtkinter as ctk
from ble_backend.scanner import BleDevice
from ble_backend.device import BleService, BleCharacteristic
from .widgets import ServiceFrame, CharacteristicRow
from .data_panel import DataPanel


class DetailView(ctk.CTkFrame):
    """设备详情视图。左侧：连接信息 + 服务树；右侧：数据面板"""

    def __init__(self, parent, on_back=None, on_disconnect=None, on_read=None, on_write=None, on_subscribe=None, on_unsubscribe=None, on_export_log=None):
        super().__init__(parent, fg_color="transparent")
        self._on_back = on_back
        self._on_disconnect = on_disconnect
        self._on_export_log = on_export_log
        self._build_navbar()
        self._build_body(on_read, on_write, on_subscribe, on_unsubscribe)

    def _build_navbar(self):
        nav = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=0, height=48)
        nav.pack(fill="x")
        self._back_btn = ctk.CTkButton(nav, text="← 返回扫描", font=ctk.CTkFont(size=12), width=100, fg_color="transparent", border_width=1, border_color="#555555", hover_color="#333333", command=self._on_back)
        self._back_btn.pack(side="left", padx=12, pady=8)
        self._device_info_label = ctk.CTkLabel(nav, text="", font=ctk.CTkFont(size=14, weight="bold"))
        self._device_info_label.pack(side="left", padx=12, pady=8)
        self._disconnect_btn = ctk.CTkButton(nav, text="断开", width=70, fg_color="#C62828", hover_color="#B71C1C", command=self._on_disconnect)
        self._disconnect_btn.pack(side="right", padx=12, pady=8)
        self._status_indicator = ctk.CTkLabel(nav, text="● 已连接", font=ctk.CTkFont(size=12), text_color="#4CAF50")
        self._status_indicator.pack(side="right", padx=(0, 12))

    def _build_body(self, on_read, on_write, on_subscribe, on_unsubscribe):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        left_panel = ctk.CTkFrame(body, fg_color="#141414", corner_radius=0, width=340)
        left_panel.pack(side="left", fill="both")
        left_panel.pack_propagate(False)
        self._conn_info = ctk.CTkFrame(left_panel, fg_color="#1E1E1E", corner_radius=0, height=36)
        self._conn_info.pack(fill="x")
        self._conn_info_label = ctk.CTkLabel(self._conn_info, text="", font=ctk.CTkFont(size=11), text_color="#AAAAAA")
        self._conn_info_label.pack(padx=10, pady=6)
        self._service_tree = ctk.CTkScrollableFrame(left_panel, fg_color="transparent")
        self._service_tree.pack(fill="both", expand=True, padx=4, pady=4)
        self._service_frames: list[ServiceFrame] = []
        self._char_rows: list[CharacteristicRow] = []
        self.data_panel = DataPanel(body, on_read=on_read, on_write=on_write, on_subscribe=on_subscribe, on_unsubscribe=on_unsubscribe, on_export_log=on_export_log)
        self.data_panel.pack(side="right", fill="both", expand=True)

    def set_device(self, device: BleDevice):
        self._device_info_label.configure(text=f"{device.name}  |  {device.mac}")

    def set_connection_params(self, params: dict):
        interval = params.get("connection_interval", "?")
        latency = params.get("connection_latency", "?")
        timeout = params.get("connection_timeout", "?")
        mtu = params.get("mtu", "?")
        self._conn_info_label.configure(text=f"连接间隔: {interval}ms · 延迟: {latency} · 超时: {timeout}ms · MTU: {mtu}")

    def set_services(self, services: list[BleService]):
        for f in self._service_frames:
            f.destroy()
        self._service_frames.clear()
        self._char_rows.clear()

        def _on_char_clicked(char: BleCharacteristic):
            self.data_panel.set_characteristic(char)

        for svc in services:
            svc_frame = ServiceFrame(self._service_tree, svc)
            svc_frame.pack(fill="x", pady=2)
            self._service_frames.append(svc_frame)
            for ch in svc.characteristics:
                char_row = CharacteristicRow(svc_frame._content, ch, on_selected=_on_char_clicked)
                char_row.pack(fill="x", pady=1, padx=4)
                self._char_rows.append(char_row)
            svc_frame._content.pack_forget()

    def set_connected_state(self, connected: bool):
        if connected:
            self._status_indicator.configure(text="● 已连接", text_color="#4CAF50")
        else:
            self._status_indicator.configure(text="● 已断开", text_color="#F44336")

    def populate_characteristic_names(self, names_map: dict[str, str]):
        for row in self._char_rows:
            uuid = row.characteristic.uuid
            if uuid in names_map:
                row.characteristic.name = names_map[uuid]
