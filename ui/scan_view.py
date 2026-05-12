"""扫描设备视图 —— nRF Connect 风格设备列表"""
import customtkinter as ctk
from ble_backend.scanner import BleDevice
from config import DEFAULT_RSSI_THRESHOLD, SCAN_DURATION_SECONDS
from .widgets import DeviceCard


class ScanView(ctk.CTkFrame):
    """扫描页视图。外部控制器通过设置 callbacks 来响应用户操作。"""

    def __init__(self, parent, on_start_scan=None, on_stop_scan=None, on_device_click=None, on_device_double_click=None):
        super().__init__(parent, fg_color="transparent")
        self._on_start_scan = on_start_scan
        self._on_stop_scan = on_stop_scan
        self._on_device_click = on_device_click
        self._on_device_double_click = on_device_double_click
        self._scanning = False
        self._scan_timer_id = None
        self._elapsed = 0
        self._device_cards: dict[str, DeviceCard] = {}
        self._build_toolbar()
        self._build_device_list()
        self._build_status_bar()

    def _build_toolbar(self):
        toolbar = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=0, height=48)
        toolbar.pack(fill="x")
        title = ctk.CTkLabel(toolbar, text="BLE Scanner", font=ctk.CTkFont(size=20, weight="bold"))
        title.pack(side="left", padx=12, pady=8)
        right = ctk.CTkFrame(toolbar, fg_color="transparent")
        right.pack(side="right", padx=12, pady=8)
        self._count_label = ctk.CTkLabel(right, text="已发现 0 台设备", font=ctk.CTkFont(size=12), text_color="#AAAAAA")
        self._count_label.pack(side="left", padx=(0, 10))
        self._timer_label = ctk.CTkLabel(right, text="⏱ 00:00", font=ctk.CTkFont(size=12), text_color="#888888")
        self._timer_label.pack(side="left", padx=(0, 10))
        self._scan_btn = ctk.CTkButton(right, text="开始扫描", width=90, command=self._toggle_scan)
        self._scan_btn.pack(side="left")
        sep = ctk.CTkFrame(toolbar, fg_color="transparent")
        sep.pack(side="right", padx=12)
        rssi_label = ctk.CTkLabel(sep, text="📶 RSSI 阈值:", font=ctk.CTkFont(size=12), text_color="#AAAAAA")
        rssi_label.pack(side="left", padx=(0, 6))
        self._rssi_slider = ctk.CTkSlider(sep, from_=-100, to=-30, number_of_steps=70, width=120, command=self._on_rssi_changed)
        self._rssi_slider.set(DEFAULT_RSSI_THRESHOLD)
        self._rssi_slider.pack(side="left")
        self._rssi_value_label = ctk.CTkLabel(sep, text=f"{DEFAULT_RSSI_THRESHOLD} dBm", font=ctk.CTkFont(size=11), text_color="#AAAAAA", width=60)
        self._rssi_value_label.pack(side="left")

    def _build_device_list(self):
        self._list_frame = ctk.CTkScrollableFrame(self, fg_color="#141414", corner_radius=0)
        self._list_frame.pack(fill="both", expand=True)

    def _build_status_bar(self):
        self._status_bar = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=0, height=28)
        self._status_bar.pack(fill="x", side="bottom")
        self._status_label = ctk.CTkLabel(self._status_bar, text="📌 点击设备查看详情  或  双击连接", font=ctk.CTkFont(size=11), text_color="#777777")
        self._status_label.pack(side="left", padx=12, pady=4)

    def set_scanning_state(self, scanning: bool):
        self._scanning = scanning
        if scanning:
            self._scan_btn.configure(text="⏹ 停止扫描", fg_color="#C62828", hover_color="#B71C1C")
            self._elapsed = 0
            self._update_timer()
        else:
            self._scan_btn.configure(text="开始扫描", fg_color=["#3B8ED0", "#1F6AA5"], hover_color=["#36719F", "#144870"])
            if self._scan_timer_id:
                self.after_cancel(self._scan_timer_id)
                self._scan_timer_id = None

    def update_device(self, device: BleDevice):
        if device.mac in self._device_cards:
            card = self._device_cards[device.mac]
            card.rssi_bar.set_rssi(device.rssi)
            card.device = device
        else:
            card = DeviceCard(self._list_frame, device, on_click=self._on_device_click, on_double_click=self._on_device_double_click)
            card.pack(fill="x", padx=6, pady=2)
            self._device_cards[device.mac] = card
        self._count_label.configure(text=f"已发现 {len(self._device_cards)} 台设备")

    def update_status(self, text: str):
        self._status_label.configure(text=text)

    def clear_devices(self):
        for card in self._device_cards.values():
            card.destroy()
        self._device_cards.clear()
        self._count_label.configure(text="已发现 0 台设备")

    def get_rssi_threshold(self) -> int:
        return int(self._rssi_slider.get())

    def _toggle_scan(self):
        if self._scanning:
            if self._on_stop_scan:
                self._on_stop_scan()
        else:
            if self._on_start_scan:
                self._on_start_scan()

    def _on_rssi_changed(self, value):
        self._rssi_value_label.configure(text=f"{int(float(value))} dBm")

    def _update_timer(self):
        if not self._scanning:
            return
        self._elapsed += 1
        m, s = divmod(self._elapsed, 60)
        self._timer_label.configure(text=f"⏱ {m:02d}:{s:02d}")
        self._scan_timer_id = self.after(1000, self._update_timer)
