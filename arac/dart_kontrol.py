"""Basit Dart sözcük çözümleyici: yorumları ve metinleri (iç içe ${...} dahil) doğru atlayarak
parantez dengesini ve sırasını kontrol eder."""
import sys

def kontrol(kaynak):
    i, n = 0, len(kaynak)
    yigin = []  # ('(', satır) veya ('${', satır) gibi
    hatalar = []
    satir = 1
    eslesme = {')': '(', ']': '[', '}': '{'}

    def metin_oku(i, tirnak, ham, uclu):
        nonlocal satir
        kapan = tirnak * 3 if uclu else tirnak
        i += len(kapan)
        while i < n:
            if kaynak.startswith(kapan, i):
                return i + len(kapan)
            c = kaynak[i]
            if c == '\n':
                if not uclu:
                    hatalar.append(f"satır {satir}: kapanmamış metin")
                    return i
                satir += 1
            if not ham and c == '\\':
                i += 2
                continue
            if not ham and c == '$' and i + 1 < n and kaynak[i + 1] == '{':
                i = kod_oku(i + 2, ic=True)
                continue
            i += 1
        hatalar.append(f"satır {satir}: dosya sonunda kapanmamış metin")
        return i

    def kod_oku(i, ic=False):
        nonlocal satir
        derinlik = 0
        while i < n:
            c = kaynak[i]
            if c == '\n':
                satir += 1; i += 1; continue
            if kaynak.startswith('//', i):
                while i < n and kaynak[i] != '\n':
                    i += 1
                continue
            if kaynak.startswith('/*', i):
                j = kaynak.find('*/', i + 2)
                satir += kaynak.count('\n', i, j)
                i = j + 2; continue
            ham = c == 'r' and i + 1 < n and kaynak[i + 1] in '\'"' and (i == 0 or not (kaynak[i-1].isalnum() or kaynak[i-1] == '_'))
            if ham:
                i += 1; c = kaynak[i]
            if c in '\'"':
                uclu = kaynak.startswith(c * 3, i)
                i = metin_oku(i, c, ham, uclu)
                continue
            if c in '([{':
                yigin.append((c, satir)); derinlik += (c == '{')
            elif c in ')]}':
                if ic and c == '}' and derinlik == 0:
                    return i + 1
                if not yigin or yigin[-1][0] != eslesme[c]:
                    hatalar.append(f"satır {satir}: beklenmeyen '{c}' (açık olan: {yigin[-1] if yigin else 'yok'})")
                else:
                    yigin.pop()
                    if c == '}': derinlik -= 1
            i += 1
        return i

    kod_oku(0)
    for ac, s in yigin:
        hatalar.append(f"satır {s}: kapanmamış '{ac}'")
    return hatalar

if __name__ == '__main__':
    sorun = False
    for yol in sys.argv[1:]:
        h = kontrol(open(yol, encoding='utf-8').read())
        print(f"{yol:45} {'OK' if not h else h[:5]}")
        sorun |= bool(h)
    sys.exit(1 if sorun else 0)
