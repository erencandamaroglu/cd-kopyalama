"""Kopyalama mantığı ve sahte sürücüyle izleme döngüsü testleri (gerçek CD'ye dokunmaz)."""
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path

GECICI = tempfile.mkdtemp(prefix="cdkopya-test-")
os.environ["CDKOPYA_VERI"] = os.path.join(GECICI, "veri")
KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from cdkopya import dil, kopyalama, surucu, yollar  # noqa: E402


def ornek_disk():
    """İç içe klasör, boş klasör, Türkçe adlı ve salt okunur dosya içeren sahte disk."""
    kaynak = Path(tempfile.mkdtemp(dir=GECICI))
    (kaynak / "a" / "bos").mkdir(parents=True)
    (kaynak / "a" / "şarkı.bin").write_bytes(os.urandom(3_500_000))
    (kaynak / "b.txt").write_bytes(b"")
    os.chmod(kaynak / "b.txt", 0o444)
    return kaynak


def hic(*_):
    pass


class KopyalamaTesti(unittest.TestCase):
    def test_icerik_aynen_kopyalanir(self):
        kaynak, hedef_kok = ornek_disk(), Path(GECICI) / "hedef1"
        hedef, sayi, hatalar, toplam = kopyalama.diski_kopyala(
            str(kaynak), hedef_kok, "DISK", threading.Event(), hic)
        self.assertEqual((sayi, hatalar, toplam), (2, [], 3_500_000))
        self.assertEqual((hedef / "a" / "şarkı.bin").read_bytes(),
                         (kaynak / "a" / "şarkı.bin").read_bytes())
        self.assertTrue((hedef / "a" / "bos").is_dir())

    def test_ayni_ad_uzerine_yazilmaz_gecersiz_karakter_temizlenir(self):
        kaynak, hedef_kok = ornek_disk(), Path(GECICI) / "hedef2"
        adlar = [kopyalama.diski_kopyala(str(kaynak), hedef_kok, "TE:ST", threading.Event(), hic)[0].name
                 for _ in range(2)]
        self.assertEqual(adlar, ["TE_ST", "TE_ST (2)"])

    def test_iptal_yarim_dosya_birakmaz(self):
        kaynak, hedef_kok = ornek_disk(), Path(GECICI) / "hedef3"
        dur = threading.Event()

        def ilk_parcada_durdur(*_):
            dur.set()

        with self.assertRaises(kopyalama.Iptal):
            kopyalama.diski_kopyala(str(kaynak), hedef_kok, "X", dur, ilk_parcada_durdur)
        self.assertFalse(any(p.name == "şarkı.bin" for p in hedef_kok.rglob("*")))

    def test_muzik_cd_reddedilir(self):
        kaynak = Path(tempfile.mkdtemp(dir=GECICI))
        (kaynak / "Track01.cda").write_bytes(b"x" * 44)
        with self.assertRaises(kopyalama.KopyalamaHatasi) as baglam:
            kopyalama.diski_kopyala(str(kaynak), Path(GECICI) / "hedef4", "M", threading.Event(), hic)
        self.assertEqual(baglam.exception.anahtar, "muzik_cd")

    def test_ikon_yerel_kopyasi(self):
        self.assertTrue(yollar.IKON.exists(), "varliklar/ikon.ico yok: python tools/ikon_olustur.py")
        kopya = yollar.yerel_ikon()
        self.assertEqual(kopya.parent, yollar.veri_klasoru())
        self.assertEqual(kopya.read_bytes(), yollar.IKON.read_bytes())

    def test_exe_ayarlari_yaninda_tutar(self):
        """Taşınabilir exe: CDKOPYA_VERI yoksa veri klasörü exe'nin yanındaki CdKopyalama_veri olur."""
        exe_klasoru = Path(tempfile.mkdtemp(dir=GECICI))
        eski = (yollar.EXE, sys.executable, os.environ.pop("CDKOPYA_VERI"))
        yollar.EXE, sys.executable = True, str(exe_klasoru / "CDKopyalayici.exe")
        try:
            self.assertEqual(yollar.veri_klasoru(), exe_klasoru / "CdKopyalama_veri")
        finally:
            yollar.EXE, sys.executable, os.environ["CDKOPYA_VERI"] = eski

    def test_ayar_kaydedilir(self):
        yollar.ayar_yaz(hedef=r"C:\deneme")
        self.assertEqual(yollar.ayar_oku()["hedef"], r"C:\deneme")


class SureTahminiTesti(unittest.TestCase):
    def tahmin(self):
        zaman = [0.0]
        return kopyalama.SureTahmini(saat=lambda: zaman[0]), zaman

    def test_ilk_saniyelerde_tahmin_yok(self):
        tahmin, zaman = self.tahmin()
        zaman[0] = 2
        self.assertEqual(tahmin.guncelle(2_000_000, 10_000_000), (None, None))

    def test_sabit_hizda_kalan_sure(self):
        tahmin, zaman = self.tahmin()
        mb = 1024 * 1024
        for sn in range(0, 11):
            zaman[0] = sn
            kalan, hiz = tahmin.guncelle(sn * 2 * mb, 100 * mb)
        self.assertAlmostEqual(hiz, 2 * mb)
        self.assertAlmostEqual(kalan, 40)  # 80 MB kaldı, 2 MB/sn

    def test_hiz_degisince_son_pencere_esas_alinir(self):
        """İlk 30 sn 1 MB/sn, sonra 4 MB/sn: tahmin baştan ortalamaya (≈1,7) değil yeni hıza (4) yaklaşır."""
        tahmin, zaman = self.tahmin()
        mb, bayt = 1024 * 1024, 0
        for sn in range(0, 61):
            zaman[0] = sn
            bayt += (1 if sn <= 30 else 4) * mb if sn else 0
            kalan, hiz = tahmin.guncelle(bayt, 1000 * mb)
        self.assertAlmostEqual(hiz / mb, 4, delta=0.1)

    def test_metinler(self):
        dil.dil_sec("tr")
        self.assertEqual(kopyalama.sure_metni(44.6), "45 sn")
        self.assertEqual(kopyalama.sure_metni(200), "3 dk 20 sn")
        self.assertEqual(kopyalama.sure_metni(184), "3 dk")
        self.assertEqual(kopyalama.sure_metni(3900), "1 sa 05 dk")
        self.assertEqual(kopyalama.boyut_metni(4.2 * 1024 ** 3), "4,2 GB")
        self.assertEqual(kopyalama.boyut_metni(734 * 1024 ** 2), "734 MB")


class DilTesti(unittest.TestCase):
    def tearDown(self):
        dil.dil_sec("tr")

    def test_her_dilde_ayni_anahtarlar_ve_alanlar(self):
        import string
        alanlar = lambda m: sorted(a[1] for a in string.Formatter().parse(m) if a[1])  # noqa: E731
        tr, en = dil.METINLER["tr"], dil.METINLER["en"]
        self.assertEqual(set(tr), set(en))
        for anahtar in tr:
            self.assertEqual(alanlar(tr[anahtar]), alanlar(en[anahtar]), anahtar)

    def test_ingilizce_metinler(self):
        dil.dil_sec("en")
        self.assertEqual(kopyalama.sure_metni(200), "3 min 20 s")
        self.assertEqual(kopyalama.boyut_metni(4.2 * 1024 ** 3), "4.2 GB")
        self.assertEqual(str(kopyalama.KopyalamaHatasi("yer_yok")), "Not enough free space at the destination.")

    def test_bilinmeyen_dil_ingilizceye_duser(self):
        dil.dil_sec("de")
        self.assertEqual(dil.secili(), "en")


class IzlemeTesti(unittest.TestCase):
    def test_takilan_disk_kopyalanir_ve_cikarilir(self):
        """Disk takılır → kopyalanır → çıkarılır; aynı disk yeniden takılınca yeni klasöre kopyalanır."""
        from cdkopya import arayuz

        kaynak, hedef_kok = ornek_disk(), Path(GECICI) / "hedef5"
        takili, cikarilan = {"var": True}, []

        def cikar(harf):
            cikarilan.append(harf)
            takili["var"] = False
            return True

        eski = (surucu.cd_suruculeri, surucu.disk_bilgisi, surucu.diski_cikar, arayuz.diski_kopyala)
        surucu.cd_suruculeri = lambda: ["Q:"]
        surucu.disk_bilgisi = lambda harf: ("DISK", 1) if takili["var"] else None
        surucu.diski_cikar = cikar
        arayuz.diski_kopyala = lambda _k, *a: kopyalama.diski_kopyala(str(kaynak), *a)
        yollar.ayar_yaz(hedef=str(hedef_kok))
        try:
            pencere = arayuz.AnaPencere()
            pencere.after(3000, lambda: takili.update(var=True))
            pencere.after(7000, pencere.kapat)
            pencere.mainloop()
        finally:
            surucu.cd_suruculeri, surucu.disk_bilgisi, surucu.diski_cikar, arayuz.diski_kopyala = eski
        self.assertEqual(cikarilan, ["Q:", "Q:"])
        self.assertEqual(sorted(os.listdir(hedef_kok)), ["DISK", "DISK (2)"])


def tearDownModule():
    for kok, dizinler, dosyalar in os.walk(GECICI):
        for d in dosyalar:
            os.chmod(os.path.join(kok, d), 0o666)
    shutil.rmtree(GECICI, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
