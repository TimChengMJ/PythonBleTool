"""设备详情视图 —— 左服务树 + 右数据面板"""
import customtkinter as ctk
from ble_backend.scanner import BleDevice
from ble_backend.device import BleService, BleCharacteristic
from .widgets import ServiceFrame, CharacteristicRow
from .data_panel import DataPanel


class DetailView(ctk.CTkFrame):
    """设备详情页。左侧：连接信息 + 服务树；右侧：特征交互面板"""

    def __init__(self, parent,
                 on_back=None, on_disconnect=None,
                 on_read=None, on_write=None,
                 on_subscribe=None, on_unsubscribe=None,
                 on_export_log=None):
        super().__init__(parent, fg_color="#0F0F0F")
        self._on_back = on_back
        self._on_disconnect = on_disconnect

        self._build_navbar()
        self._build_conn_info()
        self._build_body(on_read, on_write, on_subscribe, on_unsubscribe, on_export_log)

    def _build_navbar(self):
        nav = ctk.CTkFrame(self, fg_color="#181818", corner_radius=0, height=48)
        nav.pack(fill="x")
        nav.pack_propagate(False)

        self._back_btn = ctk.CTkButton(nav, text="← 扫描", width=80, height=28,
                                       font=ctk.CTkFont(size=12),
                                       fg_color="transparent", border_width=1,
                                       border_color="#444444", hover_color="#2A2A2A",
                                       command=self._on_back)
        self._back_btn.pack(side="left", padx=10, pady=10)

        self._device_info_label = ctk.CTkLabel(nav, text="",
                                               font=ctk.CTkFont(size=14, weight="bold"),
                                               text_color="#FFFFFF")
        self._device_info_label.pack(side="left", padx=12, pady=10)

        self._status_indicator = ctk.CTkLabel(nav, text="● 已连接",
                                              font=ctk.CTkFont(size=11),
                                              text_color="#4CAF50")
        self._status_indicator.pack(side="right", padx=(0, 10))

        self._disconnect_btn = ctk.CTkButton(nav, text="断开", width=60, height=28,
                                              font=ctk.CTkFont(size=12),
                                              fg_color="#8B1A1A", hover_color="#6B0000",
                                              command=self._on_disconnect)
        self._disconnect_btn.pack(side="right", padx=8, pady=10)

    def _build_conn_info(self):
        """连接参数信息条"""
        bar = ctk.CTkFrame(self, fg_color="#1C1C1C", corner_radius=0, height=28)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        self._conn_info_label = ctk.CTkLabel(bar, text="",
                                             font=ctk.CTkFont(size=10),
                                             text_color="#999999")
        self._conn_info_label.pack(side="left", padx=14, pady=2)

    def _build_body(self, on_read, on_write, on_subscribe, on_unsubscribe, on_export_log):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)

        # 左侧：服务树
        left = ctk.CTkFrame(body, fg_color="#111111", corner_radius=0, width=320)
        left.pack(side="left", fill="both")
        left.pack_propagate(False)

        left_header = ctk.CTkFrame(left, fg_color="#181818", corner_radius=0, height=36)
        left_header.pack(fill="x")
        left_header.pack_propagate(False)
        ctk.CTkLabel(left_header, text="服务和特征",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#CCCCCC").pack(side="left", padx=14, pady=6)

        self._service_tree = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self._service_tree.pack(fill="both", expand=True, padx=4, pady=4)

        self._service_frames: list[ServiceFrame] = []
        self._char_rows: list[CharacteristicRow] = []

        # 右侧：数据面板
        self.data_panel = DataPanel(body,
                                     on_read=on_read, on_write=on_write,
                                     on_subscribe=on_subscribe, on_unsubscribe=on_unsubscribe,
                                     on_export_log=on_export_log)
        self.data_panel.pack(side="right", fill="both", expand=True)

    # ---- Public API ----

    def set_device(self, device: BleDevice):
        self._device_info_label.configure(text=f"{device.name}  |  {device.mac}")

    def set_connection_params(self, params: dict):
        interval = params.get("connection_interval", "?")
        latency = params.get("connection_latency", "?")
        timeout = params.get("connection_timeout", "?")
        mtu = params.get("mtu", "?")
        self._conn_info_label.configure(
            text=f"连接间隔: {interval}ms  ·  延迟: {latency}  ·  超时: {timeout}ms  ·  MTU: {mtu}"
        )

    def set_services(self, services: list[BleService]):
        # 清除旧内容
        for f in self._service_frames:
            f.destroy()
        self._service_frames.clear()
        self._char_rows.clear()

        if not services:
            empty = ctk.CTkLabel(self._service_tree, text="未发现服务",
                                 font=ctk.CTkFont(size=12), text_color="#666666")
            empty.pack(pady=20)
            return

        def _on_char_clicked(char: BleCharacteristic):
            # 高亮选中的特征
            for row in self._char_rows:
                row.set_selected(row.characteristic is char)
            self.data_panel.set_characteristic(char)

        for svc in services:
            svc_frame = ServiceFrame(self._service_tree, svc, on_char_selected=_on_char_clicked)
            svc_frame.pack(fill="x", pady=2)
            self._service_frames.append(svc_frame)

            for ch in svc.characteristics:
                char_row = CharacteristicRow(svc_frame._content, ch, on_selected=_on_char_clicked)
                char_row.pack(fill="x", pady=1, padx=4)
                self._char_rows.append(char_row)

            # 默认折叠
            svc_frame._content.pack_forget()

    def set_connected_state(self, connected: bool):
        if connected:
            self._status_indicator.configure(text="● 已连接", text_color="#4CAF50")
        else:
            self._status_indicator.configure(text="● 已断开", text_color="#F44336")

    def set_connecting(self, connecting: bool):
        """显示连接等待状态"""
        if connecting:
            self._status_indicator.configure(text="◌ 连接中...", text_color="#FF9800")
            self._device_info_label.configure(text="正在连接...")
        else:
            self._status_indicator.configure(text="● 已连接", text_color="#4CAF50")

    def populate_characteristic_names(self, names_map: dict[str, str]):
        """回填标准特征名到树节点"""
        for row in self._char_rows:
            uuid = row.characteristic.uuid
            if uuid in names_map:
                row.characteristic.name = names_map[uuid]
