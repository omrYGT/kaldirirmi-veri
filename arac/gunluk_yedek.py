"""Günlük güncellemenin yedek saatleri: çalışmanın gereksiz olup olmadığına karar verir.

Günlük güncellemeyi asıl Supabase başlatır (sunucu/gunluk_tetik.sql); gunluk.yml'deki schedule yalnız yedektir.
Kullanım (GitHub Actions içinde; GITHUB_REPOSITORY ve GH_TOKEN ortamdan gelir):
  python3 arac/gunluk_yedek.py son          gunluk.yml: son 3 saatte başarılı güncelleme varsa calissin=false
  python3 arac/gunluk_yedek.py tetik <no>   youtube_fps.yml / site.yml: <no> atlanmış bir yedekse calissin=false
Sonuç $GITHUB_OUTPUT dosyasına yazılır. GitHub'a sorulamazsa calissin=true: fazladan güncelleme, hiç olmamasından iyidir.
"""
import datetime
import json
import os
import sys
import urllib.request

PENCERE = datetime.timedelta(hours=3)
IS_ADI = "guncelle"     # gunluk.yml'de asıl işin adı; atlanan yedekte bu iş "skipped" olur


def github(yol):
    istek = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}{yol}",
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "kaldirirmi-gunluk-yedek"})
    with urllib.request.urlopen(istek, timeout=20) as y:
        return json.load(y)


def atlandi_mi(getir, calisma_no):
    """Çalışmada asıl iş atlandı mı? (Atlanan yedek çalışma da GitHub'da "success" görünür.)"""
    isler = getir(f"/actions/runs/{calisma_no}/jobs")["jobs"]
    return any(i["name"] == IS_ADI and i["conclusion"] == "skipped" for i in isler)


def yakinda_guncellendi(getir, simdi):
    """Son 3 saatte gerçekten güncelleme yapıp başarıyla biten bir çalışma var mı?"""
    for c in getir("/actions/workflows/gunluk.yml/runs?status=success&per_page=20")["workflow_runs"]:
        bitis = datetime.datetime.fromisoformat(c["updated_at"].replace("Z", "+00:00"))
        if c["conclusion"] != "success" or simdi - bitis > PENCERE:
            continue
        if c["event"] != "schedule" or not atlandi_mi(getir, c["id"]):
            return True
    return False


def main(arg, getir=github, simdi=None, cikti=None):
    simdi = simdi or datetime.datetime.now(datetime.timezone.utc)
    try:
        gereksiz = atlandi_mi(getir, int(arg[1])) if arg[0] == "tetik" else yakinda_guncellendi(getir, simdi)
    except (OSError, ValueError, KeyError) as h:
        print(f"GitHub'a sorulamadı ({type(h).__name__}); iş çalışacak")
        gereksiz = False
    print("Gereksiz: iş atlanıyor" if gereksiz else "İş çalışacak")
    with open(cikti or os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
        f.write(f"calissin={'false' if gereksiz else 'true'}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
