"""Veri klasörü ve ayar dosyası.

Python ile çalışırken veriler %USERPROFILE%\\CdKopyalama altında durur (proje klasörü ağ diskinde; AppData
değil çünkü Microsoft Store Python AppData yazmalarını sanallaştırıyor). Taşınabilir exe'de exe'nin yanındaki
CdKopyalama_veri klasöründe durur (USB bellekte ayarlar exe ile gezer); oraya yazılamıyorsa (ör. Program Files)
%USERPROFILE%\\CdKopyalama kullanılır. CDKOPYA_VERI ortam değişkeni her durumda klasörü değiştirir.
"""
import json
import os
import shutil
import sys
from pathlib import Path

EXE = bool(getattr(sys, "frozen", False))  # PyInstaller ile derlenmiş taşınabilir exe
# abspath: sürücü harfli yol (Y:\...) kalır; resolve() UNC yolu verir, cmd UNC klasörüne geçemez
PROJE = Path(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
# exe'de dosyalar açılışta geçici klasöre (sys._MEIPASS) çıkarılır
KAYNAK = Path(getattr(sys, "_MEIPASS", PROJE))
IKON = KAYNAK / "varliklar" / "ikon.ico"  # tools/ikon_olustur.py üretir


def _yazilabilir(klasor):
    try:
        klasor.mkdir(parents=True, exist_ok=True)
        deneme = klasor / ".yazma-denemesi"
        deneme.write_bytes(b"")
        deneme.unlink()
        return True
    except OSError:
        return False


def veri_klasoru():
    if os.environ.get("CDKOPYA_VERI"):
        yol = Path(os.environ["CDKOPYA_VERI"])
    else:
        yol = Path.home() / "CdKopyalama"
        if EXE:
            yanindaki = Path(sys.executable).parent / "CdKopyalama_veri"
            if _yazilabilir(yanindaki):
                yol = yanindaki
    yol.mkdir(parents=True, exist_ok=True)
    return yol


def yerel_ikon():
    """İkonun yerel diskteki kopyası (veri klasörü/ikon.ico); değiştiyse yenilenir. Explorer ve görev çubuğu
    ağ sürücüsündeki ikonu her zaman okuyamıyor."""
    hedef = veri_klasoru() / "ikon.ico"
    try:
        if not hedef.exists() or hedef.read_bytes() != IKON.read_bytes():
            shutil.copyfile(IKON, hedef)
    except OSError:
        return IKON
    return hedef


def ayar_oku():
    try:
        veri = json.loads((veri_klasoru() / "ayarlar.json").read_text(encoding="utf-8"))
        return veri if isinstance(veri, dict) else {}
    except (OSError, ValueError):
        return {}


def ayar_yaz(**degerler):
    ayarlar = ayar_oku()
    ayarlar.update(degerler)
    (veri_klasoru() / "ayarlar.json").write_text(
        json.dumps(ayarlar, ensure_ascii=False, indent=2), encoding="utf-8")
