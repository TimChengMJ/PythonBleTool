"""GATT 特征值读写与通知订阅"""
import asyncio
from winrt.windows.devices.bluetooth.genericattributeprofile import (
    GattCommunicationStatus,
    GattWriteOption,
    GattClientCharacteristicConfigurationDescriptorValue,
)
from winrt.windows.storage.streams import DataWriter, DataReader
from .exceptions import GattError


class GattOperator:
    """对特征值执行 Read / Write / Notify 操作"""

    @staticmethod
    async def read(characteristic) -> bytes:
        result = await characteristic.read_value_async()
        if result.status != GattCommunicationStatus.SUCCESS:
            raise GattError(f"读取失败 (status={result.status})")
        return GattOperator._reader_to_bytes(result.value)

    @staticmethod
    async def write(characteristic, data: bytes, with_response: bool = True) -> None:
        option = GattWriteOption.WRITE_WITH_RESPONSE if with_response \
            else GattWriteOption.WRITE_WITHOUT_RESPONSE
        writer = DataWriter()
        writer.write_bytes(list(data))
        result = await characteristic.write_value_with_result_async(writer.detach_buffer(), option)
        if result != GattCommunicationStatus.SUCCESS:
            raise GattError(f"写入失败 (status={result})")

    @staticmethod
    async def subscribe(characteristic, callback) -> None:
        result = await characteristic.write_client_characteristic_configuration_descriptor_async(
            GattClientCharacteristicConfigurationDescriptorValue.NOTIFY
        )
        if result != GattCommunicationStatus.SUCCESS:
            raise GattError(f"订阅 CCCD 配置失败 (status={result})")

        def _on_value_changed(sender, args):
            value = GattOperator._reader_to_bytes(args.characteristic_value)
            callback(value)

        characteristic.add_value_changed(_on_value_changed)
        characteristic._value_changed_handler = _on_value_changed

    @staticmethod
    async def unsubscribe(characteristic) -> None:
        try:
            await characteristic.write_client_characteristic_configuration_descriptor_async(
                GattClientCharacteristicConfigurationDescriptorValue.NONE
            )
        except Exception:
            pass
        try:
            if hasattr(characteristic, '_value_changed_handler'):
                characteristic.remove_value_changed(characteristic._value_changed_handler)
                del characteristic._value_changed_handler
        except Exception:
            pass

    @staticmethod
    def _reader_to_bytes(reader) -> bytes:
        if reader is None:
            return b""
        dr = DataReader.from_buffer(reader)
        result = bytearray(dr.unconsumed_buffer_length)
        dr.read_bytes(result)
        return bytes(result)
