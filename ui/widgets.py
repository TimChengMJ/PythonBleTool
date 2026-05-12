"""可复用 UI 组件"""
import customtkinter as ctk
from config import RSSI_BAR_COUNT


class RssiSignalBar(ctk.CTkFrame):
    """RSSI 信号强度条（8 格），类似手机信号图标"""

    GRADIENTS = [
        (-30, "#4CAF50"),
        (-50, "#8BC34A"),
        (-60, "#FFC107"),
        (-70, "#FF9800"),
        (-80, "#F44336"),
        (-100, "#9E9E9E"),
    ]

    def __init__(self, parent, width=80, height=18):
        super().__init__(parent, width=width, height=height, fg_color="transparent")
        self._bars = []
        self._rssi = -100
        bar_width = max(2, (width - (RSSI_BAR_COUNT - 1) * 1) // RSSI_BAR_COUNT)
        for i in range(RSSI_BAR_COUNT):
            bar = ctk.CTkLabel(self, text="", width=bar_width, height=4 + i * 2, corner_radius=1)
            bar.place(x=i * (bar_width + 1), rely=1.0, anchor="sw")
            self._bars.append(bar)

    def set_rssi(self, rssi: int):
        self._rssi = rssi
        level = self._rssi_to_level(rssi)
        color = self._color_for_rssi(rssi)
        for i, bar in enumerate(self._bars):
            bar.configure(fg_color=color if i < level else "#3A3A3A")

    @staticmethod
    def _rssi_to_level(rssi: int) -> int:
        if rssi >= -30:
            return RSSI_BAR_COUNT
        if rssi <= -100:
            return 0
        return max(0, min(RSSI_BAR_COUNT, int((rssi + 100) / 70 * RSSI_BAR_COUNT)))

    @classmethod
    def _color_for_rssi(cls, rssi: int) -> str:
        for threshold, color in cls.GRADIENTS:
            if rssi >= threshold:
                return color
        return "#9E9E9E"


class DeviceCard(ctk.CTkFrame):
    """扫描列表中的设备卡片（一行）"""

    def __init__(self, parent, device, on_click=None, on_double_click=None):
        super().__init__(parent, corner_radius=6, fg_color="#2B2B2B", border_color="#3A3A3A", border_width=1)
        self.device = device
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=6)
        self.rssi_bar = RssiSignalBar(row, width=60, height=16)
        self.rssi_bar.set_rssi(device.rssi)
        self.rssi_bar.pack(side="left", padx=(0, 8))
        rssi_label = ctk.CTkLabel(row, text=f"{device.rssi} dBm", font=ctk.CTkFont(size=12), text_color="#AAAAAA", width=60, anchor="w")
        rssi_label.pack(side="left", padx=(0, 8))
        icon = "↕" if device.is_connectable else "✖"
        icon_color = "#4CAF50" if device.is_connectable else "#F44336"
        conn_label = ctk.CTkLabel(row, text=icon, font=ctk.CTkFont(size=16), text_color=icon_color, width=25)
        conn_label.pack(side="left", padx=(0, 8))
        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)
        name_label = ctk.CTkLabel(info, text=device.name or "Unknown", font=ctk.CTkFont(size=14, weight="bold"), anchor="w")
        name_label.pack(fill="x")
        mac_label = ctk.CTkLabel(info, text=device.mac, font=ctk.CTkFont(size=11), text_color="#888888", anchor="w")
        mac_label.pack(fill="x")
        if device.service_uuids:
            short = ", ".join(_short_uuid(u) for u in device.service_uuids[:4])
            if len(device.service_uuids) > 4:
                short += " ..."
            svc_label = ctk.CTkLabel(self, text=f"  └─ {short}", font=ctk.CTkFont(size=10), text_color="#777777", anchor="w")
            svc_label.pack(fill="x", padx=14, pady=(0, 4))
        if on_click:
            for w in [self, row, info, name_label, mac_label]:
                w.bind("<Button-1>", lambda e, d=device: on_click(d))
        if on_double_click:
            for w in [self, row, info, name_label, mac_label]:
                w.bind("<Double-1>", lambda e, d=device: on_double_click(d))


def _short_uuid(uuid_str: str) -> str:
    uuid_str = uuid_str.lower()
    std_short = uuid_str[4:8] if len(uuid_str) >= 8 else uuid_str
    return f"0x{std_short.upper()}"


class ServiceFrame(ctk.CTkFrame):
    """可折叠的服务树节点"""

    def __init__(self, parent, service, on_char_selected=None):
        super().__init__(parent, corner_radius=4, fg_color="#2B2B2B")
        self.service = service
        self._expanded = False
        self._char_frames = []
        self._on_char_selected = on_char_selected
        self._header = ctk.CTkFrame(self, fg_color="transparent")
        self._header.pack(fill="x", padx=6, pady=4)
        self._arrow_label = ctk.CTkLabel(self._header, text="▶", font=ctk.CTkFont(size=12), width=20)
        self._arrow_label.pack(side="left")
        service_text = service.name or f"UUID: {service.uuid}"
        svc_label = ctk.CTkLabel(self._header, text=service_text, font=ctk.CTkFont(size=13, weight="bold"), anchor="w")
        svc_label.pack(side="left", fill="x", expand=True)
        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._header.bind("<Button-1>", lambda e: self._toggle())
        for child in [self._arrow_label, svc_label]:
            child.bind("<Button-1>", lambda e: self._toggle())

    def _toggle(self):
        if self._expanded:
            self._content.pack_forget()
            self._arrow_label.configure(text="▶")
            self._expanded = False
        else:
            self._content.pack(fill="x", padx=12, pady=(0, 4))
            self._arrow_label.configure(text="▼")
            self._expanded = True


class CharacteristicRow(ctk.CTkFrame):
    """服务树中的单个特征行"""

    def __init__(self, parent, characteristic, on_selected=None):
        super().__init__(parent, corner_radius=3, fg_color="#333333")
        self.characteristic = characteristic
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=6, pady=3)
        perm = _permission_label(characteristic.properties)
        perm_label = ctk.CTkLabel(row, text=perm, font=ctk.CTkFont(size=10), text_color="#FF9800", width=50, anchor="w")
        perm_label.pack(side="left", padx=(0, 6))
        name = characteristic.name or _short_uuid(characteristic.uuid)
        name_label = ctk.CTkLabel(row, text=f"◉ {name}", font=ctk.CTkFont(size=12), anchor="w")
        name_label.pack(side="left", fill="x", expand=True)
        if on_selected:
            for w in [self, row, perm_label, name_label]:
                w.bind("<Button-1>", lambda e, c=characteristic: on_selected(c))


def _permission_label(props: list[str]) -> str:
    if "read" in props and ("write" in props or "write_without_response" in props):
        return "[R/W]"
    if "notify" in props and "read" in props:
        return "[R/N]"
    if "notify" in props:
        return "[N]"
    if "read" in props:
        return "[R]"
    if "write" in props or "write_without_response" in props:
        return "[W]"
    return "[?]"
