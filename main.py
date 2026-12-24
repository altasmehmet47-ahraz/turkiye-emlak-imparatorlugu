import json
import math
import os
import time
import pygame

pygame.init()

W, H = 900, 650
ekran = pygame.display.set_mode((W, H), pygame.RESIZABLE | pygame.SCALED)
pygame.display.set_caption("Turkiye Emlak Imparatorlugu 3D")
saat = pygame.time.Clock()
DOSYA_ADI = "emlak_kayit.json"


def android_mi():
    return "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ


def kayit_yolu():
    aday_dizinler = []
    for env_key in ("ANDROID_PRIVATE", "EXTERNAL_STORAGE", "HOME"):
        val = os.environ.get(env_key)
        if val:
            aday_dizinler.append(val)
    try:
        aday_dizinler.append(os.path.dirname(os.path.abspath(__file__)))
    except NameError:
        pass
    aday_dizinler.append(os.getcwd())

    for dizin in aday_dizinler:
        if not dizin:
            continue
        try:
            os.makedirs(dizin, exist_ok=True)
            test_dosya = os.path.join(dizin, ".yazma_testi")
            with open(test_dosya, "w", encoding="utf-8") as tf:
                tf.write("ok")
            os.remove(test_dosya)
            return os.path.join(dizin, DOSYA_ADI)
        except OSError:
            continue
    return DOSYA_ADI


DOSYA = kayit_yolu()

if DOSYA != DOSYA_ADI and os.path.exists(DOSYA_ADI) and not os.path.exists(DOSYA):
    try:
        with open(DOSYA_ADI, "r", encoding="utf-8") as src, open(DOSYA, "w", encoding="utf-8") as dst:
            dst.write(src.read())
    except OSError:
        pass


def ekran_koordinati(pos):
    mx, my = pos
    cur_w, cur_h = ekran.get_size()
    if cur_w <= 0 or cur_h <= 0:
        return int(mx), int(my)
    return int(mx * W / cur_w), int(my * H / cur_h)


sehirler = {
    "Istanbul": ["Kucukcekmece", "Avcilar", "Bakirkoy", "Basaksehir", "Esenyurt", "Beylikduzu", "Fatih", "Besiktas", "Kadikoy", "Uskudar"],
    "Ankara": ["Cankaya", "Kecioren", "Yenimahalle"],
    "Izmir": ["Konak", "Bornova", "Karsiyaka"],
    "Antalya": ["Muratpasa", "Konyaalti", "Alanya"],
    "Bursa": ["Osmangazi", "Nilufer", "Yildirim"]
}
sehir_listesi = list(sehirler.keys())

sehir_bolgeleri = {
    "Istanbul": "Marmara",
    "Bursa": "Marmara",
    "Izmir": "Ege",
    "Antalya": "Akdeniz",
    "Ankara": "Ic Anadolu"
}

bolge_renkleri = {
    "Marmara": (55, 125, 195),
    "Ege": (45, 155, 120),
    "Akdeniz": (215, 125, 55),
    "Ic Anadolu": (155, 110, 50)
}

sehir_carpanlari = {
    "Istanbul": {"kira": 1.35, "satis": 1.30},
    "Izmir": {"kira": 1.15, "satis": 1.18},
    "Antalya": {"kira": 1.20, "satis": 1.22},
    "Ankara": {"kira": 1.05, "satis": 1.08},
    "Bursa": {"kira": 1.00, "satis": 1.05}
}

secili_sehir = 0
secili_ilce = 0
secili_arsa = 0
para = 300000
durum_paneli_acik = False

mulKler = {"Daire": 0, "Villa": 0, "Dukkan": 0, "AVM": 0, "Otel": 0, "Rezidans": 0, "Is Merkezi": 0}
mulK_fiyatlari = {"Daire": 100000, "Villa": 250000, "Dukkan": 180000, "AVM": 750000, "Otel": 1200000, "Rezidans": 900000, "Is Merkezi": 1100000}
kira_gelirleri = {"Daire": 5000, "Villa": 15000, "Dukkan": 10000, "AVM": 35000, "Otel": 30000, "Rezidans": 25000, "Is Merkezi": 28000}
katlar = [20, 50, 100, 150, 200]

sehir_arsa_fiyatlari = {
    "Istanbul": [100000, 80000, 180000, 130000, 70000, 90000, 160000, 250000, 220000, 190000],
    "Ankara": [90000, 85000, 75000],
    "Izmir": [120000, 100000, 110000],
    "Antalya": [110000, 95000, 130000],
    "Bursa": [85000, 90000, 75000]
}

arsalar = []
for sehir, ilce_listesi in sehirler.items():
    for i, ilce in enumerate(ilce_listesi):
        for no in range(1, 4):
            arsalar.append({
                "sehir": sehir,
                "ad": ilce + " Arsa " + str(no),
                "fiyat": sehir_arsa_fiyatlari[sehir][i] + no * 10000,
                "sahip": False,
                "kat": 0,
                "hedef_kat": 0,
                "son_kat_zamani": 0,
                "yatirim": 0
            })

insaat_fiyatlari = {20: 100000, 50: 220000, 100: 450000, 150: 700000, 200: 1000000}


def arsa_baslangici(sehir_no):
    return sum(len(sehirler[sehir_listesi[i]]) * 3 for i in range(sehir_no))


def secili_arsa_no():
    return arsa_baslangici(secili_sehir) + secili_ilce * 3


def arsa_satis_degeri(arsa):
    sehir = arsa.get("sehir", "Bursa")
    carpan = sehir_carpanlari.get(sehir, {"satis": 1.0})["satis"]
    toplam_maliyet = arsa.get("fiyat", 0) + arsa.get("yatirim", 0)
    kat_bonusu = arsa.get("kat", 0) * 1500
    return int((toplam_maliyet + kat_bonusu) * carpan)


def kaydet():
    veri = {
        "para": para,
        "mulKler": mulKler,
        "arsalar": arsalar,
        "secili_sehir": secili_sehir,
        "secili_ilce": secili_ilce
    }
    gecici = DOSYA + ".tmp"
    try:
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False)
        os.replace(gecici, DOSYA)
    except Exception as hata:
        print("Kayit hatasi:", hata)
        try:
            if os.path.exists(gecici):
                os.remove(gecici)
        except OSError:
            pass


if os.path.exists(DOSYA):
    try:
        with open(DOSYA, "r", encoding="utf-8") as f:
            veri = json.load(f)
        para = veri.get("para", para)
        if "mulKler" in veri and isinstance(veri["mulKler"], dict):
            for k in mulKler:
                if k in veri["mulKler"]:
                    mulKler[k] = veri["mulKler"][k]
        elif "ev_sayisi" in veri:
            mulKler["Daire"] = veri["ev_sayisi"]

        eski_arsalar = veri.get("arsalar", [])
        eski_harita = {a["ad"]: a for a in eski_arsalar if isinstance(a, dict) and "ad" in a}
        for arsa in arsalar:
            if arsa["ad"] in eski_harita:
                eski = eski_harita[arsa["ad"]]
                for anahtar in ("sahip", "kat", "hedef_kat", "son_kat_zamani", "yatirim"):
                    if anahtar in eski:
                        arsa[anahtar] = eski[anahtar]

        secili_sehir = veri.get("secili_sehir", 0)
        secili_ilce = veri.get("secili_ilce", 0)
        if not isinstance(secili_sehir, int):
            secili_sehir = 0
        if not isinstance(secili_ilce, int):
            secili_ilce = 0
        secili_sehir = max(0, min(secili_sehir, len(sehir_listesi) - 1))
        secili_ilce = max(0, min(secili_ilce, len(sehirler[sehir_listesi[secili_sehir]]) - 1))
    except Exception as hata:
        print("Kayit yukleme hatasi:", hata)

for arsa in arsalar:
    arsa.setdefault("hedef_kat", arsa.get("kat", 0))
    arsa.setdefault("son_kat_zamani", 0)
    if arsa.get("sahip") and arsa.get("yatirim", 0) == 0:
        arsa["yatirim"] = arsa.get("fiyat", 0) + insaat_fiyatlari.get(arsa.get("kat", 0), 0)

secili_arsa = secili_arsa_no()

font_cache = {}
try:
    OZEL_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "font.ttf")
except NameError:
    OZEL_FONT = "font.ttf"


def font_getir(boyut):
    if boyut not in font_cache:
        if os.path.exists(OZEL_FONT):
            font_cache[boyut] = pygame.font.Font(OZEL_FONT, boyut)
        else:
            try:
                font_cache[boyut] = pygame.font.SysFont("Arial", boyut, bold=True)
            except Exception:
                font_cache[boyut] = pygame.font.Font(None, boyut)
    return font_cache[boyut]


def yazi(metin, x, y, boyut=20, renk=(255, 255, 255)):
    ekran.blit(font_getir(boyut).render(str(metin), True, renk), (int(x), int(y)))


def buton(metin, rect, renk):
    pygame.draw.rect(ekran, renk, rect, border_radius=8)
    pygame.draw.rect(ekran, (255, 255, 255), rect, 2, border_radius=8)
    yazi(metin, rect[0] + 10, rect[1] + 8, 13)


def agac_ciz(x, y, boy=1):
    pygame.draw.rect(ekran, (105, 70, 40), (int(x - 3 * boy), int(y), int(6 * boy), int(13 * boy)))
    pygame.draw.circle(ekran, (30, 115, 65), (int(x), int(y - 8 * boy)), int(12 * boy))
    pygame.draw.circle(ekran, (45, 145, 75), (int(x - 7 * boy), int(y - 3 * boy)), int(8 * boy))
    pygame.draw.circle(ekran, (55, 155, 80), (int(x + 7 * boy), int(y - 3 * boy)), int(8 * boy))


def kutu_3d(x, y, w, h, d, on_renk, yan_renk, ust_renk):
    pygame.draw.rect(ekran, on_renk, (x, y, w, h))
    yan = [(x + w, y), (x + w + d, y - d // 2), (x + w + d, y + h - d // 2), (x + w, y + h)]
    pygame.draw.polygon(ekran, yan_renk, yan)
    ust = [(x, y), (x + d, y - d // 2), (x + w + d, y - d // 2), (x + w, y)]
    pygame.draw.polygon(ekran, ust_renk, ust)


def gokdelen_ciz(x, taban, genislik, kat, renk):
    yukseklik = {20: 34, 50: 47, 100: 62, 150: 77, 200: 91}.get(kat, 34)
    ust = taban - yukseklik
    merkez = x + genislik // 2

    pygame.draw.ellipse(ekran, (25, 35, 42), (x - 8, taban - 4, genislik + 26, 10))

    if kat == 20:
        bx, bw, d = x + 6, genislik - 16, 12
        kutu_3d(bx, ust, bw, yukseklik, d, (140, 165, 185), (75, 95, 115), (190, 210, 225))
        pygame.draw.rect(ekran, (55, 110, 145), (bx + 4, ust + 4, bw - 8, yukseklik - 8))
        for wy in range(ust + 8, taban - 4, 7):
            for wx in range(bx + 7, bx + bw - 5, 12):
                pygame.draw.rect(ekran, (255, 220, 135), (wx, wy, 5, 4))

    elif kat == 50:
        bx, bw, d = x + 16, 50, 14
        kutu_3d(bx, ust, bw, yukseklik, d, (45, 75, 110), (25, 42, 68), (85, 120, 155))
        pygame.draw.rect(ekran, (35, 125, 170), (bx + 4, ust + 4, bw - 8, yukseklik - 8))
        for wx in range(bx + 9, bx + bw - 4, 10):
            pygame.draw.line(ekran, (185, 225, 245), (wx, ust + 5), (wx, taban - 4), 1)
        for wy in range(ust + 10, taban - 3, 7):
            pygame.draw.line(ekran, (100, 180, 210), (bx + 4, wy), (bx + bw - 4, wy), 1)
        pygame.draw.polygon(ekran, (65, 85, 110), [(bx, ust), (merkez + 4, ust - 12), (bx + bw + d, ust - d // 2)])
        pygame.draw.line(ekran, (255, 220, 100), (merkez + 4, ust - 12), (merkez + 4, ust - 19), 2)

    elif kat == 100:
        bx, bw, d = x + 10, 58, 15
        alt_h = int(yukseklik * 0.58)
        kutu_3d(bx, taban - alt_h, bw, alt_h, d, (60, 82, 108), (32, 46, 66), (110, 135, 160))
        ust_h = yukseklik - alt_h
        ust_x, ust_bw = bx + 9, bw - 18
        kutu_3d(ust_x, ust, ust_bw, ust_h, 11, (75, 105, 135), (40, 60, 85), (135, 165, 190))
        for wy in range(ust + 6, taban - 3, 8):
            sol = ust_x + 4 if wy < taban - alt_h else bx + 5
            sag = ust_x + ust_bw - 4 if wy < taban - alt_h else bx + bw - 4
            for wx in range(sol, sag, 9):
                pygame.draw.rect(ekran, (255, 225, 140), (wx, wy, 4, 4))

    elif kat == 150:
        kule_w, d = 24, 10
        for bx in (x + 11, x + 46):
            kutu_3d(bx, ust + 9, kule_w, yukseklik - 9, d, (52, 76, 108), (28, 42, 65), (95, 125, 155))
            for wy in range(ust + 15, taban - 3, 8):
                for wx in range(bx + 5, bx + kule_w - 3, 7):
                    pygame.draw.rect(ekran, (255, 225, 145), (wx, wy, 4, 4))
            pygame.draw.polygon(ekran, (85, 105, 130), [(bx, ust + 9), (bx + kule_w // 2 + 4, ust - 4), (bx + kule_w + d, ust + 4)])
        pygame.draw.rect(ekran, (140, 185, 210), (x + 35, taban - 26, 15, 7))

    else:
        bx, bw, d = x + 22, 38, 12
        kutu_3d(bx, ust + 18, bw, yukseklik - 18, d, (38, 65, 98), (20, 35, 58), (85, 125, 165))
        pygame.draw.rect(ekran, (35, 118, 165), (bx + 4, ust + 21, bw - 8, yukseklik - 23))
        for wy in range(ust + 25, taban - 3, 7):
            for wx in range(bx + 8, bx + bw - 5, 8):
                pygame.draw.rect(ekran, (255, 230, 145), (wx, wy, 4, 4))
        pygame.draw.polygon(ekran, (75, 105, 135), [(bx, ust + 18), (merkez + 2, ust - 6), (bx + bw + d, ust + 12)])
        pygame.draw.line(ekran, (220, 225, 235), (merkez + 2, ust - 6), (merkez + 2, ust - 22), 3)
        pygame.draw.circle(ekran, (255, 55, 45), (merkez + 2, ust - 23), 3)

    yazi(str(kat) + " KAT", x + 5, max(92, ust - 21), 12, (255, 240, 140))


def insaat_ciz(x, taban, genislik, gorunen_kat, hedef_kat):
    yukseklik = {20: 34, 50: 47, 100: 62, 150: 77, 200: 91}.get(
        gorunen_kat, 12 + int(min(hedef_kat, 200) * 0.395)
    )
    ust = taban - yukseklik
    pygame.draw.line(ekran, (230, 165, 55), (x - 9, ust - 5), (x - 9, taban), 3)
    pygame.draw.line(ekran, (230, 165, 55), (x + genislik + 9, ust - 5), (x + genislik + 9, taban), 3)
    for sy in range(ust + 5, taban, 13):
        pygame.draw.line(ekran, (230, 165, 55), (x - 9, sy), (x + genislik + 9, sy), 1)
    vinc_x = x + genislik + 16
    pygame.draw.line(ekran, (255, 185, 40), (vinc_x, ust - 8), (vinc_x, taban - 3), 4)
    pygame.draw.line(ekran, (255, 185, 40), (vinc_x - 38, ust - 8), (vinc_x + 38, ust - 8), 4)
    pygame.draw.line(ekran, (255, 185, 40), (vinc_x - 15, ust - 8), (vinc_x, ust - 25), 3)
    hareket = int(time.monotonic() * 25) % 18
    halat_y = ust + hareket
    pygame.draw.line(ekran, (35, 35, 35), (vinc_x + 25, ust - 7), (vinc_x + 25, halat_y + 8), 2)
    pygame.draw.rect(ekran, (255, 180, 40), (vinc_x + 19, halat_y + 5, 13, 8))
    yazi("INSAAT SURUYOR", x - 7, max(92, ust - 23), 10, (255, 220, 100))


def bulut_ciz(x, y):
    pygame.draw.circle(ekran, (245, 250, 255), (x, y), 12)
    pygame.draw.circle(ekran, (245, 250, 255), (x + 15, y - 7), 15)
    pygame.draw.circle(ekran, (245, 250, 255), (x + 31, y), 12)
    pygame.draw.rect(ekran, (245, 250, 255), (x, y, 31, 12))


def marti_ciz(x, y, kanat):
    k = int(math.sin(kanat) * 4)
    pygame.draw.line(ekran, (245, 245, 250), (x - 6, y + k), (x, y), 2)
    pygame.draw.line(ekran, (245, 245, 250), (x, y), (x + 6, y + k), 2)


def araba_ciz(x, y, renk, gece_mi):
    pygame.draw.rect(ekran, renk, (x, y, 48, 15), border_radius=5)
    pygame.draw.polygon(ekran, renk, [(x + 9, y), (x + 17, y - 9), (x + 36, y - 9), (x + 43, y)])
    pygame.draw.rect(ekran, (130, 205, 235), (x + 18, y - 7, 15, 7))
    pygame.draw.circle(ekran, (25, 25, 30), (x + 10, y + 14), 5)
    pygame.draw.circle(ekran, (25, 25, 30), (x + 38, y + 14), 5)
    if gece_mi > 0.35:
        far_konisi = [(x + 48, y + 6), (x + 76, y - 2), (x + 76, y + 14)]
        pygame.draw.polygon(ekran, (255, 245, 165), far_konisi)


def lamba_ciz(x, y, gece_mi):
    pygame.draw.line(ekran, (50, 55, 65), (x, y), (x, y - 24), 2)
    pygame.draw.circle(ekran, (255, 235, 140) if gece_mi > 0.3 else (170, 180, 190), (x, y - 25), 3)
    if gece_mi > 0.35:
        pygame.draw.circle(ekran, (255, 220, 120), (x, y - 25), 6, 1)


def insan_ciz(x, y, zaman, renk):
    x = int(x)
    y = int(y)
    adim = math.sin(zaman * 8) * 4
    pygame.draw.ellipse(ekran, (35, 45, 35), (x - 5, y + 10, 11, 4))
    pygame.draw.circle(ekran, (235, 190, 150), (x, y - 10), 4)
    pygame.draw.line(ekran, renk, (x, y - 6), (x, y + 5), 3)
    pygame.draw.line(ekran, renk, (x, y - 3), (x - 5, y + adim), 2)
    pygame.draw.line(ekran, renk, (x, y - 3), (x + 5, y - adim), 2)
    pygame.draw.line(ekran, (35, 35, 45), (x, y + 5), (x - 4 + adim, y + 12), 2)
    pygame.draw.line(ekran, (35, 35, 45), (x, y + 5), (x + 4 - adim, y + 12), 2)


def yayalari_ciz():
    simdi = time.monotonic()
    renkler = [
        (200, 65, 65),
        (55, 100, 190),
        (220, 180, 60),
        (150, 80, 180),
        (50, 140, 100),
        (220, 110, 55)
    ]
    for i in range(6):
        x = 12 + ((simdi * (13 + i * 2) + i * 27) % 78)
        insan_ciz(x, 198, simdi + i, renkler[i])
    for i in range(6):
        x = 810 + ((simdi * (12 + i * 2) + i * 31) % 78)
        insan_ciz(x, 198, simdi + i + 10, renkler[5 - i])


def renk_karistir(a, b, miktar):
    return tuple(int(a[i] + (b[i] - a[i]) * miktar) for i in range(3))


def istanbul_bogazi_ciz(simdi, isik, gece):
    deniz_rengi = renk_karistir((12, 32, 68), (28, 105, 168), isik)
    pygame.draw.rect(ekran, deniz_rengi, (0, 168, W, 30))

    gx, gy = 72, 130
    pygame.draw.rect(ekran, renk_karistir((50, 55, 70), (145, 138, 125), isik), (gx, gy, 18, 42))
    pygame.draw.polygon(ekran, (95, 70, 55), [(gx - 2, gy), (gx + 9, gy - 16), (gx + 20, gy)])
    pygame.draw.circle(ekran, (255, 225, 130), (gx + 9, gy + 10), 2)

    kopru_renk = renk_karistir((80, 95, 120), (210, 218, 228), isik)
    k1, k2 = 315, 595
    pygame.draw.rect(ekran, kopru_renk, (k1, 126, 10, 46))
    pygame.draw.rect(ekran, kopru_renk, (k2, 126, 10, 46))
    pygame.draw.line(ekran, kopru_renk, (230, 152), (690, 152), 4)
    for hx in range(k1 + 5, k2 + 5, 10):
        t = (hx - (k1 + 5)) / float(k2 - k1)
        hy = int(126 + math.sin(t * math.pi) * 24)
        pygame.draw.line(ekran, kopru_renk, (hx, hy), (hx, 152), 1)
    if gece > 0.25:
        kopru_isik = (255, 90, 140) if int(simdi) % 2 == 0 else (90, 210, 255)
        for lx in range(k1 + 10, k2, 22):
            pygame.draw.circle(ekran, kopru_isik, (lx, 152), 2)

    vx = int((simdi * 26) % 980) - 80
    pygame.draw.polygon(ekran, (240, 242, 245), [(vx, 179), (vx + 46, 179), (vx + 40, 186), (vx + 6, 186)])
    pygame.draw.rect(ekran, (255, 255, 255), (vx + 8, 173, 28, 6))
    pygame.draw.rect(ekran, (235, 195, 45), (vx + 22, 166, 6, 7))
    pygame.draw.line(ekran, (190, 225, 245), (vx - 2, 186), (vx - 18, 186), 2)

    for i in range(4):
        mx = int((simdi * (22 + i * 5) + i * 210) % 940) - 20
        my = 112 + (i % 2) * 14
        marti_ciz(mx, my, simdi * 6 + i)


GUN_SURESI = 240
oyun_baslangic = time.monotonic()


def gun_durumu():
    gecen = (time.monotonic() - oyun_baslangic) % GUN_SURESI
    oran = gecen / GUN_SURESI
    saat_oyun = int(oran * 24)
    dakika_oyun = int((oran * 24 * 60) % 60)
    isik = max(0.0, math.sin((oran * 2 * math.pi) - math.pi / 2))
    return oran, saat_oyun, dakika_oyun, isik


def sehir_manzarasi():
    simdi = time.monotonic()
    oran, oyun_saati, oyun_dakika, isik = gun_durumu()
    gece = 1.0 - isik
    gunduz_rengi = (105, 185, 230)
    gece_rengi = (12, 20, 48)
    gok_rengi = renk_karistir(gece_rengi, gunduz_rengi, isik)
    pygame.draw.rect(ekran, gok_rengi, (0, 90, W, 135))

    x_gunes = int(450 + math.cos(oran * 2 * math.pi) * 390)
    y_gunes = int(155 - math.sin(oran * 2 * math.pi) * 48)
    x_ay = int(450 + math.cos((oran + 0.5) * 2 * math.pi) * 390)
    y_ay = int(155 - math.sin((oran + 0.5) * 2 * math.pi) * 48)

    if isik > 0.08:
        gunes_rengi = renk_karistir((235, 115, 75), (255, 230, 105), min(1.0, isik * 1.5))
        pygame.draw.circle(ekran, gunes_rengi, (x_gunes, y_gunes), 23)
        for aci in range(0, 360, 45):
            rad = math.radians(aci)
            pygame.draw.line(
                ekran,
                gunes_rengi,
                (x_gunes + math.cos(rad) * 30, y_gunes + math.sin(rad) * 30),
                (x_gunes + math.cos(rad) * 38, y_gunes + math.sin(rad) * 38),
                3,
            )

    if gece > 0.12:
        pygame.draw.circle(ekran, (235, 240, 220), (x_ay, y_ay), 18)
        pygame.draw.circle(ekran, gok_rengi, (x_ay + 7, y_ay - 5), 16)
        yildizlar = [
            (35, 108), (105, 145), (180, 112), (255, 155), (330, 105), (405, 135),
            (485, 108), (560, 150), (635, 112), (710, 145), (790, 105), (860, 155),
            (145, 175), (300, 180), (520, 175), (680, 180), (835, 125)
        ]
        for sx, sy in yildizlar:
            parlaklik = int(100 + 155 * gece)
            pygame.draw.circle(ekran, (parlaklik, parlaklik, min(255, parlaklik)), (sx, sy), 1 if gece < 0.6 else 2)

    bulut_ciz(int((simdi * 12) % 1050) - 100, 125)
    bulut_ciz(int((simdi * 8 + 400) % 1050) - 100, 155)

    if sehir_listesi[secili_sehir] == "Istanbul":
        istanbul_bogazi_ciz(simdi, isik, gece)
    else:
        uzak_binalar = [
            (5, 55, 65), (75, 50, 85), (145, 55, 55), (215, 60, 95),
            (295, 45, 70), (355, 65, 90), (440, 50, 60), (505, 60, 105),
            (585, 50, 75), (650, 55, 90), (820, 55, 80)
        ]
        bina_rengi = renk_karistir((35, 48, 78), (135, 155, 170), isik)
        cam_rengi = renk_karistir((255, 220, 125), (80, 115, 145), isik)
        for bx, bw, bh in uzak_binalar:
            ust = 210 - bh
            pygame.draw.rect(ekran, bina_rengi, (bx, ust, bw, bh))
            for wx in range(bx + 7, bx + bw - 5, 15):
                for wy in range(ust + 10, 205, 17):
                    pygame.draw.rect(ekran, cam_rengi, (wx, wy, 7, 8))

    park_rengi = renk_karistir((20, 65, 55), (65, 145, 85), isik)
    pygame.draw.rect(ekran, park_rengi, (0, 195, W, 30))

    for tx in [25, 55, 290, 320, 570, 600, 850, 880]:
        agac_ciz(tx, 195, 0.7)

    for lx in [95, 260, 535, 805]:
        lamba_ciz(lx, 206, gece)

    baslangic = secili_arsa_no()
    arsa_xleri = [105, 385, 665]

    for i in range(3):
        arsa_no = baslangic + i
        arsa = arsalar[arsa_no]
        x = arsa_xleri[i]
        pygame.draw.rect(ekran, (75, 135, 85), (x, 185, 125, 25))

        if secili_arsa == arsa_no:
            pygame.draw.rect(ekran, (255, 225, 60), (x - 4, 89, 133, 122), 3)

        hedef = arsa.get("hedef_kat", arsa["kat"])

        if arsa["sahip"] and hedef > 0:
            renkler = [(185, 195, 210), (165, 185, 205), (195, 180, 155)]
            if arsa["kat"] > 0:
                gokdelen_ciz(x + 18, 190, 90, arsa["kat"], renkler[i])
            if arsa["kat"] < hedef:
                insaat_ciz(x + 18, 190, 90, arsa["kat"], hedef)
        elif arsa["sahip"]:
            pygame.draw.rect(ekran, (70, 175, 85), (x + 10, 175, 105, 15))
            yazi("SENIN ARSAN", x + 18, 177, 11)
        else:
            pygame.draw.rect(ekran, (120, 125, 110), (x + 10, 180, 105, 10))
            yazi("SATILIK", x + 33, 180, 11)

        yazi("ARSA " + str(i + 1), x + 35, 195, 10)

    yayalari_ciz()

    pygame.draw.rect(ekran, (48, 53, 62), (0, 215, W, 12))
    yol_hareket = int(simdi * 45) % 100
    for rx in range(-100 + yol_hareket, W, 100):
        pygame.draw.rect(ekran, (240, 225, 170), (rx, 220, 45, 2))

    araba1 = int((simdi * 65) % 1000) - 50
    araba2 = int((simdi * 48 + 450) % 1000) - 50
    araba_ciz(araba1, 209, (190, 55, 55), gece)
    araba_ciz(araba2, 224, (45, 90, 175), gece)


def insaatlari_guncelle():
    global mesaj
    simdi = time.monotonic()
    for arsa in arsalar:
        hedef = arsa.get("hedef_kat", arsa["kat"])
        if hedef > arsa["kat"]:
            son_zaman = arsa.get("son_kat_zamani", 0)
            if son_zaman > simdi:
                son_zaman = simdi
                arsa["son_kat_zamani"] = simdi
            if simdi - son_zaman >= 0.12:
                arsa["kat"] += 1
                arsa["son_kat_zamani"] = simdi
                if arsa["kat"] >= hedef:
                    arsa["kat"] = hedef
                    arsa["hedef_kat"] = hedef
                    mesaj = str(hedef) + " katli gokdelen tamamlandi!"
                    kaydet()


def kira_hesapla():
    kazanc = sum(miktar * kira_gelirleri.get(bina, 0) for bina, miktar in mulKler.items())
    for arsa in arsalar:
        sehir = arsa.get("sehir", "Bursa")
        carpan = sehir_carpanlari.get(sehir, {"kira": 1.0})["kira"]
        kazanc += int(arsa["kat"] * 500 * carpan)
    return kazanc


def durum_panelini_ciz():
    pygame.draw.rect(ekran, (16, 26, 46), (170, 145, 560, 320), border_radius=12)
    pygame.draw.rect(ekran, (255, 220, 80), (170, 145, 560, 320), 2, border_radius=12)
    yazi("IMPARATORLUK DURUM RAPORU", 195, 162, 20, (255, 220, 80))

    toplam_mulk = sum(mulKler.values())
    sahip_arsa = sum(1 for a in arsalar if a["sahip"])
    gokdelen_sayisi = sum(1 for a in arsalar if a["kat"] > 0)
    toplam_kat = sum(a["kat"] for a in arsalar)
    aktif_kira = kira_hesapla()

    satirlar = [
        "Nakit Bakiye: {:,} TL".format(para),
        "Toplam Mulk Sayisi: {}".format(toplam_mulk),
        "Sahip Olunan Arsa: {} / {}".format(sahip_arsa, len(arsalar)),
        "Gokdelen Sayisi: {} (Toplam {} Kat)".format(gokdelen_sayisi, toplam_kat),
        "Kira Geliri (60 sn / Manuel): {:,} TL".format(aktif_kira),
        "Kapatmak icin 'Durumum'a veya panele tikla."
    ]
    for idx, satir in enumerate(satirlar):
        renk = (180, 220, 255) if idx == len(satirlar) - 1 else (235, 240, 245)
        yazi(satir, 195, 202 + idx * 36, 15, renk)


def tiklama_isle(x, y):
    global secili_sehir, secili_ilce, secili_arsa, para, durum_paneli_acik, mesaj

    if durum_paneli_acik:
        if not (460 <= x <= 645 and 612 <= y <= 644):
            durum_paneli_acik = False
            return

    if 250 <= y <= 280:
        for i in range(len(sehir_listesi)):
            sol = 20 + i * 174
            if sol <= x <= sol + 165:
                secili_sehir = i
                secili_ilce = 0
                secili_arsa = secili_arsa_no()
                mesaj = sehir_listesi[i] + " (" + sehir_bolgeleri[sehir_listesi[i]] + ") secildi!"
                kaydet()

    if 310 <= y <= 370:
        aktif_ilceler = sehirler[sehir_listesi[secili_sehir]]
        for i in range(len(aktif_ilceler)):
            sol = 20 + (i % 5) * 175
            ust = 310 + (i // 5) * 32
            if sol <= x <= sol + 160 and ust <= y <= ust + 28:
                secili_ilce = i
                secili_arsa = secili_arsa_no()
                mesaj = aktif_ilceler[i] + " secildi!"
                kaydet()

    if 405 <= y <= 460:
        for i in range(3):
            sol = 20 + i * 295
            if sol <= x <= sol + 275:
                arsa_no = secili_arsa_no() + i
                secili_arsa = arsa_no
                arsa = arsalar[arsa_no]
                if not arsa["sahip"]:
                    if para >= arsa["fiyat"]:
                        para -= arsa["fiyat"]
                        arsa["sahip"] = True
                        arsa["yatirim"] = arsa["fiyat"]
                        mesaj = "Arsa satin alindi!"
                        kaydet()
                    else:
                        mesaj = "Arsa icin paran yetersiz!"
                else:
                    mesaj = "Arsan secildi! Satmak icin 'Arsa Sat'a bas."

    if 485 <= y <= 525:
        arsa = arsalar[secili_arsa]
        if arsa["sahip"]:
            if arsa.get("hedef_kat", arsa["kat"]) > arsa["kat"]:
                mesaj = "Mevcut insaatin bitmesini bekle!"
            else:
                for i, kat in enumerate(katlar):
                    sol = 15 + i * 177
                    if sol <= x <= sol + 165:
                        mevcut_kat = arsa["kat"]
                        if kat <= mevcut_kat:
                            mesaj = "Daha yuksek kat secmelisin!"
                        else:
                            fark = insaat_fiyatlari[kat] - insaat_fiyatlari.get(mevcut_kat, 0)
                            if para >= fark:
                                para -= fark
                                arsa["hedef_kat"] = kat
                                arsa["yatirim"] = arsa.get("yatirim", arsa["fiyat"]) + fark
                                arsa["son_kat_zamani"] = time.monotonic()
                                mesaj = str(kat) + " katli insaat basladi!"
                                kaydet()
                            else:
                                mesaj = "Yukseltme icin paran yetersiz!"
        else:
            mesaj = "Once bir arsa satin almalisin!"

    if 550 <= y <= 610:
        for ad, sol, ust in mulk_butonlari:
            if sol <= x <= sol + 210 and ust <= y <= ust + 28:
                fiyat = mulK_fiyatlari[ad]
                if para >= fiyat:
                    para -= fiyat
                    mulKler[ad] += 1
                    mesaj = ad + " satin alindi!"
                    kaydet()
                else:
                    mesaj = ad + " icin paran yetersiz!"

    if 612 <= y <= 644:
        if 50 <= x <= 235:
            kazanc = kira_hesapla()
            para += kazanc
            mesaj = "{:,} TL kira kazandin!".format(kazanc)
            kaydet()
        elif 255 <= x <= 440:
            arsa = arsalar[secili_arsa]
            if not arsa["sahip"]:
                mesaj = "Secili arsa sana ait degil!"
            elif arsa.get("hedef_kat", arsa["kat"]) > arsa["kat"]:
                mesaj = "Insaat bitmeden arsayi satamazsin!"
            else:
                satis = arsa_satis_degeri(arsa)
                para += satis
                arsa["sahip"] = False
                arsa["kat"] = 0
                arsa["hedef_kat"] = 0
                arsa["yatirim"] = 0
                mesaj = "{} {:,} TL'ye satildi!".format(arsa["ad"], satis)
                kaydet()
        elif 460 <= x <= 645:
            durum_paneli_acik = not durum_paneli_acik
        elif 665 <= x <= 850:
            kaydet()
            mesaj = "Oyunun kaydedildi!"


mesaj = "Imparatorlugunu buyutmeye basla!"
calisiyor = True
son_kira_zamani = time.monotonic()
son_dokunma_zamani = 0.0

mulk_butonlari = [
    ("Daire", 10, 550), ("Villa", 230, 550), ("Dukkan", 450, 550), ("AVM", 670, 550),
    ("Otel", 120, 582), ("Rezidans", 340, 582), ("Is Merkezi", 560, 582)
]

while calisiyor:
    insaatlari_guncelle()

    simdi_mono = time.monotonic()
    if simdi_mono - son_kira_zamani >= 60:
        kazanc = kira_hesapla()
        para += kazanc
        son_kira_zamani = simdi_mono
        mesaj = "Otomatik kira: {:,} TL".format(kazanc)
        kaydet()

    ekran.fill((22, 32, 52))
    pygame.draw.rect(ekran, (10, 18, 32), (0, 0, W, 90))
    yazi("TURKIYE EMLAK IMPARATORLUGU 3D", 20, 8, 25, (255, 220, 80))
    yazi("Bakiye: {:,} TL".format(para), 20, 40, 21, (100, 240, 150))
    yazi(mesaj, 360, 55, 13, (255, 230, 120))

    _, oyun_saati, oyun_dakika, _ = gun_durumu()
    yazi("Saat: {:02d}:{:02d}".format(oyun_saati, oyun_dakika), 755, 12, 17, (180, 220, 255))
    yazi("Gece-Gunduz", 755, 38, 12, (180, 220, 255))

    sehir_manzarasi()

    aktif_sehir_adi = sehir_listesi[secili_sehir]
    aktif_bolge_adi = sehir_bolgeleri.get(aktif_sehir_adi, "Bolge")
    aktif_bolge_renk = bolge_renkleri.get(aktif_bolge_adi, (255, 220, 80))

    yazi("TURKIYE SEHIRLERI", 20, 225, 17, (255, 220, 80))
    pygame.draw.rect(ekran, aktif_bolge_renk, (235, 225, 150, 20), border_radius=5)
    yazi("Bolge: " + aktif_bolge_adi, 243, 228, 12, (255, 255, 255))

    for i, sehir in enumerate(sehir_listesi):
        sx = 20 + i * 174
        renk = (220, 160, 40) if i == secili_sehir else (55, 85, 125)
        pygame.draw.rect(ekran, renk, (sx, 250, 165, 30), border_radius=6)
        b_renk = bolge_renkleri.get(sehir_bolgeleri.get(sehir, ""), (255, 255, 255))
        pygame.draw.circle(ekran, b_renk, (sx + 14, 265), 5)
        yazi(sehir, sx + 25, 256, 14)

    aktif_ilceler = sehirler[aktif_sehir_adi]
    yazi(aktif_sehir_adi.upper() + " ILCELERI", 20, 285, 17, (255, 220, 80))

    for i, ilce in enumerate(aktif_ilceler):
        ix, iy = 20 + (i % 5) * 175, 310 + (i // 5) * 32
        renk = (220, 160, 40) if i == secili_ilce else (55, 85, 125)
        pygame.draw.rect(ekran, renk, (ix, iy, 160, 28), border_radius=6)
        yazi(ilce, ix + 8, iy + 6, 13)

    baslangic = secili_arsa_no()
    yazi("ARSA SATIN AL / SAT: " + aktif_ilceler[secili_ilce], 20, 380, 18, (255, 220, 80))

    for i in range(3):
        arsa_no = baslangic + i
        arsa = arsalar[arsa_no]
        ax = 20 + i * 295
        renk = (45, 125, 85) if arsa["sahip"] else (55, 75, 110)
        pygame.draw.rect(ekran, renk, (ax, 405, 275, 55), border_radius=10)
        if secili_arsa == arsa_no:
            pygame.draw.rect(ekran, (255, 225, 80), (ax, 405, 275, 55), 2, border_radius=10)
        yazi(arsa["ad"], ax + 10, 410, 15)
        if arsa["sahip"]:
            satis_fiyati = arsa_satis_degeri(arsa)
            yazi("Satis: {:,} TL".format(satis_fiyati), ax + 10, 435, 13, (120, 255, 150))
            yazi("SENIN", ax + 205, 435, 13, (120, 255, 150))
        else:
            yazi("{:,} TL".format(arsa["fiyat"]), ax + 10, 435, 14, (255, 220, 100))

    mevcut_kat = arsalar[secili_arsa]["kat"]
    hedef_kat = arsalar[secili_arsa].get("hedef_kat", mevcut_kat)
    yazi("GOKDELEN: " + arsalar[secili_arsa]["ad"], 20, 465, 17, (255, 220, 80))

    if hedef_kat > mevcut_kat:
        yazi("Insaat: " + str(mevcut_kat) + "/" + str(hedef_kat) + " kat", 600, 465, 15, (255, 190, 70))
    elif mevcut_kat > 0:
        yazi("Mevcut: " + str(mevcut_kat) + " kat", 600, 465, 15, (120, 255, 150))

    for i, kat in enumerate(katlar):
        fark = max(0, insaat_fiyatlari[kat] - insaat_fiyatlari.get(mevcut_kat, 0))
        etiket = "{} Kat ({}K)".format(kat, fark // 1000)
        buton(etiket, (15 + i * 177, 485, 165, 40), (45, 95, 160))

    yazi("BINA SATIN AL", 20, 530, 16, (255, 220, 80))

    for ad, bx, by in mulk_butonlari:
        buton(ad + " " + "{:,}".format(mulK_fiyatlari[ad]), (bx, by, 210, 28), (100, 75, 145))

    buton("Kira Topla", (50, 612, 185, 32), (35, 130, 75))
    buton("Arsa Sat", (255, 612, 185, 32), (165, 65, 55))
    buton("Durumum", (460, 612, 185, 32), (100, 75, 145))
    buton("Kaydet", (665, 612, 185, 32), (135, 100, 45))

    if durum_paneli_acik:
        durum_panelini_ciz()

    pygame.display.flip()

    for olay in pygame.event.get():
        if olay.type == pygame.QUIT:
            kaydet()
            calisiyor = False

        if olay.type == pygame.VIDEORESIZE:
            pass

        if olay.type == pygame.FINGERDOWN:
            x = int(olay.x * W)
            y = int(olay.y * H)
            son_dokunma_zamani = time.monotonic()
            tiklama_isle(x, y)

        elif olay.type == pygame.MOUSEBUTTONDOWN:
            if time.monotonic() - son_dokunma_zamani < 0.08:
                continue
            x, y = ekran_koordinati(olay.pos)
            tiklama_isle(x, y)

    saat.tick(30)

pygame.quit()
