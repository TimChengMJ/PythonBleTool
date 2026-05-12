"""BLE GUI Tool 入口"""
import sys
import customtkinter as ctk
from ui.app import BleApp


def main():
    app = BleApp()
    app.mainloop()


if __name__ == "__main__":
    main()
