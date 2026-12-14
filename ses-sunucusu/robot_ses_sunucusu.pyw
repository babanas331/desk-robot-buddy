# Robot Ses Sunucusu (26 Kasım 2026)
# Masa robotunun söyleyeceği yazıyı ücretsiz Türkçe sese (Microsoft edge-tts) çevirip robota yollar.
# Bu bilgisayar kapalıysa ya da program çalışmıyorsa robot kendiliğinden eski Google sesine döner.
#
# Nasıl çalışır:
#   1) Robot ağda "ROBOT-SES?" diye UDP yayını yapar (port 8766); bu program "ROBOT-SES 8765" diye cevap verir.
#   2) Robot http://<bu-bilgisayar>:8765/ses?t=<yazı> ister; program ham ses (16 bit, 24000 Hz, mono) akıtır.
# Sadece yerel ağdan (192.168.x.x, 10.x.x.x, 172.16-31.x.x) gelen istekler kabul edilir.
import asyncio, ctypes, ipaddress, os, queue, re, socket, subprocess, sys, threading, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

KLASOR = os.path.dirname(os.path.abspath(__file__))
HTTP_PORT, UDP_PORT = 8765, 8766
VARSAYILAN_SES = "tr-TR-AhmetNeural"
EN_FAZLA_METIN = 800          # karakter
EN_FAZLA_SURE = 40            # saniye: bir cümle için toplam süre sınırı
CREATE_NO_WINDOW = 0x08000000

# pythonw.exe'de konsol yok: hata ve olaylar dosyaya yazılsın (dosya 200 KB'ı geçerse başa sarar)
LOG = os.path.join(KLASOR, "sunucu.log")
try:
    if os.path.exists(LOG) and os.path.getsize(LOG) > 200_000: os.remove(LOG)
except OSError: pass
def yaz(*a):
    try:
        with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%d.%m %H:%M:%S ") + " ".join(str(x) for x in a) + "\n")
    except OSError: pass
if sys.stderr is None or sys.stdout is None:
    sys.stderr = sys.stdout = open(LOG, "a", encoding="utf-8")

try:
    import edge_tts, imageio_ffmpeg
    FF = imageio_ffmpeg.get_ffmpeg_exe()
    EKSIK = ""
except Exception as e:
    EKSIK = "Eksik paket: %s" % e; FF = None; yaz(EKSIK)

durum = {"istek": 0, "hata": 0, "son": "-", "son_ip": "-", "son_zaman": 0.0, "son_hata": ""}
olaylar = queue.Queue()
TEPSI_VAR = [False]

def yerel_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("10.255.255.255", 1)); ip = s.getsockname()[0]; s.close(); return ip
    except OSError: return "127.0.0.1"

def ozel_mi(ip):
    try:
        a = ipaddress.ip_address(ip); return a.is_private or a.is_loopback
    except ValueError: return False

class Sunucu(ThreadingHTTPServer):
    allow_reuse_address = False      # Windows'ta True olunca ikinci kopya aynı porta bağlanabiliyor
SINIR = threading.BoundedSemaphore(3)   # aynı anda en fazla 3 ses isteği

class Isleyici(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"      # gövde bağlantı kapanınca biter (uzunluk önceden bilinmiyor)
    def log_message(self, *a): pass
    def cevap(self, kod, metin):
        b = metin.encode("utf-8")
        self.send_response(kod); self.send_header("Content-Type", "text/plain; charset=utf-8"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        ip = self.client_address[0]
        if not ozel_mi(ip): return self.cevap(403, "yerel ag disi")
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == "/":      return self.cevap(200, "Robot ses sunucusu calisiyor")
        if u.path != "/ses":   return self.cevap(404, "yok")
        metin = re.sub(r"[\x00-\x1f]+", " ", (q.get("t") or [""])[0]).strip()
        ses = (q.get("v") or [VARSAYILAN_SES])[0]
        if not re.fullmatch(r"[a-z]{2,3}-[A-Z]{2}-\w{3,40}Neural", ses): ses = VARSAYILAN_SES
        if not metin: return self.cevap(400, "yazi bos")
        if EKSIK: return self.cevap(500, EKSIK)
        metin = metin[:EN_FAZLA_METIN]
        durum["istek"] += 1; durum["son"] = metin; durum["son_ip"] = ip; durum["son_zaman"] = time.time(); olaylar.put(1)
        yaz("istek", ip, repr(metin[:80]))
        if not SINIR.acquire(timeout=1): return self.cevap(503, "mesgul")
        try: self.sentezle(metin, ses)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): yaz("robot baglantiyi kesti")
        except Exception as e:
            durum["hata"] += 1; durum["son_hata"] = str(e)[:80]; yaz("HATA", traceback.format_exc()[-400:]); olaylar.put(1)
        finally: SINIR.release()
    def sentezle(self, metin, ses):
        ff = subprocess.Popen([FF, "-loglevel", "error", "-f", "mp3", "-i", "pipe:0", "-f", "s16le", "-ar", "24000", "-ac", "1", "pipe:1"],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0, creationflags=CREATE_NO_WINDOW)
        hata = []
        def besle():
            async def ana():
                async for p in edge_tts.Communicate(metin, ses).stream():
                    if p["type"] == "audio": ff.stdin.write(p["data"])
            try: asyncio.run(asyncio.wait_for(ana(), EN_FAZLA_SURE))
            except Exception as e: hata.append(e)
            finally:
                try: ff.stdin.close()
                except OSError: pass
        th = threading.Thread(target=besle, daemon=True); th.start()
        basladi = False; t0 = time.time()
        try:
            while True:
                d = ff.stdout.read(4096)
                if not d: break
                if not basladi:
                    self.send_response(200); self.send_header("Content-Type", "audio/L16; rate=24000"); self.send_header("X-Rate", "24000")
                    self.end_headers(); basladi = True
                self.wfile.write(d)
                if time.time() - t0 > EN_FAZLA_SURE: break
        finally:
            try: ff.kill(); ff.stdout.close(); ff.wait(2)
            except Exception: pass
        if not basladi:
            raise RuntimeError(("ses uretilemedi: %s" % hata[0]) if hata else "ses uretilemedi")

def udp_dinle():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.bind(("", UDP_PORT))
    except OSError as e: yaz("UDP port acilamadi", e); return
    while True:
        try:
            d, adr = s.recvfrom(64)
            if d.startswith(b"ROBOT-SES?") and ozel_mi(adr[0]): s.sendto(b"ROBOT-SES %d" % HTTP_PORT, adr)
        except OSError: time.sleep(0.5)

# ---- Sistem tepsisi simgesi (saatin yanı): pencereyi kapatınca program tepsiye iner, simgeye sağ tıklayıp "Tamamen kapat" denir
tepsi_komut = queue.Queue()
tepsi_sil = [None]
def tepsi_baslat():
    import ctypes.wintypes as w
    u32, s32, k32 = ctypes.windll.user32, ctypes.windll.shell32, ctypes.windll.kernel32
    LR = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LR, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
    class WNDCLASS(ctypes.Structure):
        _fields_ = [("style", w.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                    ("hInstance", w.HINSTANCE), ("hIcon", w.HANDLE), ("hCursor", w.HANDLE), ("hbrBackground", w.HANDLE),
                    ("lpszMenuName", w.LPCWSTR), ("lpszClassName", w.LPCWSTR)]
    class NID(ctypes.Structure):
        _fields_ = [("cbSize", w.DWORD), ("hWnd", w.HWND), ("uID", w.UINT), ("uFlags", w.UINT), ("uCallbackMessage", w.UINT),
                    ("hIcon", w.HANDLE), ("szTip", ctypes.c_wchar * 128), ("dwState", w.DWORD), ("dwStateMask", w.DWORD),
                    ("szInfo", ctypes.c_wchar * 256), ("uTimeout", w.UINT), ("szInfoTitle", ctypes.c_wchar * 64),
                    ("dwInfoFlags", w.DWORD), ("guid", ctypes.c_byte * 16), ("hBalloonIcon", w.HANDLE)]
    u32.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]; u32.DefWindowProcW.restype = LR
    u32.CreateWindowExW.restype = w.HWND
    u32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.HANDLE, w.HINSTANCE, w.LPVOID]
    u32.TrackPopupMenu.argtypes = [w.HANDLE, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID]
    u32.AppendMenuW.argtypes = [w.HANDLE, w.UINT, ctypes.c_size_t, w.LPCWSTR]
    u32.LoadImageW.restype = w.HANDLE
    u32.LoadImageW.argtypes = [w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT]
    k32.GetModuleHandleW.restype = w.HMODULE
    CB = 0x8001; AC, KAPAT = 1, 2
    ico = os.path.join(KLASOR, "robot.ico")
    hicon = u32.LoadImageW(None, ico, 1, 16, 16, 0x10) if os.path.exists(ico) else None
    if not hicon: hicon = u32.LoadIconW(None, ctypes.c_void_p(32512))
    hwnd_box = [None]
    def proc(h, m, wp, lp):
        if m == CB:
            if lp == 0x202 or lp == 0x203:       # sol tık / çift tık: pencereyi aç
                tepsi_komut.put("ac")
            elif lp == 0x205:                     # sağ tık: menü
                pt = w.POINT(); u32.GetCursorPos(ctypes.byref(pt))
                menu = u32.CreatePopupMenu()
                u32.AppendMenuW(menu, 0, AC, "Pencereyi aç"); u32.AppendMenuW(menu, 0, KAPAT, "Tamamen kapat")
                u32.SetForegroundWindow(h)
                cmd = u32.TrackPopupMenu(menu, 0x100 | 0x80, pt.x, pt.y, 0, h, None)   # RETURNCMD | NONOTIFY
                u32.DestroyMenu(menu); u32.PostMessageW(h, 0, 0, 0)
                if cmd == AC: tepsi_komut.put("ac")
                elif cmd == KAPAT: tepsi_komut.put("kapat")
            return 0
        if m == TB[0] and TB[0]: s32.Shell_NotifyIconW(0, ctypes.byref(n))   # Explorer yeniden başladı: simgeyi tekrar ekle
        return u32.DefWindowProcW(h, m, wp, lp)
    TB = [u32.RegisterWindowMessageW("TaskbarCreated")]
    cb = WNDPROC(proc)
    wc = WNDCLASS(); wc.lpfnWndProc = cb; wc.lpszClassName = "RobotSesTepsi"; wc.hInstance = k32.GetModuleHandleW(None)
    u32.RegisterClassW(ctypes.byref(wc))
    hwnd = u32.CreateWindowExW(0, "RobotSesTepsi", "RobotSesTepsi", 0, 0, 0, 0, 0, None, None, wc.hInstance, None)
    if not hwnd: yaz("tepsi penceresi olusmadi"); return
    n = NID(); n.cbSize = ctypes.sizeof(NID); n.hWnd = hwnd; n.uID = 1; n.uFlags = 0x7; n.uCallbackMessage = CB
    n.hIcon = hicon; n.szTip = "Robot Ses Sunucusu (çalışıyor)"
    if not s32.Shell_NotifyIconW(0, ctypes.byref(n)): yaz("tepsi simgesi eklenemedi"); return
    TEPSI_VAR[0] = True
    def sil(): s32.Shell_NotifyIconW(2, ctypes.byref(n))
    tepsi_sil[0] = sil
    msg = w.MSG()
    while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        u32.TranslateMessage(ctypes.byref(msg)); u32.DispatchMessageW(ctypes.byref(msg))

def pencere():
    import tkinter as tk
    from tkinter import messagebox
    k = tk.Tk(); k.title("Robot Ses Sunucusu"); k.geometry("380x280"); k.resizable(False, False)
    ico = os.path.join(KLASOR, "robot.ico")
    if os.path.exists(ico):
        try: k.iconbitmap(ico)
        except tk.TclError: pass
    bg, fg, gri = "#14181f", "#eef1f5", "#8b96a5"
    k.configure(bg=bg)
    tk.Label(k, text="Robot Ses Sunucusu", bg=bg, fg=fg, font=("Segoe UI", 15, "bold")).pack(pady=(14, 2))
    dur = tk.Label(k, text="", bg=bg, fg="#3ecf8e", font=("Segoe UI", 11, "bold")); dur.pack()
    adres = tk.Label(k, text="Adres: %s:%d" % (yerel_ip(), HTTP_PORT), bg=bg, fg=gri, font=("Segoe UI", 9)); adres.pack(pady=(2, 8))
    sayi = tk.Label(k, text="", bg=bg, fg=fg, font=("Segoe UI", 10)); sayi.pack()
    son = tk.Label(k, text="", bg=bg, fg=gri, font=("Segoe UI", 9), wraplength=340, justify="center"); son.pack(pady=6)
    tk.Label(k, text="Bu pencere açıkken robot sesini buradan alır.\nKapatırsan ya da bilgisayar kapanırsa robot\nkendiliğinden Google sesine döner.",
             bg=bg, fg=gri, font=("Segoe UI", 8)).pack(pady=(4, 0))
    def guncelle():
        if EKSIK: dur.config(text="● Hata", fg="#e5484d"); son.config(text=EKSIK)
        else: dur.config(text="● Çalışıyor", fg="#3ecf8e")
        sayi.config(text="Robota söylenen cümle: %d     Hata: %d" % (durum["istek"], durum["hata"]))
        if durum["son_zaman"]:
            ago = int(time.time() - durum["son_zaman"])
            t = "Son istek %d sn önce (%s): %s" % (ago, durum["son_ip"], durum["son"][:90])
            if durum["son_hata"]: t += "\nSon hata: " + durum["son_hata"]
            son.config(text=t)
        else: son.config(text="Henüz robottan istek gelmedi.")
        k.after(1000, guncelle)
    def tepsi_bak():
        try:
            while True:
                c = tepsi_komut.get_nowait()
                if c == "ac": k.deiconify(); k.lift(); k.focus_force()
                elif c == "kapat": yaz("tamamen kapatildi"); (tepsi_sil[0] or (lambda: None))(); os._exit(0)
        except queue.Empty: pass
        k.after(300, tepsi_bak)
    k.protocol("WM_DELETE_WINDOW", lambda: k.withdraw() if TEPSI_VAR[0] else os._exit(0))   # X: tepsiye in (tepsi yoksa kapat)
    guncelle(); tepsi_bak()
    k.mainloop()

def main():
    try: sunucu = Sunucu(("", HTTP_PORT), Isleyici)
    except OSError:
        try: ctypes.windll.user32.MessageBoxW(0, "Robot Ses Sunucusu zaten çalışıyor (ya da port %d başka bir program tarafından kullanılıyor)." % HTTP_PORT, "Robot Ses Sunucusu", 0x40)
        except Exception: pass
        return
    sunucu.daemon_threads = True
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    threading.Thread(target=udp_dinle, daemon=True).start()
    threading.Thread(target=tepsi_baslat, daemon=True).start()
    yaz("basladi", yerel_ip())
    try: pencere()
    except Exception: yaz("pencere hatasi", traceback.format_exc()[-300:]); threading.Event().wait()

if __name__ == "__main__": main()
