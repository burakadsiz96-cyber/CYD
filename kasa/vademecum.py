"""VADE MECUM — CYD 2.8" (ESP32-2432S028R) için deri ciltli cep el kitabı kasası.

"Vade mecum" (Lat. "yanımda gel"): hekimlerin cepte taşıdığı başvuru kitabı. Cihaz, dik duran bir kitap:
  * Ön kapak (A): ekran, varak çerçeveli bir levha gibi kapakta; üstte yaldız başlık plakası,
    altta Asklepios asalı arma, ön kenar köşelerinde pirinç köşelikler.
  * Sayfa bloğu (C): krem; baş, kuyruk ve ön kenarda sayfa çizgileri. Ön kenardaki bazı "sayfa
    aralıkları" havalandırma yarığıdır. Portlar başta (USB-C, şarj, anahtar).
  * Sırt (D): yuvarlak, kabartma bantlı; içinde kalem tüneli. Tepedeki kapitalbant = kalem başlığı.
  * Kırmızı kurdele ayraç: anahtarlık.
  * Arka kapak (B): çapraz şövale ayağı (fotoğraf çerçevesi gibi) kitabı dik ve yan durdurur.

Kitap koordinatları (dikey kullanım): X sırttan ön kenara, Y kuyruktan başa, Z arka kapaktan ön kapağa.
Ekran z=T'de +z'ye bakar. Birim mm. Baskı: FDM PETG/PLA, 0.4 nozul, destek yok.
Ölç ve düzelt: delik aralığı, ekran kayması, usb_x, sd_x, kalem çapı/boyu.

Check: cad model dfm "$ID" --process printing --technology fdm --material petg
"""

import math
from functools import lru_cache, reduce

import build123d as bd
from cad import model
from cad.build123d import memo

ENGRAVE = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"   # gravür levhası harfi

# ============================================================== CYD kartı (dikey: uzun kenar Y boyunca)
PCB_W, PCB_H, PCB_T = 50.0, 87.0, 1.6
LCD_W, LCD_H, LCD_T = 50.0, 70.0, 4.0
VIEW_W, VIEW_H = 43.2, 57.6
CARD_T = 11.0                              # kartın toplam kalınlığı (LCD + kart + arka parçalar), ölçüldü
BACK_PARTS = CARD_T - LCD_T - PCB_T        # 5.4: microSD yuvası, konnektörler
CLR = 0.3
HOLE_X = model.param("delik_araligi_kisa", 42.0, min=36, max=46, unit="mm")
HOLE_Y = model.param("delik_araligi_uzun", 78.0, min=70, max=82, unit="mm")
VIEW_DY = model.param("ekran_kaydirma", -3.3, min=-6, max=6, unit="mm")    # görüntü alanının kart ortasına göre kayması (+ USB tarafı); ölçüldü: USB kenarına 18 mm
LCD_DY = model.param("cam_kaydirma", -1.7, min=-6, max=6, unit="mm")       # camın (70x50) kart ortasına göre kayması (+ USB tarafı); fotoğraftan
USB_X = model.param("usb_x", 35.0, min=28, max=46, unit="mm")              # kartın USB-C'si (kitabın sırtından); karttaki ölçü (bir montaj deliğinden 22,85 mm), kart 180° dönük: 2*XB - 38,8
P1_X = 46.0                                # kartın P1 konnektörü (fotoğrafta ~46 mm; kart 180° dönük)
USB_SIGN = -1                              # kartın USB-C ve P1 kenarı kuyrukta (-y): kart kasada ekran dik dururken USB altta (kullanıcının fotoğrafı)
STYLUS_D = model.param("kalem_cap", 5.0, min=3.5, max=5.6, unit="mm")
STYLUS_L = model.param("kalem_boy", 87.0, min=60, max=98, unit="mm")
STRUT_STOP = model.param("ayak_acisi", 40.0, min=30, max=50, unit="deg")

# ============================================================== kitap
W, H, T = 69.0, 107.0, 25.8                # 6,9 x 10,7 x 2,6 cm
SP = 8.5                                   # sırt genişliği
A_T, B_T, SQ = 2.8, 3.0, 2.0               # ön/arka kapak kalınlığı, kapak payı
ZC0, ZC1 = B_T, T - A_T                    # sayfa bloğu z: 3.0 .. 23.0
CX0, CX1, CY0, CY1 = SP, W - SQ, SQ, H - SQ
XB = 36.9                                  # kart merkezi (ekran kapakta önceki oranla aynı yerde)
YB = H / 2
KX0, KX1 = XB - PCB_W / 2 - CLR, XB + PCB_W / 2 + CLR   # kart boşluğu
KY0, KY1 = YB - PCB_H / 2 - CLR, YB + PCB_H / 2 + CLR
Z_PCB1 = ZC1 - LCD_T                       # kart ön yüzü 19.0
Z_PCB0 = Z_PCB1 - PCB_T                    # 17.4
Z_LOW = Z_PCB0 - BACK_PARTS                # 12.0: kartın altındaki parçaların başladığı yükseklik
LX0, LX1, LY0, LY1 = CX0 + 1.6, CX1 - 1.3, CY0 + 2.4, CY1 - 2.4   # kartın altındaki geniş boşluk (pil, TP4056, MT3608)
LCD_Y = YB + USB_SIGN * LCD_DY            # camın merkezi (dünya y)
VIEW_Y = YB + USB_SIGN * VIEW_DY          # görüntü alanının merkezi (dünya y)
GLASS_W, GLASS_H = 45.0, 69.0              # camın görünen siyah alanı, ölçüldü (4,5 x 6,9 cm)
WX, WY = XB, LCD_Y                         # ekran penceresi camın ortasında
WIN_W, WIN_H = GLASS_W + 2.0, GLASS_H - 6.0  # baskıda denendi: üstte ve altta 3 mm boşluk kapandı, enine her yandan 1 mm (köşelere parmak) -> 47 x 63

BOARD_HOLES = [(XB + sx * HOLE_X / 2, YB + sy * HOLE_Y / 2) for sx in (-1, 1) for sy in (-1, 1)]
# arka kapak vidasız: dört esnek tırnak (merkez, duvar normali, en); kanca sayfa bloğundaki cebe oturur
LATCHES = [((54.0, LY1), (0, 1), 8.0),          # baş
           ((12.25, LY0), (0, -1), 3.6),        # kuyruk, sırt köşesi
           ((LX0, 25.0), (-1, 0), 6.0),         # sırt tarafı, pilin yanı
           ((63.9, 64.0), (1, 0), 8.0)]         # ön kenar tarafı (iç kaburgaya)
LATCH_T, LATCH_TOP, HOOK = 1.0, 10.0, 0.5
PEG_R, PEG_OUT = 1.45, 1.6                      # kart pimleri: Ø2.9, kartın arkasından 1.6 mm çıkar (ısıl perçin)
A_PINS = [(22.0, CY1 - 2.6), (48.0, CY1 - 2.6), (22.0, CY0 + 2.6), (48.0, CY0 + 2.6)]
D_PINS = [31.0, 53.5, 76.0]

# baş kenar portları
# iç düzen (ölçülen parçalar): pil kuyrukta enine, MT3608 ortada boyuna, TP4056 başta sırt tarafında, anahtar başın ortasında
BAT_L, BAT_W, BAT_T = 51.0, 36.0, 8.0      # LiPo
LEAD_ROOM = 4.0                            # pilin kablolu ucunun önünde boşluk (sırt tarafı)
BAT = (LX0 + LEAD_ROOM + 0.3, LX0 + LEAD_ROOM + 0.3 + BAT_L, LY0 + 0.3, LY0 + 0.3 + BAT_W)
BOOST_L, BOOST_W, BOOST_H = 40.0, 18.0, 6.0  # MT3608 (trimpot dahil)
BOOST = (32.4, 32.4 + BOOST_W, 44.7, 44.7 + BOOST_L)   # boyuna: VOUT kuyruk tarafında, VIN baş tarafında
TP_L, TP_W, TP_H, TP_OVER = 31.0, 19.0, 5.0, 1.75     # TP4056 (HW-373): kart, toplam yükseklik, USB-C taşması
USBC_X = 21.6                              # TP4056 USB-C (şarj) deliği
TP_Z0 = B_T + 0.6                          # TP4056 yatağı: fiş gövdesi arka kapağa değmesin
USBC_Z = TP_Z0 + 1.6 + 1.6                 # soket ekseni
TP_FRONT = CY1 - 1.2 - 0.5                 # soket ön yüzü: fiş dıştaki cepten sokete tam girer
TP = (USBC_X - TP_W / 2, USBC_X + TP_W / 2, TP_FRONT - TP_OVER - TP_L, TP_FRONT - TP_OVER)
SW_L, SW_W, SW_BODY, SW_LEVER = 11.5, 6.0, 5.5, 4.5    # anahtar: gövde boyu (sürgü yönü), eni, derinliği, kolu
SW_X, SW_Z = 38.35, ZC0 + 1.0 + SW_W / 2   # anahtarın merkezi (başın ortası, kartın USB-C'sinin altında)
RIB_X, RIB_Z = 58.5, ZC0 + 0.6 + 0.8 * 13  # kurdele (z 14.0)
RIB_W, RIB_OUT, RIB_T = 8.0, 17.0, 1.6     # kurdele eni, baştan dışarı uzunluğu, kalınlığı

# sırt ve kalem
R_SP = ((T / 2) ** 2 + SP ** 2) / (2 * SP)
PEN_X, PEN_Z = 4.25, T / 2
BANDS = [22.6, 42.2, 61.7, 81.3]

# şövale ayağı
HINGE = (21.0, 56.0)                       # ayak ve menteşe aynı yerde (dıştan görünüm aynı)
U = (math.sin(math.radians(55)), math.cos(math.radians(55)))       # menteşe ekseni (sırt düzleminde)
V = (math.cos(math.radians(55)), -math.sin(math.radians(55)))      # ayak yönü (ön kenar-kuyruk köşesine)
STRUT_L, TAIL = 56.0, 2.5
BARREL_R, BARREL_L = 2.0, 9.0
PIN_R, BORE_R = 1.0, 1.1                   # menteşe pimi arka kapakla tek parça; ayağın C menteşesi pime tık diye takılır
RIB_W2, RIB_R, GROOVE_W2, GROOVE_R = 0.35, 1.28, 0.42, 1.42   # pimdeki sırt; menteşedeki iki oluk (kapalı ve açık konum)
SLOT_W = 1.6                               # C ağzı: pimden dar, pime tık diye takılır
_b = math.radians(STRUT_STOP)
TAIL_G = TAIL * math.sin(_b) + BARREL_R * math.cos(_b) - BARREL_R
assert math.degrees(math.atan2(TAIL, BARREL_R)) > STRUT_STOP + 8

COL = {"on_kapak": "#4a2c1d", "arka_kapak": "#4a2c1d", "sirt": "#4a2c1d", "ayak": "#4a2c1d",
       "sayfa": "#efe8d8", "baslik": "#f5c518", "arma": "#f5c518", "kose": "#f5c518",
       "kurdele": "#c8202a", "kapitalbant": "#c8202a", "ekran": "#0b0d12", "kalem": "#f2f2ee", "pim": "#c9ccd2"}


# ============================================================== yardımcılar
def _box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * bd.Box(
        x1 - x0, y1 - y0, z1 - z0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def _cyl(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, z0) * bd.Cylinder(r, z1 - z0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def _ycyl(r, y0, y1, x, z):
    return bd.Pos(x, y0, z) * (bd.Rot(-90, 0, 0) * bd.Cylinder(r, y1 - y0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))


def _xcyl(r, x0, x1, y, z):
    return bd.Pos(x0, y, z) * (bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))


def _rrf(w, h, r, x=0.0, y=0.0):
    return bd.Pos(x, y) * bd.RectangleRounded(w, h, r)


def _slab(face, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(face, amount=z1 - z0)


def _lab(shape, label, color=None):
    shape.label = label
    shape.color = color or COL.get(label.rstrip("0123456789_"), "#888888")
    return shape


def _union(shapes):
    return reduce(lambda a, b: a + b, shapes)


def _tri(cx, cy, sx, sy, leg):
    """Köşe üçgeni: dik açı (cx,cy)'de, kollar sx,sy yönünde; her zaman saat yönü tersine (+z yüzlü)."""
    pts = [(cx, cy), (cx + sx * leg, cy), (cx, cy + sy * leg)]
    area = (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[2][0] - pts[0][0]) * (pts[1][1] - pts[0][1])
    if area < 0:
        pts = [pts[0], pts[2], pts[1]]
    return bd.Polygon(*pts, align=None)


def _frame_line(w, h, r, x, y, width=0.5):
    return _rrf(w + width, h + width, r + width / 2, x, y) - _rrf(w - width, h - width, max(r - width / 2, 0.1), x, y)


# ============================================================== ön kapak (A)
EDGE_IN = 1.5                              # kenar süsünün kenardan içeriliği (pencere büyüyünce 4 -> 1,5)
WIN_FRAME = 2.1                            # pencere çerçeve çizgisi: pencere kenarından 2,1 mm dışarıda (eskiden 2,6; pahla arası ~0,85 mm)
_WIN_HALF = WIN_H / 2 + WIN_FRAME + 0.25    # pencere + çerçeve çizgisi
TITLE_Y = round((WY + _WIN_HALF + H - EDGE_IN - 0.25) / 2, 1)   # çerçeve çizgisi ile kenar süsü arasının ortası
CART_Y = round((WY - _WIN_HALF + EDGE_IN + 0.25) / 2, 1)


def _title_plate_outline():
    return _rrf(42.0, 8.4, 1.4, WX, TITLE_Y)


def _cartouche_outline(grow=0.0):
    return bd.Pos(WX, CART_Y) * bd.Ellipse(9.0 + grow, 5.3 + grow)


FRONT_CORNERS = [(W, 0.0, -1, 1), (W, H, -1, -1)]
BACK_CORNERS = [(SP, 0.0, 1, 1), (SP, H, 1, -1), (W, H, -1, -1)]



def _takoz(corners, leg, z0, up):
    """Baskı için sökülebilir köşe takozu: köşelik yuvasının altını doldurur, yuvanın tavanıyla arasında 0,2 mm
    boşluk kalır (destek gibi). 0,2 mm taban + üstte ızgara çubuklar (az temas), köşeden dışarı taşan tutma dili."""
    out = []
    for cx, cy, sx, sy in corners:
        tri = bd.offset(_tri(cx, cy, sx, sy, leg), -0.4)
        tab = _rrf(7.0, 7.0, 1.0, cx, cy)                                        # tutma dili (yarısı kitabın dışında)
        base = _slab(tri + tab, z0, z0 + up * 0.2) if up > 0 else _slab(tri + tab, z0 - 0.2, z0)
        ribs = []
        for k in range(-12, 13):                                                # köşeye doğru uzanan çubuklar
            c = k * 1.6
            ribs.append(bd.Pos(cx + sx * c / 2 ** 0.5, cy - sy * c / 2 ** 0.5) * bd.Rot(0, 0, 45 * sx * sy) * bd.Rectangle(0.8, 40.0))
        grid = _union([r for r in ribs]) & tri
        top = _slab(grid, z0 + 0.2, z0 + 0.4) if up > 0 else _slab(grid, z0 - 0.4, z0 - 0.2)
        out.append(base + top)
    return _union(out)

@memo
def front_cover():
    a = _slab(_rrf(W - SP, H, 1.2, (SP + W) / 2, H / 2), ZC1, T)
    a = a.fillet(0.6, a.faces().sort_by(bd.Axis.Z)[-1].outer_wire().edges())
    win = bd.Pos(WX, WY, T + 0.01) * (bd.Rot(180, 0, 0) * bd.extrude(_rrf(WIN_W + 2.0, WIN_H + 2.0, 2.0), amount=1.0, taper=45))
    win += _slab(_rrf(WIN_W, WIN_H, 1.0, WX, WY), ZC1 - 0.1, T + 0.1)
    engr = _frame_line(WIN_W + 2 * WIN_FRAME, WIN_H + 2 * WIN_FRAME, 2.0, WX, WY)          # varak çerçeve
    engr += _frame_line(W - SP - 2 * EDGE_IN, H - 2 * EDGE_IN, 1.6, (SP + W) / 2, H / 2)  # kenar süsü
    recess = _title_plate_outline() + _cartouche_outline(0.2)
    recess = bd.offset(recess, 0.2)
    for cx, cy, sx, sy in FRONT_CORNERS:
        recess += _tri(cx, cy, sx, sy, 11.2)
    cuts = [win, _slab(engr, T - 0.35, T + 0.1), _slab(recess, T - 0.6, T + 0.1)]
    lcd_clear = _box(XB - LCD_W / 2 - 0.3, XB + LCD_W / 2 + 0.3, LCD_Y - LCD_H / 2 - 0.2, LCD_Y + LCD_H / 2 + 0.2, Z_PCB1 - 1, ZC1 + 1)
    adds = [_cyl(2.75, Z_PCB1, ZC1 + 0.01, x, y) - lcd_clear for x, y in BOARD_HOLES]   # kart ayakları (cama bakan yüzü düz)
    adds += [_cyl(1.1, ZC1 - 1.8, ZC1 + 0.01, x, y) for x, y in A_PINS]            # sayfa bloğu pimleri
    for s in adds:
        a += s
    for x, y in BOARD_HOLES:                                                        # kart pimleri (ısıl perçin)
        a += _cyl(PEG_R, Z_PCB0 - PEG_OUT, Z_PCB1 + 0.01, x, y)
    for c in cuts:
        a -= c
    cover = _lab(a, "on_kapak")
    return cover


# ============================================================== sayfa bloğu (C)
@memo
def page_block():
    c = _box(CX0, CX1, CY0, CY1, ZC0, ZC1)
    c = c.fillet(1.2, c.edges().filter_by(bd.Axis.Z).filter_by_position(bd.Axis.X, CX1 - 0.1, CX1 + 0.1))
    c -= _box(LX0, LX1, LY0, LY1, ZC0 - 1, Z_LOW)                                  # kartın altı: pil, TP4056, MT3608, anahtar
    c -= _box(KX0, KX1, KY0, KY1, Z_LOW - 0.01, ZC1 + 1)                           # kart
    # vida ayakları (kartın altındaki boşlukta, sayfa bloğuna bağlı)
    c += _box(63.9, LX1 + 0.01, 56.0, 72.0, ZC0, Z_LOW + 0.01)                     # ön kenar tırnağı için iç kaburga
    # sayfa çizgileri (ön kenar, baş, kuyruk)
    lines = []
    z = ZC0 + 0.6
    k = 0
    vents = []
    while z < ZC1 - 0.8:
        lines += [_box(CX1 - 0.35, CX1 + 1, CY0 - 1, CY1 + 1, z, z + 0.4),
                  _box(CX0 - 1, CX1 + 1, CY1 - 0.35, CY1 + 1, z, z + 0.4),
                  _box(CX0 - 1, CX1 + 1, CY0 - 1, CY0 + 0.35, z, z + 0.4)]
        if k in (2, 5, 8):                                                          # havalandırma "sayfa aralıkları" (pil ve MT3608 hizası)
            vents.append(_box(LX1 - 0.5, CX1 + 1, 14.0, 50.0, z, z + 1.2))
            vents.append(_box(LX1 - 0.5, CX1 + 1, 74.0, 96.0, z, z + 1.2))
        z += 0.8
        k += 1
    cuts = [_union(lines), *vents]
    # baş: TP4056 USB-C (şarj), anahtar kolu, kurdele; kuyruk: kartın USB-C'si ve P1 kabloları
    usbc = _box(USBC_X - 3.1, USBC_X + 3.1, LY1 - 0.5, CY1 + 1, USBC_Z - 2.1, USBC_Z + 2.1)
    usbc += _ycyl(2.1, LY1 - 0.5, CY1 + 1, USBC_X - 3.1, USBC_Z) + _ycyl(2.1, LY1 - 0.5, CY1 + 1, USBC_X + 3.1, USBC_Z)
    cuts.append(usbc)
    cuts.append(_box(USBC_X - 6.4, USBC_X + 6.4, CY1 - 1.2, CY1 + 1, ZC0 - 0.6, ZC0 + 0.6 + 8 * 0.8 + 0.4 + 0.8))
    cuts.append(_box(SW_X - 5.4, SW_X + 5.4, LY1 - 0.5, CY1 + 1, ZC0 + 0.6 + 0.8 * 1 + 0.4, ZC0 + 0.6 + 0.8 * 7))   # anahtar kolu yarığı 10,8 x 4,4, sayfa çizgileriyle hizalı
    usb_win = bd.Pos(USB_X, Z_PCB0 - 1.6) * bd.RectangleRounded(12.4, 7.2, 2.5)                   # kartın USB-C'si (kuyrukta): fiş gövdesi kadar
    cuts.append(bd.extrude(bd.Plane.XZ.offset(-(KY0 + 0.5)) * usb_win, amount=KY0 + 0.5 - (CY0 - 1)))
    cuts.append(_box(LX0, P1_X + 6.0, LY0, KY0 + 0.5, Z_LOW - 0.1, Z_PCB1))                      # P1 fişi ve kabloları: kuyruk basamağında sırt tarafındaki kablo kanalına uzanan oyuk
    cuts.append(_box(RIB_X - RIB_W / 2 - 0.2, RIB_X + RIB_W / 2 + 0.2, KY1 - 0.5, CY1 + 1, RIB_Z - 0.05, RIB_Z + RIB_T + 0.15))
    cuts.append(_box(RIB_X - RIB_W / 2 - 2.2, RIB_X + RIB_W / 2 + 2.2, KY1 - 0.5, KY1 + 2.4, RIB_Z - 0.5, RIB_Z + 2.3))
    # vida pilotları (arka kapak), pim delikleri (ön kapak, sırt)
    for (cx, cy), (nx, ny), w in LATCHES:                                          # tırnak cepleri
        cuts.append(_latch_box(cx, cy, nx, ny, w + 0.6, -0.05, HOOK + 0.25, LATCH_TOP - 2.0, LATCH_TOP + 0.3))
    cuts += [_cyl(1.2, ZC1 - 2.0, ZC1 + 0.1, x, y) for x, y in A_PINS]
    cuts += [_xcyl(1.65, CX0 - 0.1, KX0 + 0.2, y, PEN_Z) for y in D_PINS]           # sırt pimi delikleri Ø3,3 (pay aynı: 0,15 mm)
    for cut in cuts:
        c -= cut
    block = _lab(c, "sayfa")
    return block


# ============================================================== sırt (D)
def _spine_profile(grow=0.0):
    """Sırt kesiti (u=x, v=z): yay (SP,0)-(0,T/2)-(SP,T); grow>0 kabartma bant için dışa büyütür."""
    circ = bd.Pos(R_SP, T / 2) * bd.Circle(R_SP + grow)
    return circ & (bd.Pos((SP - 5.0) / 2, T / 2) * bd.Rectangle(SP + 5.0, T + 6))


def _spine_extrude(face, y0, y1):
    return bd.Pos(0, y0, 0) * bd.extrude(bd.Plane.XZ * face, amount=-(y1 - y0))


@memo
def spine():
    d = _spine_extrude(_spine_profile(), 0.0, H)
    d = d & _box(-1, SP, -1, H + 1, 0, T)
    for yb in BANDS:
        band = _spine_extrude(_spine_profile(0.9) - _spine_profile(-0.01), yb - 1.3, yb + 1.3) & _box(-2, SP, -1, H + 1, 0.4, T - 0.4)
        try:
            band = band.chamfer(0.8, None, band.edges().filter_by(bd.GeomType.CIRCLE).filter_by_position(bd.Axis.X, -1.5, 0.5))
        except Exception:
            pass
        d += band
    d -= _ycyl(STYLUS_D / 2 + 0.3, 8.0, H + 1, PEN_X, PEN_Z)                      # kalem tüneli
    d -= _ycyl(3.45, H - 4.2, H + 1, PEN_X, PEN_Z)                                   # kapitalbant yuvası (et 0.8)
    d += _ycyl(3.5, H - 0.8, H - 0.2, PEN_X, PEN_Z) - _ycyl(3.25, H - 1, H, PEN_X, PEN_Z)   # tırnak halkası (0.15 mm sıkı geçer)
    for y in D_PINS:
        d += _xcyl(1.5, SP - 0.01, SP + 1.4, y, PEN_Z)                              # sırt pimleri Ø2,1 -> Ø3 (pahsız)
    s = _lab(d, "sirt")
    return s


# ============================================================== arka kapak (B) ve şövale ayağı
def _strut_plane(open_angle=0.0):
    """Ayağın yerel çerçevesi: X menteşe ekseni, -Y ayak yönü, +Z dışarı (dünyada -z)."""
    ex = bd.Vector(-U[0], -U[1], 0)
    ez = bd.Vector(0, 0, -1)
    return bd.Plane(origin=(HINGE[0], HINGE[1], 0.0), x_dir=ex, z_dir=ez)


def strut_local():
    """Yerel: menteşe ekseni X boyunca (y=0, z=-BARREL_R); plaka -Y yönünde, dış yüz z=0."""
    w0, w1 = BARREL_L, 7.0
    plate = bd.extrude(bd.Polygon((-w0 / 2, 0), (-w1 / 2, -STRUT_L), (w1 / 2, -STRUT_L), (w0 / 2, 0), align=None), amount=-1.8)
    plate = plate.fillet(3.0, plate.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0])
    barrel = bd.Pos(-BARREL_L / 2, 0, -BARREL_R) * (bd.Rot(0, 90, 0) * bd.Cylinder(
        BARREL_R, BARREL_L, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))
    tail = _box(-BARREL_L / 2, BARREL_L / 2, 0.0, TAIL, -2 * BARREL_R, 0.0)
    s = plate + barrel + tail
    # C menteşe: delik + 40° arayla iki oluk (pimdeki sırt kapalıda birine, açıkta öbürüne oturur) + takma ağzı (yerel -z)
    groove = bd.Polygon((0.85, -GROOVE_W2), (GROOVE_R, 0.0), (0.85, GROOVE_W2), align=None)          # V oluk
    bore = bd.Circle(BORE_R) + groove + (bd.Rot(0, 0, STRUT_STOP) * groove)
    bore += bd.Pos(0, -2.5) * bd.Rectangle(SLOT_W, 5.0)
    bore = bd.Pos(0, -BARREL_R) * bore
    s -= bd.extrude(bd.Plane.YZ.offset(-BARREL_L) * bore, amount=2 * BARREL_L)
    # süs: kenara paralel ince çizgi (dış yüz)
    groove = bd.Polygon((-w0 / 2 + 1.4, -3), (-w1 / 2 + 1.4, -STRUT_L + 4), (w1 / 2 - 1.4, -STRUT_L + 4), (w0 / 2 - 1.4, -3), align=None)
    groove = groove - bd.offset(groove, -0.5)
    s -= bd.Pos(0, 0, -0.3) * bd.extrude(groove, amount=0.4)
    return s


def strut(open_angle=0.0):
    s = strut_local()
    if open_angle:
        s = bd.Pos(0, 0, -BARREL_R) * (bd.Rot(-open_angle, 0, 0) * (bd.Pos(0, 0, BARREL_R) * s))
    return _lab(bd.Location(_strut_plane()) * s, "ayak")


def _latch_box(cx, cy, nx, ny, w, n0, n1, z0, z1):
    """Duvara göre kutu: duvar iç yüzü (cx,cy), normal (nx,ny) duvara doğru; n duvar yönünde, w duvar boyunca."""
    if nx:
        xs = sorted((cx + nx * n0, cx + nx * n1))
        return _box(xs[0], xs[1], cy - w / 2, cy + w / 2, z0, z1)
    ys = sorted((cy + ny * n0, cy + ny * n1))
    return _box(cx - w / 2, cx + w / 2, ys[0], ys[1], z0, z1)


def _latch_hook(cx, cy, nx, ny, w):
    """Kanca: alt yüzü düz (tutar), üstü rampalı (kapatırken kayar)."""
    z0 = LATCH_TOP - 1.8
    prof = bd.Polygon((-0.1, z0), (HOOK, z0), (HOOK, z0 + 0.5), (-0.1, LATCH_TOP - 0.1), align=None)   # (n, z)
    hook = bd.extrude(bd.Plane.XZ * prof, amount=-w / 2) + bd.extrude(bd.Plane.XZ * prof, amount=w / 2)   # yerel: x=n, y=en
    ang = math.degrees(math.atan2(ny, nx))
    return bd.Pos(cx, cy, 0) * (bd.Rot(0, 0, ang) * hook)


def _hinge_pin():
    """Pim (ayak yerel çerçevesinde): Ø2 daire ve boyunca ince bir sırt; menteşedeki oluklara tık diye oturur."""
    prof = bd.Circle(PIN_R) + bd.Polygon((0.8, -RIB_W2), (RIB_R, 0.0), (0.8, RIB_W2), align=None)   # V sırt (+y yönünde)
    prof = bd.Pos(0, -BARREL_R) * prof
    return bd.extrude(bd.Plane.YZ.offset(-BARREL_L / 2 - 1.0) * prof, amount=BARREL_L + 2.0)


def _strut_region_local(pad=0.5):
    w0, w1 = BARREL_L + 2 * pad, 7.0 + 2 * pad
    return bd.Polygon((-w0 / 2, 0), (-w1 / 2, -STRUT_L - pad), (w1 / 2, -STRUT_L - pad), (w0 / 2, 0), align=None)


@memo
def back_cover():
    loc = bd.Location(_strut_plane())
    b = _slab(_rrf(W - SP, H, 1.2, (SP + W) / 2, H / 2), 0.0, B_T)
    b = b.fillet(0.6, b.faces().sort_by(bd.Axis.Z)[0].outer_wire().edges())
    # menteşe bloğu (iç yüzde, sayfa bloğunun boşluğuna girer)
    block = loc * _box(-BARREL_L / 2 - 2.6, BARREL_L / 2 + 2.6, -BARREL_R - 1.6, TAIL + 2.2, -(2 * BARREL_R + TAIL_G + 1.4), -B_T + 0.01)
    b += block
    # pil tırnakları (pil kuyruk, sırt ve ön kenar duvarlarına yaslanır; baş tarafında iki tırnak)
    x0, x1, y0, y1 = BAT
    b += _box(x0 + 2.0, x0 + 12.0, y1 + 0.3, y1 + 2.1, B_T - 0.01, B_T + 2.6)      # 1,2 -> 1,8 mm (baskıda kırıldı)
    b += _box(x1 - 10.0, x1 - 1.5, y1 + 0.3, y1 + 2.1, B_T - 0.01, B_T + 2.6)
    # TP4056 yatağı ve rayları
    tx0, tx1, ty0, ty1 = TP
    ty1 = min(ty1, LY1 - 0.2)
    b += _box(tx0, tx1, ty0, ty1, B_T - 0.01, TP_Z0)
    b += _box(tx0 - 1.0, tx0 - 0.2, ty0, ty1, B_T - 0.01, TP_Z0 + 2.4)
    b += _box(tx1 + 0.2, tx1 + 1.0, ty0, ty1, B_T - 0.01, TP_Z0 + 2.4)
    # MT3608 yan tırnakları
    bx0, bx1, by0, by1 = BOOST
    for yy in (by0 + 6.0, by1 - 12.0):
        tk = 0.8 if yy > TP[2] - 1.0 else 1.6                                      # 0,8 -> 1,6 mm (baskıda kırıldı); TP4056 yanındaki zaten rayla birleşik
        b += _box(bx0 - 0.2 - tk, bx0 - 0.2, yy, yy + 6.0, B_T - 0.01, B_T + 2.4)
        b += _box(bx1 + 0.2, bx1 + 1.8, yy, yy + 6.0, B_T - 0.01, B_T + 2.4)
    # anahtar beşiği: iki yan duvar
    for sx in (-1, 1):
        xw = SW_X + sx * (SW_L / 2 + 0.25)
        xo = TP[1] + 0.2 if sx < 0 else xw + 2.0                                   # 1 -> ~2 mm (baskıda kırıldı); sırt taraftaki TP4056 rayına kadar dolu
        b += _box(*sorted((xw, xo)), LY1 - SW_BODY - 0.4, LY1 - 0.1, B_T - 0.01, SW_Z + SW_W / 2)
    # esnek tırnaklar: kol + rampalı kanca
    for (cx, cy), (nx, ny), w in LATCHES:
        b += _latch_box(cx, cy, nx, ny, w, -0.1 - LATCH_T, -0.1, B_T - 0.01, LATCH_TOP)
        b += _latch_hook(cx, cy, nx, ny, w)
    # ayak cebi (dış yüz), menteşe silindiri ve kuyruk cebi, pim deliği, parmak oyuğu
    cuts = [loc * bd.Pos(0, 0, 0.1) * bd.extrude(_strut_region_local(), amount=-2.25)]      # ayakla 0.35 mm boşluk (yerinde baskı)
    cuts.append(loc * _box(-BARREL_L / 2 - 0.3, BARREL_L / 2 + 0.3, -BARREL_R - 0.6, TAIL + 1.3, -(2 * BARREL_R + TAIL_G), 0.1))
    foot = loc * bd.Pos(0, -STRUT_L + 2.0, 0) * bd.Cylinder(5.0, 3.0)
    cuts.append(foot & _box(0, W, 0, H, -1, 1.6))
    # vidalar (havşa), köşelik ve süs yuvaları
    recess = _union([_tri(cx, cy, sx, sy, 15.2) for cx, cy, sx, sy in BACK_CORNERS])
    cuts.append(_slab(recess, -0.1, 0.6))
    engr = _frame_line(W - SP - 8.0, H - 8.0, 1.6, (SP + W) / 2, H / 2)
    cuts.append(_slab(engr, -0.1, 0.35))
    for c in cuts:
        b -= c
    b += loc * _hinge_pin()                                                     # menteşe pimi (kapakla tek parça)
    cover = _lab(b, "arka_kapak")
    return cover


# ============================================================== süs ve küçük parçalar
def title_plate():
    """Yaldız başlık levhası: kalın gravür harfleri ve 0.9 mm kenar (FDM'de 2 iz)."""
    p = _slab(_title_plate_outline(), 0.0, 0.6)
    txt = bd.Pos(WX, TITLE_Y) * bd.Text("VADE MECUM", font_size=5.0, font_path=ENGRAVE, align=(bd.Align.CENTER, bd.Align.CENTER))
    p += _slab(bd.offset(txt, 0.11), 0.59, 1.1)                                     # çizgiler >= 0.8 mm
    p += _slab(_title_plate_outline() - _rrf(40.2, 6.6, 0.6, WX, TITLE_Y), 0.59, 1.0)
    return p


def _rod_of_asclepius(cx, cy, s=1.0):
    staff = _rrf(1.0 * s, 9.6 * s, 0.45 * s, cx, cy)
    staff += bd.Pos(cx, cy + 4.9 * s) * bd.Circle(0.75 * s)
    snake = []
    n = 26
    for i in range(n):
        t = i / (n - 1)
        y = cy - 3.6 * s + 7.0 * s * t
        x = cx + 1.7 * s * math.sin(2 * math.pi * 1.6 * t + 0.4) * (1.0 - 0.25 * t)
        snake.append(bd.Pos(x, y) * bd.Circle(0.6 * s))
    head = bd.Pos(cx + 1.7 * s * math.sin(2 * math.pi * 1.6 + 0.4) * 0.75 + 0.6 * s, cy + 3.7 * s) * bd.Ellipse(1.0 * s, 0.65 * s)
    return staff + _union(snake) + head


def cartouche():
    p = _slab(_cartouche_outline(), 0.0, 0.6)
    rim = _cartouche_outline() - (bd.Pos(WX, CART_Y) * bd.Ellipse(8.0, 4.3))
    p += _slab(rim, 0.59, 1.1)
    p += _slab(_rod_of_asclepius(WX, CART_Y, 0.82), 0.59, 1.1)
    return p


def corner_piece(leg):
    t = _slab(_tri(0, 0, 1, 1, leg - 0.25), 0.0, 1.0)
    t = t.chamfer(0.4, None, t.edges().filter_by(bd.Axis.Z, reverse=True).group_by(bd.Axis.Z)[-1])
    return t


def ribbon():
    """Kurdele ayraç: iç uçta T çapası, dışta V kesik ve anahtarlık deliği. Yerel: y=0 baş yüzü."""
    hw = RIB_W / 2
    strip = _box(-hw, hw, -(CY1 - KY1) - 0.2, RIB_OUT, 0.0, RIB_T)
    strip += _box(-hw - 2.0, hw + 2.0, -(CY1 - KY1) - 0.2, -(CY1 - KY1) + 2.0, 0.0, 2.2)
    strip -= bd.Pos(0, RIB_OUT, -1) * bd.extrude(bd.Polygon((-hw - 0.5, 0.01), (0, -3.4), (hw + 0.5, 0.01), align=None), amount=4)
    strip -= _cyl(2.0, -1, 3, 0.0, RIB_OUT - 8.0)
    return strip


def headband_cap():
    """Kapitalbant görünümlü kalem başlığı: alt 4.2 mm sırttaki yuvaya girer, dışarıda 3 mm kalır (önceki görünüm).
    Kalemin arka ucunu 3.2 mm sıkar. Tırnak: 3.4-4.0 mm'deki oluk, yuva ağzındaki halkaya tık diye oturur."""
    cap = _cyl(3.4, 0.0, 7.2)
    cap = cap.fillet(0.7, cap.edges().group_by(bd.Axis.Z)[-1])
    cap -= _cyl(3.6, 5.8, 6.2) - _cyl(3.05, 0, 8)                              # süs oluğu (görünen kısımda)
    cap -= _cyl(3.6, 3.4, 4.0) - _cyl(3.2, 0, 8)                               # tırnak oluğu
    cap -= _cyl(STYLUS_D / 2 + 0.08, -0.1, 3.2)
    return cap


def small_parts():
    out = [_lab(bd.Pos(0, 0, T - 0.6) * title_plate(), "baslik"), _lab(bd.Pos(0, 0, T - 0.6) * cartouche(), "arma")]
    for i, (cx, cy, sx, sy) in enumerate(FRONT_CORNERS):
        piece = bd.Pos(cx, cy, T - 0.6) * _corner_place(corner_piece(11.2), sx, sy)
        out.append(_lab(piece, f"kose{i}"))
    for i, (cx, cy, sx, sy) in enumerate(BACK_CORNERS):
        piece = bd.Pos(cx, cy, 0.6) * (bd.Rot(180, 0, 0) * _corner_place(corner_piece(15.2), sx, -sy))
        out.append(_lab(piece, f"kose{i + 2}"))
    out.append(_lab(bd.Pos(RIB_X, CY1, RIB_Z + 0.05) * ribbon(), "kurdele"))
    out.append(_lab(bd.Pos(PEN_X, H - 4.2, PEN_Z) * (bd.Rot(-90, 0, 0) * headband_cap()), "kapitalbant"))
    return out


def _corner_place(piece, sx, sy):
    """corner_piece +x,+y kollu: işaretlere göre aynala (z yönü korunur)."""
    if sx < 0:
        piece = bd.mirror(piece, about=bd.Plane.YZ)
    if sy < 0:
        piece = bd.mirror(piece, about=bd.Plane.XZ)
    return piece


def internals():
    pcb = _box(XB - PCB_W / 2, XB + PCB_W / 2, YB - PCB_H / 2, YB + PCB_H / 2, Z_PCB0, Z_PCB1)
    for x, y in BOARD_HOLES:
        pcb -= _cyl(1.6, Z_PCB0 - 0.1, Z_PCB1 + 0.1, x, y)
    lcd = _box(XB - LCD_W / 2, XB + LCD_W / 2, LCD_Y - LCD_H / 2, LCD_Y + LCD_H / 2, Z_PCB1, ZC1 - 0.03)
    glass = _box(XB - VIEW_W / 2, XB + VIEW_W / 2, VIEW_Y - VIEW_H / 2, VIEW_Y + VIEW_H / 2, ZC1 - 0.03, ZC1 - 0.01)
    x0, x1, y0, y1 = BAT
    bat = _box(x0, x1, y0, y1, B_T + 0.2, B_T + 0.2 + BAT_T)
    tx0, tx1, ty0, ty1 = TP
    tp = _box(tx0, tx1, ty0, ty1, TP_Z0, TP_Z0 + 1.6) + _box(USBC_X - 4.45, USBC_X + 4.45, ty1 - 7.4 + TP_OVER, ty1 + TP_OVER,
                                                            USBC_Z - 1.6, USBC_Z + 1.6)
    tp += _box(tx0 + 2.0, tx1 - 2.0, ty0 + 3.0, ty1 - 9.0, TP_Z0 + 1.6, B_T + TP_H)       # en yüksek parçalar
    bx0, bx1, by0, by1 = BOOST
    zb = B_T + 0.05
    boost = _box(bx0, bx1, by0, by1, zb + 1.0, zb + 2.6)                         # kart (altta 1 mm pim ucu payı)
    boost += _box(bx0 + 2.0, bx0 + 12.0, by1 - 13.0, by1 - 3.0, zb + 2.6, zb + BOOST_H)  # trimpot
    boost += _box(bx0 + 6.0, bx0 + 12.0, by0 + 14.0, by0 + 20.0, zb + 2.6, zb + 5.5)     # bobin
    sw = _box(SW_X - SW_L / 2, SW_X + SW_L / 2, LY1 - SW_BODY, LY1, SW_Z - SW_W / 2, SW_Z + SW_W / 2)   # gövde, duvara dayalı
    sw += _box(SW_X - 1.0, SW_X + 1.0, LY1, LY1 + SW_LEVER - 0.5, SW_Z - 1.0, SW_Z + 1.0)              # kol (yarıktan dışarı)
    sw += _box(SW_X - 4.0, SW_X + 4.0, LY1 - SW_BODY - 4.0, LY1 - SW_BODY, SW_Z - 0.5, SW_Z + 0.5)     # pinler
    pen_top = H - 4.2 + 3.2                                                      # kalemin arka ucu başlığın içinde
    pen = _ycyl(STYLUS_D / 2, pen_top - STYLUS_L + 3.0, pen_top, PEN_X, PEN_Z)
    pen += bd.Pos(PEN_X, pen_top - STYLUS_L + 3.0, PEN_Z) * (bd.Rot(90, 0, 0) * bd.Cone(
        STYLUS_D / 2, 0.6, 3.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))
    usb_y0 = YB - PCB_H / 2 - 0.5 if USB_SIGN < 0 else YB + PCB_H / 2 - 6.8
    usb = _box(USB_X - 4.47, USB_X + 4.47, usb_y0, usb_y0 + 7.3, Z_PCB0 - 3.2, Z_PCB0)          # kartın USB-C soketi (kartın arkasında, kenarda)
    pcb += usb
    return [_lab(pcb, "ic_kart", "#d9b81c"), _lab(lcd, "ic_lcd", "#151515"), _lab(glass, "ekran"),
            _lab(bat, "ic_pil", "#b9c3cf"), _lab(tp, "ic_tp4056", "#1f6fd1"), _lab(sw, "ic_anahtar", "#202020"),
            _lab(boost, "ic_yukseltici", "#1f5fc0"), _lab(pen, "kalem")]


def _wire(points, r=0.8):
    """Kablo: noktalardan geçen Ø1.6 mm tüp (silikon 24-26 AWG)."""
    segs = []
    for a, b in zip(points, points[1:]):
        a, b = bd.Vector(*a), bd.Vector(*b)
        d = b - a
        segs.append(bd.Location(bd.Plane(origin=a, z_dir=d)) * bd.Cylinder(r, d.length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))
    for q in points[1:-1]:
        segs.append(bd.Pos(*q) * bd.Sphere(r))
    return _union(segs)


def wires():
    """Kablo yolları (fotoğraftaki devre): pil → TP4056 B+/B-, OUT+ → anahtar → MT3608 VIN+, OUT- → VIN-, VOUT → kartın P1'i."""
    bx0, bx1, by0, by1 = BOOST
    tx0, tx1, ty0, ty1 = TP
    x0, x1, y0, y1 = BAT
    zp_tp, zp_mt = TP_Z0 + 1.6 + 0.9, B_T + 0.05 + 2.6 + 0.9
    pin_y = LY1 - SW_BODY - 4.3
    zc = 10.4                                                        # TP4056 ve MT3608'in üstünden geçiş yüksekliği
    p1 = (P1_X, KY0 + 2.5, Z_LOW + 1.0)                                # kartın P1 konnektörü (VIN/GND), kuyruk tarafında
    xr, zk = LX0 + 3.2, Z_LOW + 1.0                                     # sırt tarafı kablo kanalı (pilin yanında), kuyruk oyuğu yüksekliği
    routes = {
        "pil_arti": [(x0 - 0.4, y1 - 3.0, 7.0), (LX0 + 2.0, y1 - 1.0, 9.5), (LX0 + 2.0, ty0 - 4.0, 9.5), (tx0 + 4.0, ty0 + 1.0, zp_tp)],
        "pil_eksi": [(x0 - 0.4, y1 - 5.0, 5.5), (LX0 + 1.0, y1 + 1.0, 8.0), (LX0 + 1.2, ty0 - 5.0, 8.0), (tx0 + 7.5, ty0 + 1.0, zp_tp)],
        "out_arti_anahtar": [(tx1 - 2.0, ty0 + 1.0, zp_tp), (bx0 - 0.6, ty0 + 2.0, zc), (bx0 - 0.6, pin_y - 3.0, zc), (SW_X + 2.0, pin_y, SW_Z)],
        "anahtar_vin_arti": [(SW_X - 2.0, pin_y, SW_Z), (bx0 + 3.5, by1 + 2.0, SW_Z), (bx0 + 3.5, by1 - 1.5, zp_mt)],
        "out_eksi_vin_eksi": [(tx1 - 5.0, ty0 + 1.0, zp_tp), (bx0 + 2.0, ty0 + 4.0, zc), (bx1 - 3.5, by1 - 6.0, zc), (bx1 - 3.5, by1 - 1.5, zp_mt)],
        "vout_p1_arti": [(bx0 + 3.5, by0 + 1.5, zp_mt), (bx0 + 3.5, by0 - 1.0, 7.5), (bx0 - 2.0, y1 + 1.9, 7.6), (xr, y1 + 1.9, 7.6), (xr, y1 - 2.0, 6.2), (xr, LY0 + 4.4, 6.2), (xr, LY0 + 4.4, zk), (p1[0] + 1.0, LY0 + 4.4, zk), (p1[0] + 1.0, p1[1], p1[2])],
        "vout_p1_eksi": [(bx1 - 3.5, by0 + 1.5, zp_mt), (bx1 - 3.5, by0 - 1.0, 7.5), (bx1 - 3.5, y1 + 3.0, 5.4), (xr, y1 + 3.0, 5.4), (xr, y1, 4.4), (xr, LY0 + 2.5, 4.4), (xr - 0.4, LY0 + 2.5, zk), (p1[0] - 1.0, LY0 + 2.5, zk), (p1[0] - 1.0, p1[1], p1[2])],
    }
    return [_lab(_wire(pts), "ic_kablo_" + k, "#c8202a" if "arti" in k else "#222222") for k, pts in routes.items()]


def loc_pin():
    p = bd.Location(_strut_plane()) * _xcyl(0.85, -BARREL_L / 2 - 2.6, BARREL_L / 2 + 2.6, 0.0, -BARREL_R)
    return _lab(p, "pim")


def book(open_angle=0.0, inside=True, pen_out=0.0):
    parts = [front_cover(), page_block(), spine(), back_cover(), strut(open_angle), *small_parts()]
    if inside:
        parts += internals() + wires()
    if pen_out:
        parts = [_lab(bd.Pos(0, pen_out, 0) * p, p.label, p.color) if p.label in ("kalem", "kapitalbant") else p for p in parts]
    return parts


# ============================================================== duruş
def _stand_xf(shape, tilt, landscape):
    s = bd.Rot(0, 0, -90) * shape if landscape else shape
    return bd.Rot(90 - tilt, 0, 0) * s


@lru_cache(maxsize=None)
def _proxy():
    return _box(0, W, 0, H, 0, T)


def stance(landscape):
    leg = strut(STRUT_STOP)

    def gap(t):
        return _stand_xf(leg, t, landscape).bounding_box().min.Z - _stand_xf(_proxy(), t, landscape).bounding_box().min.Z

    lo, hi = 1.0, 75.0
    glo = gap(lo)
    for _ in range(30):
        mid = (lo + hi) / 2
        gm = gap(mid)
        if (gm > 0) == (glo > 0):
            lo, glo = mid, gm
        else:
            hi = mid
    return (lo + hi) / 2


def standing(landscape, pen_out=0.0):
    t = stance(landscape)
    parts = book(STRUT_STOP, pen_out=pen_out)
    z0 = _stand_xf(_proxy(), t, landscape).bounding_box().min.Z
    return [_lab(bd.Pos(0, 0, -z0) * _stand_xf(p, t, landscape), p.label, p.color) for p in parts], t


# ============================================================== modeller
@model
def vademecum():
    return bd.Compound(children=book(), label="vademecum")


@model
def vm_dikey():
    parts, t = standing(False)
    return bd.Compound(children=parts, label=f"vm_dikey_{round(t)}deg")


@model
def vm_yatay():
    parts, t = standing(True)
    return bd.Compound(children=parts, label=f"vm_yatay_{round(t)}deg")


@model
def vm_kalem():
    parts, _ = standing(False, pen_out=40.0)
    return bd.Compound(children=parts, label="vm_kalem")


@model
def vm_patlatma():
    off = {"on_kapak": 16, "baslik": 22, "arma": 22, "kose0": 22, "kose1": 22, "ekran": 8, "ic_lcd": 8, "ic_kart": 4,
           "sayfa": 0, "ic_pil": -8, "ic_tp4056": -8, "ic_yukseltici": -8, "ic_anahtar": 0, "arka_kapak": -16, "ayak": -24, "pim": -24,
           "kose2": -22, "kose3": -22, "kose4": -22}
    dx = {"sirt": -14, "kalem": -14, "kapitalbant": -14}
    dy = {"kurdele": 10, "kapitalbant": 10}
    parts = [_lab(bd.Pos(dx.get(p.label, 0), dy.get(p.label, 0), off.get(p.label, 0)) * p, p.label, p.color) for p in book()]
    z0 = min(q.bounding_box().min.Z for q in parts)
    return bd.Compound(children=[_lab(bd.Pos(0, 0, -z0) * q, q.label, q.color) for q in parts], label="vm_patlatma")


@model
def vm_ic():
    """İç düzen görünümü: ön kapak, ekran ve kart yok; pil, MT3608, TP4056, anahtar ve menteşe görünür."""
    keep = ("arka_kapak", "sayfa", "ic_pil", "ic_tp4056", "ic_yukseltici", "ic_anahtar", "kurdele", "pim", "ayak")
    return bd.Compound(children=[q for q in book() if q.label in keep or q.label.startswith("ic_kablo")], label="vm_ic")


def _flip(shape, top):
    return bd.Pos(0, 0, top) * (bd.Rot(180, 0, 0) * shape)


def _on_kapak_baski():
    """Ön kapak baskı halinde: köşelik yuvalarına sökülebilir takoz (montaj modelinde yok)."""
    return _flip(front_cover() + _takoz(FRONT_CORNERS, 11.2, T, -1), T)


def _arka_kapak_baski():
    return back_cover() + _takoz(BACK_CORNERS, 15.2, 0.0, 1)


@model
def p_on_kapak():
    return _lab(_on_kapak_baski(), "on_kapak")


@model
def p_arka_kapak():
    return _lab(_arka_kapak_baski(), "arka_kapak")


@model
def p_sayfa():
    return _lab(_flip(page_block(), ZC1), "sayfa")                  # ön yüzü tablada: alttaki geniş boşluk desteksiz çıkar


@model
def p_sirt():
    return _lab(bd.Rot(90, 0, 0) * spine(), "sirt")


def _ayak_baski():
    """Ayak yan yatık: C menteşe katman düzleminde (halka kesintisiz çizgilerle basılır, takıp çıkarırken
    katmanlardan ayrılmaz). Plakanın eğik kenarı tablaya yatsın diye 1° döndürülür."""
    a = math.degrees(math.atan2((BARREL_L - 7.0) / 2, STRUT_L))
    return bd.Rot(0, 90, 0) * (bd.Rot(0, 0, a) * strut_local())


@model
def p_ayak():
    return _lab(_ayak_baski(), "ayak")


@model
def p_baslik():
    return _lab(title_plate(), "baslik")


@model
def p_arma():
    return _lab(cartouche(), "arma")


@model
def p_kose_on():
    return _lab(corner_piece(11.2), "kose")


@model
def p_kose_arka():
    return _lab(corner_piece(15.2), "kose")


@model
def p_kurdele():
    return _lab(ribbon(), "kurdele")


@model
def p_kapitalbant():
    return _lab(bd.Pos(0, 0, 7.2) * (bd.Rot(180, 0, 0) * headband_cap()), "kapitalbant")


# ============================================================== renk başına baskı tablaları (baskı yönünde, yan yana)
def _plate(parts, gap=6.0):
    out, x = [], 0.0
    for i, q in enumerate(parts):
        bb = q.bounding_box()
        out.append(_lab(bd.Pos(x - bb.min.X, -bb.min.Y, -bb.min.Z) * q, f"{q.label}_{i}", q.color))
        x += bb.size.X + gap
    return out


@model
def t_cikolata():
    """Kapak rengi: ön kapak, arka kapak, sırt, şövale ayağı."""
    parts = [_lab(_on_kapak_baski(), "on_kapak"), _lab(_arka_kapak_baski(), "arka_kapak"), _lab(bd.Rot(90, 0, 0) * spine(), "sirt"),
             _lab(_ayak_baski(), "ayak")]
    return bd.Compound(children=_plate(parts), label="t_cikolata")


@model
def t_cikolata_on_ayak():
    """Yalnız yeniden basılacaklar: ön kapak ve ayak."""
    return bd.Compound(children=_plate([_lab(_on_kapak_baski(), "on_kapak"), _lab(_ayak_baski(), "ayak")]), label="t_cikolata_on_ayak")


@model
def t_krem():
    """Sayfa rengi: sayfa bloğu."""
    return bd.Compound(children=_plate([_lab(_flip(page_block(), ZC1), "sayfa")]), label="t_krem")


@model
def t_sari():
    """Yaldız: başlık levhası, arma, 2 ön köşelik, 3 arka köşelik."""
    parts = [_lab(title_plate(), "baslik"), _lab(cartouche(), "arma")]
    parts += [_lab(corner_piece(11.2), "kose") for _ in range(2)] + [_lab(corner_piece(15.2), "kose") for _ in range(3)]
    return bd.Compound(children=_plate(parts), label="t_sari")


@model
def t_kirmizi():
    """Kırmızı: kurdele, kalem başlığı (kapitalbant)."""
    parts = [_lab(ribbon(), "kurdele"), _lab(bd.Pos(0, 0, 7.2) * (bd.Rot(180, 0, 0) * headband_cap()), "kapitalbant")]
    return bd.Compound(children=_plate(parts), label="t_kirmizi")


if __name__ == "__main__":
    for m in (vademecum, vm_dikey, vm_yatay, vm_kalem, vm_patlatma, vm_ic, p_on_kapak, p_arka_kapak, p_sayfa, p_sirt, p_ayak,
              p_baslik, p_arma, p_kose_on, p_kose_arka, p_kurdele, p_kapitalbant, t_cikolata, t_cikolata_on_ayak, t_krem, t_sari, t_kirmizi):
        m()
