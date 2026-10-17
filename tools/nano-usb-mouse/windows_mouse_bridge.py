"""Optional Windows bridge: Nano USB serial -> OS mouse. Pico is not required."""
import argparse
import ctypes as C
from ctypes import wintypes as W
import time
from nano_mouse import NanoMouse

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--list',action='store_true')
    parser.add_argument('--port')
    parser.add_argument('--gain',type=float,default=6)
    args=parser.parse_args()
    if args.list:
        from serial.tools.list_ports import comports
        for port in comports():print(port.device,port.description)
        return
    if not args.port:parser.error('--port COM番号 を指定してください')
    class MouseInput(C.Structure):
        _fields_=[('dx',W.LONG),('dy',W.LONG),('mouseData',W.DWORD),('flags',W.DWORD),('time',W.DWORD),('extra',C.c_size_t)]
    class Union(C.Union):_fields_=[('mouse',MouseInput),('padding',C.c_byte*32)]
    class Input(C.Structure):_fields_=[('type',W.DWORD),('u',Union)]
    user32=C.WinDLL('user32',use_last_error=True)
    user32.SendInput.argtypes=[W.UINT,C.POINTER(Input),C.c_int];user32.SendInput.restype=W.UINT
    def send(dx,dy,flags):
        value=Input();value.u.mouse=MouseInput(dx,dy,0,flags,0,0)
        if user32.SendInput(1,C.byref(value),C.sizeof(value))!=1:raise C.WinError(C.get_last_error())
    mouse=NanoMouse(args.port,lambda x,y:send(x,y,1),lambda flags:send(0,0,flags),args.gain)
    mouse.start()
    try:
        while mouse.is_alive():time.sleep(.1)
    except KeyboardInterrupt:pass
    finally:mouse.stop.set();mouse.join(timeout=2)
    if mouse.error:raise SystemExit(mouse.error)

if __name__=='__main__':main()
