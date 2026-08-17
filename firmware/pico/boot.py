# boot.py — スマホ(OTG)接続用のUSB構成切り替え
#
# CircuitPythonは既定で「HID + USBメモリ(CIRCUITPY) + シリアル(CDC)」の複合デバイス
# としてPCに見える。PCならこれで問題ないが、スマホにOTG接続すると
#
#   - Androidが CIRCUITPY を外部ストレージとして拾って通知を出す
#   - 端末によっては複合デバイスのうち先頭のインターフェースしか掴まず、
#     キーボード/マウスとして認識されない
#
# といった事故が起きる。そこで「スマホモード」ではUSBメモリとシリアルを切り離し、
# HID(キーボード+マウス)だけの構成で列挙させる。これがスマホ側から見ていちばん
# 素直な「ただのUSBキーボード+マウス」になる。
#
# boot.pyはUSBが列挙される前(code.pyより先)に1回だけ実行される。USB構成の変更は
# このタイミングでしか効かないので、モード判定もここで行う必要がある。
#
# ■ モードの入り方(追加部品なし)
#   モード切替スイッチ(GP6)を押しながら電源投入/USB接続 → スマホモード
#   何も押さずに接続                                    → 従来どおりのPCモード
#
# スマホモードで起動するとLED4個が0.5秒だけ全点灯する(判別用)。
#
# ■ 注意
#   スマホモードでは CIRCUITPY ドライブが出てこないため、code.py を書き換えたい
#   ときはスイッチを押さずに(PCモードで)PCに繋ぎ直すこと。
#   print()のシリアル出力も出なくなる。

import board
import digitalio
import storage
import supervisor
import time
import usb_cdc
import usb_hid

# Trueにしておくとスイッチを押さなくても常にスマホモードで起動する。
# (スマホ専用機として使う場合。CIRCUITPYが出てこなくなるので注意)
FORCE_PHONE_MODE = False

MODE_SWITCH_PIN = board.GP6
LED_PINS = (board.GP2, board.GP3, board.GP4, board.GP5)  # Alt / Caps / Num / Shift


def switch_pressed():
    """モード切替スイッチが押されているか(押し=GNDに落ちるのでLOW)。"""
    sw = digitalio.DigitalInOut(MODE_SWITCH_PIN)
    try:
        sw.direction = digitalio.Direction.INPUT
        sw.pull = digitalio.Pull.UP
        # 内蔵プルアップで引き上がるまで少し待つ(スイッチ側の配線容量対策)
        time.sleep(0.01)
        return not sw.value
    finally:
        # code.pyが同じピンを使うのでboot.py側では必ず解放しておく
        sw.deinit()


def flash_leds(seconds):
    leds = []
    try:
        for pin in LED_PINS:
            led = digitalio.DigitalInOut(pin)
            led.direction = digitalio.Direction.OUTPUT
            led.value = True
            leds.append(led)
        time.sleep(seconds)
    finally:
        for led in leds:
            led.value = False
            led.deinit()


phone_mode = FORCE_PHONE_MODE or switch_pressed()

if phone_mode:
    # HIDはキーボードとマウスだけに絞る(既定ではConsumerControlも有効で、
    # インターフェースが増えるほどスマホ側の対応が怪しくなる)
    usb_hid.enable((usb_hid.Devices.KEYBOARD, usb_hid.Devices.MOUSE))
    storage.disable_usb_drive()  # CIRCUITPYを見せない
    usb_cdc.disable()            # シリアル(コンソール/データ)を見せない

    # スマホの「USB機器を許可しますか」ダイアログに出る名前。VID/PIDは既定のまま
    # (勝手に変えると環境によっては逆に認識されなくなる)。
    try:
        supervisor.set_usb_identification(
            manufacturer="Famicom ExPand",
            product="Famicom Keyboard/Mouse Adapter",
        )
    except Exception:
        # 古いCircuitPythonにはこのAPIがない。名前が変わらないだけで動作には影響なし
        pass

    flash_leds(0.5)
else:
    # PCモード: 既定構成のまま(CIRCUITPY + シリアル + HID)。何もしない。
    pass
