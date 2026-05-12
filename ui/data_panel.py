"""特征值数据交互面板 —— 读/写/订阅/通知日志"""
import datetime
import customtkinter as ctk
from ble_backend.device import BleCharacteristic
from config import MAX_NOTIFY_LOG_LINES


class DataPanel(ctk.CTkFrame):
    """特征值数据交互区。 read/write/notify 操作通过 callbacks 委托给外部控制器。"""

    def __init__(self, parent, on_read=None, on_write=None, on_subscribe=None, on_unsubscribe=None, on_export_log=None):
        super().__init__(parent, corner_radius=0, fg_color="#1E1E1E")
        self._on_read = on_read
        self._on_write = on_write
        self._on_subscribe = on_subscribe
        self._on_unsubscribe = on_unsubscribe
        self._on_export_log = on_export_log
        self._current_char: BleCharacteristic | None = None
        self._is_subscribed = False
        self._build_ui()

    def _build_ui(self):
        # 读取区
        read_frame = ctk.CTkFrame(self, fg_color="#2B2B2B")
        read_frame.pack(fill="x", padx=8, pady=(8, 4))
        ctk.CTkLabel(read_frame, text="读取值", font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", padx=8, pady=(6, 2))
        read_inner = ctk.CTkFrame(read_frame, fg_color="transparent")
        read_inner.pack(fill="x", padx=8, pady=(0, 6))
        self._hex_display = ctk.CTkTextbox(read_inner, height=36, font=ctk.CTkFont(size=12, family="Consolas"))
        self._hex_display.pack(fill="x", pady=(0, 2))
        self._hex_display.insert("1.0", "等待读取...")
        self._hex_display.configure(state="disabled")
        self._utf8_display = ctk.CTkLabel(read_inner, text="", font=ctk.CTkFont(size=11), text_color="#AAAAAA", anchor="w")
        self._utf8_display.pack(fill="x")
        self._read_btn = ctk.CTkButton(read_inner, text="📖 读取", width=80, command=self._do_read)
        self._read_btn.pack(anchor="e", pady=(4, 0))
        # 写入区
        write_frame = ctk.CTkFrame(self, fg_color="#2B2B2B")
        write_frame.pack(fill="x", padx=8, pady=4)
        ctk.CTkLabel(write_frame, text="写入数据", font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", padx=8, pady=(6, 2))
        self._write_entry = ctk.CTkEntry(write_frame, font=ctk.CTkFont(size=12, family="Consolas"), placeholder_text="输入数据...")
        self._write_entry.pack(fill="x", padx=8, pady=(0, 4))
        opts = ctk.CTkFrame(write_frame, fg_color="transparent")
        opts.pack(fill="x", padx=8, pady=(0, 6))
        self._mode_var = ctk.StringVar(value="hex")
        hex_radio = ctk.CTkRadioButton(opts, text="HEX", variable=self._mode_var, value="hex", font=ctk.CTkFont(size=12))
        hex_radio.pack(side="left", padx=(0, 12))
        text_radio = ctk.CTkRadioButton(opts, text="文本", variable=self._mode_var, value="text", font=ctk.CTkFont(size=12))
        text_radio.pack(side="left")
        self._resp_var = ctk.BooleanVar(value=True)
        resp_check = ctk.CTkCheckBox(opts, text="带响应", variable=self._resp_var, font=ctk.CTkFont(size=12))
        resp_check.pack(side="right")
        self._write_btn = ctk.CTkButton(write_frame, text="✏️ 发送", width=80, command=self._do_write)
        self._write_btn.pack(anchor="e", padx=8, pady=(0, 6))
        # 订阅区
        sub_frame = ctk.CTkFrame(self, fg_color="#2B2B2B")
        sub_frame.pack(fill="x", padx=8, pady=4)
        sub_inner = ctk.CTkFrame(sub_frame, fg_color="transparent")
        sub_inner.pack(fill="x", padx=8, pady=8)
        ctk.CTkLabel(sub_inner, text="通知订阅", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left", padx=(0, 12))
        self._sub_status = ctk.CTkLabel(sub_inner, text="未订阅", font=ctk.CTkFont(size=12), text_color="#888888")
        self._sub_status.pack(side="left", padx=(0, 12))
        self._sub_btn = ctk.CTkButton(sub_inner, text="💬 订阅", width=90, command=self._toggle_subscribe)
        self._sub_btn.pack(side="right")
        # 通知日志
        log_frame = ctk.CTkFrame(self, fg_color="#2B2B2B")
        log_frame.pack(fill="both", expand=True, padx=8, pady=4)
        log_header = ctk.CTkFrame(log_frame, fg_color="transparent")
        log_header.pack(fill="x", padx=8, pady=(6, 2))
        ctk.CTkLabel(log_header, text="📋 通知日志 (实时)", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        ctk.CTkButton(log_header, text="清空", width=60, font=ctk.CTkFont(size=11), command=self._clear_log).pack(side="right", padx=(4, 0))
        ctk.CTkButton(log_header, text="导出", width=60, font=ctk.CTkFont(size=11), command=self._export_log).pack(side="right")
        self._log_text = ctk.CTkTextbox(log_frame, font=ctk.CTkFont(size=11, family="Consolas"), fg_color="#1A1A1A")
        self._log_text.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._log_text.configure(state="disabled")
        self._log_count = 0

    def set_characteristic(self, characteristic: BleCharacteristic | None):
        self._current_char = characteristic
        self._reset_value_display()
        self._set_sub_state(False)
        self._write_entry.delete(0, "end")
        if characteristic:
            self._read_btn.configure(state="normal" if characteristic.can_read else "disabled")
            self._write_btn.configure(state="normal" if characteristic.can_write else "disabled")
            self._sub_btn.configure(state="normal" if (characteristic.can_notify or characteristic.can_indicate) else "disabled")
        else:
            self._read_btn.configure(state="disabled")
            self._write_btn.configure(state="disabled")
            self._sub_btn.configure(state="disabled")

    def show_read_value(self, data: bytes):
        hex_str = data.hex(" ").upper()
        self._set_hex_display(hex_str)
        try:
            utf8 = data.decode("utf-8")
            if utf8.isprintable() or utf8 == "":
                self._utf8_display.configure(text=f"UTF-8: {utf8}")
            else:
                self._utf8_display.configure(text="UTF-8: (非文本数据)")
        except UnicodeDecodeError:
            self._utf8_display.configure(text="UTF-8: (非文本数据)")

    def append_notify_log(self, data: bytes, notify_type: str = "NTF"):
        now = datetime.datetime.now().strftime("%H:%M:%S.%f")[:10]
        hex_str = data.hex(" ").upper()
        line = f"[{now}] {notify_type} | {hex_str}"
        try:
            utf8 = data.decode("utf-8")
            if utf8.isprintable() and utf8.strip():
                line += f"  \"{utf8}\""
        except UnicodeDecodeError:
            pass
        self._log_text.configure(state="normal")
        self._log_text.insert("end", line + "\n")
        self._log_count += 1
        if self._log_count > MAX_NOTIFY_LOG_LINES:
            self._log_text.delete("1.0", "2.0")
            self._log_count -= 1
        self._log_text.see("end")
        self._log_text.configure(state="disabled")

    def set_subscribed_state(self, subscribed: bool):
        self._set_sub_state(subscribed)

    def _reset_value_display(self):
        self._set_hex_display("等待读取...")
        self._utf8_display.configure(text="")

    def _set_hex_display(self, text: str):
        self._hex_display.configure(state="normal")
        self._hex_display.delete("1.0", "end")
        self._hex_display.insert("1.0", text)
        self._hex_display.configure(state="disabled")

    def _set_sub_state(self, subscribed: bool):
        self._is_subscribed = subscribed
        if subscribed:
            self._sub_btn.configure(text="⏹ 取消订阅", fg_color="#C62828", hover_color="#B71C1C")
            self._sub_status.configure(text="订阅中…", text_color="#FF9800")
        else:
            self._sub_btn.configure(text="💬 订阅", fg_color=["#3B8ED0", "#1F6AA5"], hover_color=["#36719F", "#144870"])
            self._sub_status.configure(text="未订阅", text_color="#888888")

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
                self._set_hex_display("⚠ HEX 格式错误")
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
        self._log_text.configure(state="normal")
        self._log_text.delete("1.0", "end")
        self._log_text.configure(state="disabled")
        self._log_count = 0

    def _export_log(self):
        if self._on_export_log:
            self._on_export_log()
