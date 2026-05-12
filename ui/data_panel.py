"""特征值数据交互面板（右侧面板）"""
import datetime
import customtkinter as ctk
from ble_backend.device import BleCharacteristic
from config import MAX_NOTIFY_LOG_LINES


class DataPanel(ctk.CTkFrame):
    """右侧特征交互面板：读取值 / 写入 / 通知日志"""

    def __init__(self, parent,
                 on_read=None, on_write=None,
                 on_subscribe=None, on_unsubscribe=None,
                 on_export_log=None):
        super().__init__(parent, corner_radius=0, fg_color="#141414")
        self._on_read = on_read
        self._on_write = on_write
        self._on_subscribe = on_subscribe
        self._on_unsubscribe = on_unsubscribe
        self._on_export_log = on_export_log
        self._current_char: BleCharacteristic | None = None
        self._is_subscribed = False

        self._build_char_info()
        self._build_read_section()
        self._build_write_section()
        self._build_log_section()

    def _build_char_info(self):
        """当前选中特征信息头"""
        frame = ctk.CTkFrame(self, fg_color="#1C1C1C", corner_radius=0, height=52)
        frame.pack(fill="x")
        frame.pack_propagate(False)

        self._char_name_label = ctk.CTkLabel(frame, text="选择一个特征",
                                             font=ctk.CTkFont(size=15, weight="bold"),
                                             text_color="#FFFFFF")
        self._char_name_label.pack(side="left", padx=14, pady=8)

        self._char_uuid_label = ctk.CTkLabel(frame, text="",
                                             font=ctk.CTkFont(size=10),
                                             text_color="#888888")
        self._char_uuid_label.pack(side="left", padx=(0, 14), pady=8)

        self._char_perm_label = ctk.CTkLabel(frame, text="",
                                             font=ctk.CTkFont(size=11, weight="bold"),
                                             text_color="#FF9800")
        self._char_perm_label.pack(side="right", padx=14, pady=8)

    def _build_read_section(self):
        """读取值区域"""
        section = ctk.CTkFrame(self, fg_color="#1A1A1A", corner_radius=6)
        section.pack(fill="x", padx=8, pady=(8, 4))

        # 标题
        header = ctk.CTkFrame(section, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(8, 4))

        ctk.CTkLabel(header, text="读取值",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#CCCCCC").pack(side="left")

        self._read_btn = ctk.CTkButton(header, text="读取", width=60, height=26,
                                        font=ctk.CTkFont(size=11),
                                        fg_color="#2B5A2B", hover_color="#1F451F",
                                        command=self._do_read)
        self._read_btn.pack(side="right")

        # HEX 显示
        self._hex_textbox = ctk.CTkTextbox(section, height=40,
                                            font=ctk.CTkFont(size=11, family="Consolas"),
                                            fg_color="#111111", border_width=0)
        self._hex_textbox.pack(fill="x", padx=10, pady=(0, 2))
        self._hex_textbox.insert("1.0", "等待读取...")
        self._hex_textbox.configure(state="disabled")

        # UTF-8 显示
        self._utf8_label = ctk.CTkLabel(section, text="",
                                         font=ctk.CTkFont(size=11),
                                         text_color="#999999", anchor="w")
        self._utf8_label.pack(fill="x", padx=10, pady=(0, 8))

    def _build_write_section(self):
        """写入数据区域"""
        section = ctk.CTkFrame(self, fg_color="#1A1A1A", corner_radius=6)
        section.pack(fill="x", padx=8, pady=4)

        header = ctk.CTkFrame(section, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(8, 4))

        ctk.CTkLabel(header, text="写入数据",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#CCCCCC").pack(side="left")

        self._write_btn = ctk.CTkButton(header, text="发送", width=60, height=26,
                                         font=ctk.CTkFont(size=11),
                                         fg_color="#3B3B8D", hover_color="#2B2B6D",
                                         command=self._do_write)
        self._write_btn.pack(side="right")

        # 输入框
        self._write_entry = ctk.CTkEntry(section,
                                          font=ctk.CTkFont(size=12, family="Consolas"),
                                          placeholder_text="输入 HEX 或文本...",
                                          fg_color="#111111", border_color="#333333",
                                          height=32)
        self._write_entry.pack(fill="x", padx=10, pady=(0, 4))

        # 选项行
        opts = ctk.CTkFrame(section, fg_color="transparent")
        opts.pack(fill="x", padx=10, pady=(0, 8))

        self._mode_var = ctk.StringVar(value="hex")
        ctk.CTkRadioButton(opts, text="HEX", variable=self._mode_var, value="hex",
                           font=ctk.CTkFont(size=11), radiobutton_width=14,
                           radiobutton_height=14).pack(side="left", padx=(0, 12))
        ctk.CTkRadioButton(opts, text="文本", variable=self._mode_var, value="text",
                           font=ctk.CTkFont(size=11), radiobutton_width=14,
                           radiobutton_height=14).pack(side="left")

        self._resp_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(opts, text="带响应", variable=self._resp_var,
                        font=ctk.CTkFont(size=11), checkbox_width=16,
                        checkbox_height=16).pack(side="right")

    def _build_log_section(self):
        """通知日志区域"""
        section = ctk.CTkFrame(self, fg_color="#1A1A1A", corner_radius=6)
        section.pack(fill="both", expand=True, padx=8, pady=(4, 8))

        header = ctk.CTkFrame(section, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(8, 4))

        ctk.CTkLabel(header, text="通知日志",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#CCCCCC").pack(side="left")

        # 订阅按钮
        self._sub_status_label = ctk.CTkLabel(header, text="",
                                              font=ctk.CTkFont(size=10),
                                              text_color="#888888")
        self._sub_status_label.pack(side="left", padx=8)

        self._sub_btn = ctk.CTkButton(header, text="订阅", width=60, height=26,
                                       font=ctk.CTkFont(size=11),
                                       fg_color="#3B3B8D", hover_color="#2B2B6D",
                                       command=self._toggle_subscribe)
        self._sub_btn.pack(side="right", padx=(4, 0))

        ctk.CTkButton(header, text="清空", width=50, height=26,
                      font=ctk.CTkFont(size=11),
                      fg_color="#333333", hover_color="#444444",
                      command=self._clear_log).pack(side="right", padx=2)

        ctk.CTkButton(header, text="导出", width=50, height=26,
                      font=ctk.CTkFont(size=11),
                      fg_color="#333333", hover_color="#444444",
                      command=self._export_log).pack(side="right")

        self._log_count_label = ctk.CTkLabel(header, text="0 条",
                                             font=ctk.CTkFont(size=10),
                                             text_color="#777777")
        self._log_count_label.pack(side="right", padx=6)

        # 日志文本框
        self._log_textbox = ctk.CTkTextbox(section,
                                            font=ctk.CTkFont(size=10, family="Consolas"),
                                            fg_color="#111111", border_width=0)
        self._log_textbox.pack(fill="both", expand=True, padx=10, pady=(4, 8))
        self._log_textbox.configure(state="disabled")
        self._log_count = 0

    # ---- Public API ----

    def set_characteristic(self, char: BleCharacteristic | None):
        self._current_char = char
        if char:
            name = char.name or char.uuid[:8].upper()
            self._char_name_label.configure(text=name)
            self._char_uuid_label.configure(text=char.uuid[:18] + "..." if len(char.uuid) > 20 else char.uuid)
            perms = []
            if char.can_read:
                perms.append("Read")
            if char.can_write:
                perms.append("Write")
            if char.can_notify:
                perms.append("Notify")
            if char.can_indicate:
                perms.append("Indicate")
            self._char_perm_label.configure(text=" | ".join(perms) if perms else "?")

            self._read_btn.configure(state="normal" if char.can_read else "disabled")
            self._write_btn.configure(state="normal" if char.can_write else "disabled")
            self._sub_btn.configure(state="normal" if (char.can_notify or char.can_indicate) else "disabled")
        else:
            self._char_name_label.configure(text="选择一个特征")
            self._char_uuid_label.configure(text="")
            self._char_perm_label.configure(text="")
            self._read_btn.configure(state="disabled")
            self._write_btn.configure(state="disabled")
            self._sub_btn.configure(state="disabled")

        self._reset_read_display()
        self._set_sub_state(False)

    def show_read_value(self, data: bytes):
        hex_str = " ".join(f"{b:02X}" for b in data)
        self._set_textbox(self._hex_textbox, hex_str)
        try:
            utf8 = data.decode("utf-8")
            self._utf8_label.configure(
                text=f"UTF-8: {utf8}" if (utf8.isprintable() or utf8 == "") else "UTF-8: (非文本数据)")
        except UnicodeDecodeError:
            self._utf8_label.configure(text="UTF-8: (非文本数据)")

    def append_notify_log(self, data: bytes, notify_type: str = "NTF"):
        now = datetime.datetime.now().strftime("%H:%M:%S.%f")[:10]
        hex_str = " ".join(f"{b:02X}" for b in data)
        line = f"[{now}] {notify_type} | {hex_str}"
        try:
            utf8 = data.decode("utf-8")
            if utf8.isprintable() and utf8.strip():
                line += f'  "{utf8}"'
        except UnicodeDecodeError:
            pass

        self._log_textbox.configure(state="normal")
        self._log_textbox.insert("end", line + "\n")
        self._log_count += 1
        if self._log_count > MAX_NOTIFY_LOG_LINES:
            self._log_textbox.delete("1.0", "2.0")
            self._log_count -= 1
        self._log_textbox.see("end")
        self._log_textbox.configure(state="disabled")
        self._log_count_label.configure(text=f"{self._log_count} 条")

    def set_subscribed_state(self, subscribed: bool):
        self._set_sub_state(subscribed)

    # ---- Internal ----

    def _reset_read_display(self):
        self._set_textbox(self._hex_textbox, "等待读取...")
        self._utf8_label.configure(text="")

    def _set_textbox(self, tb, text: str):
        tb.configure(state="normal")
        tb.delete("1.0", "end")
        tb.insert("1.0", text)
        tb.configure(state="disabled")

    def _set_sub_state(self, subscribed: bool):
        self._is_subscribed = subscribed
        if subscribed:
            self._sub_btn.configure(text="取消", fg_color="#8B1A1A", hover_color="#6B0000")
            self._sub_status_label.configure(text="● 订阅中", text_color="#FF9800")
        else:
            self._sub_btn.configure(text="订阅", fg_color="#3B3B8D", hover_color="#2B2B6D")
            self._sub_status_label.configure(text="")

    def _do_read(self):
        if self._on_read and self._current_char:
            self._on_read(self._current_char)

    def _do_write(self):
        if not self._on_write or not self._current_char:
            return
        raw = self._write_entry.get()
        if not raw:
            return
        if self._mode_var.get() == "hex":
            try:
                data = bytes.fromhex(raw.replace(" ", ""))
            except ValueError:
                self._set_textbox(self._hex_textbox, "HEX 格式错误")
                return
        else:
            data = raw.encode("utf-8")
        self._on_write(self._current_char, data, self._resp_var.get())

    def _toggle_subscribe(self):
        if not self._current_char:
            return
        if self._is_subscribed:
            if self._on_unsubscribe:
                self._on_unsubscribe(self._current_char)
        else:
            if self._on_subscribe:
                self._on_subscribe(self._current_char)

    def _clear_log(self):
        self._log_textbox.configure(state="normal")
        self._log_textbox.delete("1.0", "end")
        self._log_textbox.configure(state="disabled")
        self._log_count = 0
        self._log_count_label.configure(text="0 条")

    def _export_log(self):
        if self._on_export_log:
            self._on_export_log()
