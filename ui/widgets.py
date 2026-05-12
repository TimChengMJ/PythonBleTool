"""可复用 UI 组件 —— nRF Connect 风格"""
import customtkinter as ctk
from config import RSSI_BAR_COUNT


class RssiSignalBar(ctk.CTkFrame):
    """RSSI 信号条 —— 嵌入设备卡片内，带颜色渐变"""

    def __init__(self, parent, width=64, height=10):
        super().__init__(parent, width=width, height=height, fg_color="transparent")
        self._width = width
        self._height = height
        self._bars = []
        gap = 1
        bar_w = max(2, (width - (RSSI_BAR_COUNT - 1) * gap) // RSSI_BAR_COUNT)
        for i in range(RSSI_BAR_COUNT):
            h = int(height * (i + 1) / RSSI_BAR_COUNT)
            bar = ctk.CTkLabel(self, text="", width=bar_w, height=h,
                               corner_radius=0, fg_color="#3A3A3A")
            bar.place(x=i * (bar_w + gap), rely=1.0, y=-h, anchor="sw")
            self._bars.append(bar)

    def set_rssi(self, rssi: int):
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
        if rssi >= -55:
            return "#4CAF50"
        if rssi >= -70:
            return "#FF9800"
        if rssi >= -85:
            return "#F44336"
        return "#9E9E9E"


class DeviceCard(ctk.CTkFrame):
    """设备卡片 —— 扫描列表中单行，信号条+设备信息+服务标签"""

    def __init__(self, parent, device, on_click=None, on_double_click=None):
        super().__init__(parent, corner_radius=8, fg_color="#242424",
                         border_color="#383838", border_width=1)
        self.device = device
        self._on_click = on_click
        self._on_double_click = on_double_click
        self._is_selected = False
        self._build()
        self._bind_events()

    def _build(self):
        d = self.device

        # 主体行
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(8, 2))

        # 左：信号条 + 设备名 + MAC
        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)

        name_row = ctk.CTkFrame(left, fg_color="transparent")
        name_row.pack(fill="x")

        self._name_label = ctk.CTkLabel(name_row, text=d.name or "Unknown",
                                        font=ctk.CTkFont(size=15, weight="bold"),
                                        anchor="w", text_color="#FFFFFF")
        self._name_label.pack(side="left")

        # 右侧：RSSI 数值 + 连接图标
        right = ctk.CTkFrame(row, fg_color="transparent")
        right.pack(side="right")

        self._conn_icon = ctk.CTkLabel(right, text="", font=ctk.CTkFont(size=13),
                                       width=50, anchor="e")
        self._conn_icon.pack(side="right")

        self._rssi_label = ctk.CTkLabel(right, text=f"{d.rssi} dBm",
                                        font=ctk.CTkFont(size=14, weight="bold"),
                                        text_color=self._rssi_color(d.rssi), width=70, anchor="e")
        self._rssi_label.pack(side="right", padx=(0, 6))

        # 第二行：MAC 地址
        sub_row = ctk.CTkFrame(left, fg_color="transparent")
        sub_row.pack(fill="x")

        self._mac_label = ctk.CTkLabel(sub_row, text=d.mac,
                                       font=ctk.CTkFont(size=11),
                                       text_color="#999999", anchor="w")
        self._mac_label.pack(side="left", padx=(2, 0))

        # 连接状态标签
        if d.is_connectable:
            self._conn_icon.configure(text="可连接", text_color="#4CAF50")
        else:
            self._conn_icon.configure(text="不可连接", text_color="#888888")

        # 第三行：信号条 + 服务 UUID 标签
        tag_row = ctk.CTkFrame(self, fg_color="transparent")
        tag_row.pack(fill="x", padx=10, pady=(2, 8))

        self._signal = RssiSignalBar(tag_row, width=80, height=12)
        self._signal.set_rssi(d.rssi)
        self._signal.pack(side="left", padx=(0, 10))

        # 服务 UUID 标签
        if d.service_uuids:
            for uuid_str in d.service_uuids[:5]:
                chip = ctk.CTkFrame(tag_row, fg_color="#1A1A1A", corner_radius=4)
                chip.pack(side="left", padx=1)
                lbl = ctk.CTkLabel(chip, text=_short_uuid(uuid_str),
                                   font=ctk.CTkFont(size=9), padx=5, pady=1)
                lbl.pack()
            if len(d.service_uuids) > 5:
                more = ctk.CTkLabel(tag_row, text="+%d" % (len(d.service_uuids) - 5),
                                    font=ctk.CTkFont(size=9), text_color="#666666")
                more.pack(side="left", padx=4)
        else:
            no_svc = ctk.CTkLabel(tag_row, text="(无广播服务)",
                                  font=ctk.CTkFont(size=9), text_color="#555555")
            no_svc.pack(side="left")

    def _bind_events(self):
        widgets = [self, self._name_label, self._mac_label, self._conn_icon, self._rssi_label]
        if self._on_click:
            for w in widgets:
                w.bind("<Button-1>", lambda e, d=self.device: self._on_click(d))
        if self._on_double_click:
            for w in widgets:
                w.bind("<Double-1>", lambda e, d=self.device: self._on_double_click(d))

    def update_rssi(self, rssi: int):
        self._rssi_label.configure(text=f"{rssi} dBm", text_color=self._rssi_color(rssi))
        self._signal.set_rssi(rssi)

    def set_selected(self, selected: bool):
        self._is_selected = selected
        self.configure(border_color="#4A90D9" if selected else "#383838")

    @staticmethod
    def _rssi_color(rssi: int) -> str:
        if rssi >= -55:
            return "#4CAF50"
        if rssi >= -70:
            return "#FF9800"
        if rssi >= -85:
            return "#F44336"
        return "#888888"


def _short_uuid(uuid_str: str) -> str:
    uuid_str = uuid_str.lower()
    std_short = uuid_str[4:8] if len(uuid_str) >= 8 else uuid_str
    return f"0x{std_short.upper()}"


class ServiceFrame(ctk.CTkFrame):
    """可折叠的服务树节点"""

    def __init__(self, parent, service, on_char_selected=None):
        super().__init__(parent, corner_radius=6, fg_color="#252525")
        self.service = service
        self._expanded = False
        self._char_frames = []
        self._on_char_selected = on_char_selected

        self._header = ctk.CTkFrame(self, fg_color="transparent")
        self._header.pack(fill="x", padx=8, pady=6)
        self._arrow_label = ctk.CTkLabel(self._header, text="▶", font=ctk.CTkFont(size=11), width=16)
        self._arrow_label.pack(side="left")

        service_text = service.name or f"UUID: {_short_uuid(service.uuid)}"
        self._svc_label = ctk.CTkLabel(self._header, text=service_text,
                                       font=ctk.CTkFont(size=13, weight="bold"), anchor="w")
        self._svc_label.pack(side="left", fill="x", expand=True, padx=(6, 0))

        self._content = ctk.CTkFrame(self, fg_color="transparent")

        self._header.bind("<Button-1>", lambda e: self._toggle())
        for child in [self._arrow_label, self._svc_label]:
            child.bind("<Button-1>", lambda e: self._toggle())

    def _toggle(self):
        if self._expanded:
            self._content.pack_forget()
            self._arrow_label.configure(text="▶")
            self._expanded = False
        else:
            self._content.pack(fill="x", padx=4, pady=(0, 4))
            self._arrow_label.configure(text="▼")
            self._expanded = True


class CharacteristicRow(ctk.CTkFrame):
    """服务树中的单个特征行"""

    def __init__(self, parent, characteristic, on_selected=None):
        super().__init__(parent, corner_radius=4, fg_color="#2E2E2E")
        self.characteristic = characteristic
        self._selected = False

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=5)

        # 图标
        icon = _char_icon(characteristic.properties)
        icon_label = ctk.CTkLabel(row, text=icon, font=ctk.CTkFont(size=13), width=22)
        icon_label.pack(side="left")

        # 特征名
        name = characteristic.name or _short_uuid(characteristic.uuid)
        self._name_label = ctk.CTkLabel(row, text=name, font=ctk.CTkFont(size=12),
                                        anchor="w")
        self._name_label.pack(side="left", fill="x", expand=True, padx=(4, 0))

        # 权限标签
        perm = _permission_label(characteristic.properties)
        self._perm_label = ctk.CTkLabel(row, text=perm, font=ctk.CTkFont(size=9),
                                        text_color="#888888", width=45, anchor="e")
        self._perm_label.pack(side="right")

        if on_selected:
            for w in [self, row, icon_label, self._name_label, self._perm_label]:
                w.bind("<Button-1>", lambda e, c=characteristic: on_selected(c))

    def set_selected(self, selected: bool):
        self._selected = selected
        self.configure(fg_color="#3A5A8C" if selected else "#2E2E2E")


def _char_icon(props: list[str]) -> str:
    """特征属性 → 图标"""
    if "read" in props and ("notify" in props or "indicate" in props):
        return "⇄"
    if "notify" in props or "indicate" in props:
        return "⬇"
    if "read" in props and ("write" in props or "write_without_response" in props):
        return "⇅"
    if "read" in props:
        return "←"
    if "write" in props or "write_without_response" in props:
        return "→"
    return "•"


def _permission_label(props: list[str]) -> str:
    has_r = "read" in props
    has_w = "write" in props or "write_without_response" in props
    has_n = "notify" in props or "indicate" in props
    parts = []
    if has_r:
        parts.append("R")
    if has_w:
        parts.append("W")
    if has_n:
        parts.append("N")
    return "/".join(parts) if parts else "?"
