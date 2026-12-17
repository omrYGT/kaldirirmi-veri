"""Tüm testleri çalıştırır ve testlerin repodaki hiçbir dosyayı değiştirmediğini doğrular.

Kullanım:  python arac/testleri_calistir.py

Testlerden önce ve sonra `git status --porcelain` alınır. Önce temiz değilse çalışma durur (değişiklikleri
önce commit et ya da kenara al). Sonra bir fark varsa (test gerçek veri dosyasına yazmış demektir) değişen
dosyalar listelenir ve çıkış kodu 1 olur. Testlerin kendisi başarısızsa da çıkış kodu 1'dir.
"""
import glob
import os
import subprocess
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KLASORLER = ("arac", "motor", "site", "sunucu")


def git_durumu():
    return subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=KOK,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def test_dosyalari():
    return sorted(y for k in KLASORLER for y in glob.glob(os.path.join(KOK, k, "test_*.py")))


def main():
    once = git_durumu()
    if once.strip():
        print("Çalışma ağacı temiz değil; testlerden önce commit et ya da kenara al:\n" + once)
        return 1
    ortam = dict(os.environ, PYTHONIOENCODING="utf-8")
    basarisiz = []
    for yol in test_dosyalari():
        r = subprocess.run([sys.executable, "-W", "ignore", yol], cwd=KOK, env=ortam,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        son = (r.stderr.strip().splitlines() or [""])[-1]
        print(f"{'OK  ' if r.returncode == 0 else 'HATA'} {os.path.relpath(yol, KOK)}  {son}")
        if r.returncode != 0:
            basarisiz.append(yol)
            print(r.stdout[-3000:] + r.stderr[-3000:])
    sonra = git_durumu()
    if sonra != once:
        print("Testler repodaki dosyaları değiştirdi (gerçek yola yazan test var):\n" + sonra)
        return 1
    print("git status testlerden önce ve sonra temiz.")
    if basarisiz:
        print(f"{len(basarisiz)} test dosyası başarısız.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
