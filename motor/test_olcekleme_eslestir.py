"""
motor/olcekleme_eslestir.py: YouTube benchmark bölümlerinde görülen DLSS / FSR / XeSS desteği destek.json'a SADECE
eksikse eklenir; elle çıkarılan (elle.json "cikar") teknoloji geri gelmez, listede olmayan oyun ve bilinmeyen
teknoloji eklenmez. Eklenenler kaynağıyla (youtube, video) ayrıca döner.
Kullanım:  python motor/test_olcekleme_eslestir.py
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olcekleme_eslestir as O  # noqa: E402


class YoutubeEkle(unittest.TestCase):
    AD = {1: "A", 2: "B", 3: "C"}

    def test_sadece_eksik_olan_eklenir(self):
        destek = {1: {"fsr"}, 2: {"dlss"}}
        yt = {"1": {"dlss": "v1", "fsr": "v2"}, "2": {"dlss": "v3"}, "3": {"xess": "v4"}}
        eklenen = O.youtube_ekle(destek, {}, self.AD, yt)
        self.assertEqual(destek, {1: {"fsr", "dlss"}, 2: {"dlss"}, 3: {"xess"}})
        self.assertEqual(eklenen, {"1": {"dlss": {"kaynak": "youtube", "video": "v1"}},
                                   "3": {"xess": {"kaynak": "youtube", "video": "v4"}}})

    def test_elle_cikarilan_eklenmez(self):
        destek = {1: {"fsr"}}
        eklenen = O.youtube_ekle(destek, {1: {"dlss"}}, self.AD, {"1": {"dlss": "v1"}})
        self.assertEqual((destek, eklenen), ({1: {"fsr"}}, {}))

    def test_listede_olmayan_oyun_ve_bilinmeyen_teknoloji(self):
        destek = {}
        eklenen = O.youtube_ekle(destek, {}, self.AD, {"99": {"dlss": "v"}, "1": {"tsr": "v", "rs": "v"},
                                                        "x": {"dlss": "v"}, "2": "bozuk"})
        self.assertEqual((destek, eklenen), ({}, {}))


class Main(unittest.TestCase):
    def test_destek_ve_kaynak_dosyasi(self):
        """main: YouTube'dan gelen teknoloji destek.json'a girer, youtube.json'a kaynağıyla yazılır."""
        with tempfile.TemporaryDirectory() as d:
            for ad in ("amd_fsr.txt", "steamdb_dlss.txt", "elle.json"):
                shutil.copyfile(os.path.join(O.KLASOR, ad), os.path.join(d, ad))
            oyunlar = os.path.join(d, "oyunlar.json")
            with open(oyunlar, "w", encoding="utf-8") as f:
                json.dump([{"id": 424242, "ad": "Hiçbir Listede Olmayan Oyun"}], f)
            yt = os.path.join(d, "yt.json")
            with open(yt, "w", encoding="utf-8") as f:
                json.dump({"424242": {"dlss": "VosMPuwcqqU"}}, f)
            with mock.patch.object(O, "KLASOR", d), mock.patch("builtins.print"):
                eklenen = O.main(oyunlar, ayrinti=False, yt_yolu=yt)
            destek = json.load(open(os.path.join(d, "destek.json"), encoding="utf-8"))
            kaynak = json.load(open(os.path.join(d, "youtube.json"), encoding="utf-8"))
        self.assertEqual(destek, {"424242": ["dlss"]})
        self.assertEqual(kaynak, {"424242": {"dlss": {"kaynak": "youtube", "video": "VosMPuwcqqU"}}})
        self.assertEqual(eklenen, kaynak)


class PcgwEkle(unittest.TestCase):
    AD = {1: "A", 2: "B"}

    def test_eksik_ekler_elle_cikarilani_ezmez(self):
        destek = {1: {"fsr"}}
        cikar = {1: {"dlss"}}
        eklenen = O.pcgw_ekle(destek, cikar, self.AD, {"1": ["dlss", "fsr", "xess"], "2": ["dlss"], "99": ["fsr"]})
        self.assertEqual(eklenen, 2)
        self.assertEqual(destek, {1: {"fsr", "xess"}, 2: {"dlss"}})


if __name__ == "__main__":
    unittest.main(verbosity=2)
