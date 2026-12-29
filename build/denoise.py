"""Takes the noise out of baked light with the denoiser that comes with Blender (its copy has no light map model, so the normal one). Processor only, seconds:   python denoise.py out_hq out_dn [names]
It keeps soft shadows that clean_light.py has to leave speckled where little light falls. The model and layout.json are copied along."""
import ctypes as C, os, shutil, sys
import numpy as np
from clean_light import rd, wr, lone
BL = os.environ.get("OIDN", r"E:\Blender\5.2\blender.shared")
def lib():
    os.add_dll_directory(BL); [C.WinDLL(os.path.join(BL, n)) for n in ("tbb12.dll", "OpenImageDenoise_core.dll", "OpenImageDenoise_device_cpu.dll")]; o = C.CDLL(os.path.join(BL, "OpenImageDenoise.dll")); P = C.c_void_p
    for n, r, a in (("oidnNewDevice", P, [C.c_int]), ("oidnCommitDevice", None, [P]), ("oidnNewFilter", P, [P, C.c_char_p]), ("oidnNewBuffer", P, [P, C.c_size_t]), ("oidnGetBufferData", P, [P]), ("oidnSetFilterImage", None, [P, C.c_char_p, P, C.c_int, C.c_size_t, C.c_size_t, C.c_size_t, C.c_size_t, C.c_size_t]),
                    ("oidnSetFilterBool", None, [P, C.c_char_p, C.c_bool]), ("oidnCommitFilter", None, [P]), ("oidnExecuteFilter", None, [P]), ("oidnGetDeviceError", C.c_int, [P, C.POINTER(C.c_char_p)]), ("oidnReleaseFilter", None, [P]), ("oidnReleaseBuffer", None, [P]), ("oidnReleaseDevice", None, [P])): f = getattr(o, n); f.restype = r; f.argtypes = a
    return o
def clean(o, dev, m):
    m = np.ascontiguousarray(m, np.float32); h, w, _ = m.shape; size = h * w * 12; a, b = o.oidnNewBuffer(dev, size), o.oidnNewBuffer(dev, size); C.memmove(o.oidnGetBufferData(a), m.ctypes.data, size); f = o.oidnNewFilter(dev, b"RT"); o.oidnSetFilterBool(f, b"hdr", True)
    o.oidnSetFilterImage(f, b"color", a, 3, w, h, 0, 0, 0); o.oidnSetFilterImage(f, b"output", b, 3, w, h, 0, 0, 0); o.oidnCommitFilter(f); o.oidnExecuteFilter(f); e = C.c_char_p(); c = o.oidnGetDeviceError(dev, C.byref(e)); assert not c, e.value
    out = np.empty((h, w, 3), np.float32); C.memmove(out.ctypes.data, o.oidnGetBufferData(b), size); o.oidnReleaseFilter(f); o.oidnReleaseBuffer(a); o.oidnReleaseBuffer(b); return np.maximum(out, 0)
if __name__ == "__main__":
    src, dst = sys.argv[1:3]; assert os.path.abspath(src) != os.path.abspath(dst); os.makedirs(dst, exist_ok=True); o = lib(); dev = o.oidnNewDevice(1); assert dev, "no processor device"; o.oidnCommitDevice(dev)
    for f in ("hall.glb", "layout.json"): shutil.copyfile(os.path.join(src, f), os.path.join(dst, f)) if os.path.exists(os.path.join(src, f)) else None
    for f in sorted(os.listdir(src)):
        if f.startswith("light_") and f.endswith(".hdr") and (len(sys.argv) < 4 or f[6:-4] in sys.argv[3:]):
            m = rd(os.path.join(src, f)); z = clean(o, dev, m); wr(os.path.join(dst, f), z); print(f, "brightness kept %.3f" % (z.mean() / m.mean()))
    o.oidnReleaseDevice(dev)
