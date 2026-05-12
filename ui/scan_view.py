"""扫描页视图 —— nRF Connect 风格"""
import customtkinter as ctk
from config import DEFAULT_RSSI_THRESHOLD
from .widgets import DeviceCard
from ble_backend.scanner import BleDevice


class ScanView(ctk.CTkFrame):
    """扫描页视图。通过 callbacks 委托操作给外部控制器。"""

    def __init__(self, parent,
                 on_start_scan=None, on_stop_scan=None,
                 on_device_click=None, on_device_double_click=None):
        super().__init__(parent, fg_color="#0F0F0F")
        self._on_start_scan = on_start_scan
        self._on_stop_scan = on_stop_scan
        self._on_device_click = on_device_click
        self._on_device_double_click = on_device_double_click
        self._scanning = False
        self._scan_timer_id = None
        self._elapsed = 0
        self._device_cards: dict[str, DeviceCard] = {}
        self._selected_mac: str | None = None

        self._build_header()
        self._build_list()
        self._build_footer()

    def _build_header(self):
        """顶部区域：标题行 + 工具栏行"""
        header = ctk.CTkFrame(self, fg_color="#181818", corner_radius=0, height=105)
        header.pack(fill="x")
        header.pack_propagate(False)

        # 标题行
        title_row = ctk.CTkFrame(header, fg_color="transparent")
        title_row.pack(fill="x", padx=14, pady=(12, 6))

        ctk.CTkLabel(title_row, text="BLE Scanner",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color="#FFFFFF").pack(side="left")

        self._search_entry = ctk.CTkEntry(title_row, placeholder_text="搜索设备...",
                                          width=180, height=28, font=ctk.CTkFont(size=12),
                                          fg_color="#2B2B2B", border_color="#3A3A3A")
        self._search_entry.pack(side="right")

        # 工具栏行
        bar = ctk.CTkFrame(header, fg_color="transparent")
        bar.pack(fill="x", padx=14, pady=(0, 10))

        self._adapter_label = ctk.CTkLabel(bar, text="适配器: 检测中...",
                                           font=ctk.CTkFont(size=11), text_color="#AAAAAA")
        self._adapter_label.pack(side="left")

        sep1 = ctk.CTkLabel(bar, text="·", font=ctk.CTkFont(size=11), text_color="#555555")
        sep1.pack(side="left", padx=8)

        self._count_label = ctk.CTkLabel(bar, text="0 设备",
                                         font=ctk.CTkFont(size=11, weight="bold"),
                                         text_color="#FFFFFF")
        self._count_label.pack(side="left")

        self._timer_label = ctk.CTkLabel(bar, text="",
                                         font=ctk.CTkFont(size=11), text_color="#888888")
        self._timer_label.pack(side="left", padx=8)

        # 右侧控件
        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.pack(side="right")

        ctk.CTkLabel(right, text="RSSI:", font=ctk.CTkFont(size=10),
                     text_color="#777777").pack(side="left", padx=(0, 4))

        self._rssi_slider = ctk.CTkSlider(right, from_=-100, to=-30,
                                           number_of_steps=70, width=100, height=14,
                                           command=self._on_rssi_changed)
        self._rssi_slider.set(DEFAULT_RSSI_THRESHOLD)
        self._rssi_slider.pack(side="left", padx=(0, 6))

        self._rssi_value_label = ctk.CTkLabel(right, text=str(DEFAULT_RSSI_THRESHOLD),
                                              font=ctk.CTkFont(size=10, weight="bold"),
                                              text_color="#CCCCCC", width=36, anchor="w")
        self._rssi_value_label.pack(side="left", padx=(0, 10))

        self._scan_btn = ctk.CTkButton(right, text="扫描", width=80, height=28,
                                       font=ctk.CTkFont(size=12),
                                       fg_color="#2B5A2B", hover_color="#1F451F",
                                       command=self._toggle_scan)
        self._scan_btn.pack(side="left")

    def _build_list(self):
        self._list_frame = ctk.CTkScrollableFrame(self, fg_color="#0F0F0F", corner_radius=0)
        self._list_frame.pack(fill="both", expand=True)

    def _build_footer(self):
        footer = ctk.CTkFrame(self, fg_color="#181818", corner_radius=0, height=32)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)

        self._status_label = ctk.CTkLabel(footer, text="就绪",
                                          font=ctk.CTkFont(size=11), text_color="#777777")
        self._status_label.pack(side="left", padx=14, pady=4)

        self._hint_label = ctk.CTkLabel(footer, text="单击查看详情 · 双击连接",
                                        font=ctk.CTkFont(size=11), text_color="#555555")
        self._hint_label.pack(side="right", padx=14, pady=4)

    # ---- Public API ----

    def set_adapter_name(self, name: str):
        self._adapter_label.configure(text=f"适配器: {name}")

    def set_scanning_state(self, scanning: bool):
        self._scanning = scanning
        if scanning:
            self._scan_btn.configure(text="⏹ 停止", fg_color="#8B1A1A", hover_color="#6B0000")
            self._elapsed = 0
            self._timer_label.configure(text="⏱ 00:00")
            self._update_timer()
        else:
            self._scan_btn.configure(text="扫描", fg_color="#2B5A2B", hover_color="#1F451F")
            if self._scan_timer_id:
                self.after_cancel(self._scan_timer_id)
                self._scan_timer_id = None

    def update_device(self, device: BleDevice):
        if device.mac in self._device_cards:
            card = self._device_cards[device.mac]
            card.device = device
            card.update_rssi(device.rssi)
        else:
            card = DeviceCard(self._list_frame, device,
                              on_click=self._on_device_click,
                              on_double_click=self._on_device_double_click)
            card.pack(fill="x", padx=10, pady=3)
            self._device_cards[device.mac] = card
        self._count_label.configure(text=f"{len(self._device_cards)} 设备")

    def update_status(self, text: str):
        self._status_label.configure(text=text)

    def clear_devices(self):
        for card in self._device_cards.values():
            card.destroy()
        self._device_cards.clear()
        self._selected_mac = None
        self._count_label.configure(text="0 设备")

    def get_rssi_threshold(self) -> int:
        return int(self._rssi_slider.get())

    def set_selected_device(self, mac: str | None):
        if self._selected_mac and self._selected_mac in self._device_cards:
            self._device_cards[self._selected_mac].set_selected(False)
        self._selected_mac = mac
        if mac and mac in self._device_cards:
            self._device_cards[mac].set_selected(True)

    # ---- Internal ----

    def _toggle_scan(self):
        if self._scanning:
            if self._on_stop_scan:
                self._on_stop_scan()
        else:
            if self._on_start_scan:
                self._on_start_scan()

    def _on_rssi_changed(self, value):
        self._rssi_value_label.configure(text=str(int(float(value))))

    def _update_timer(self):
        if not self._scanning:
            return
        self._elapsed += 1
        m, s = divmod(self._elapsed, 60)
        self._timer_label.configure(text=f"⏱ {m:02d}:{s:02d}")
        self._scan_timer_id = self.after(1000, self._update_timer)
