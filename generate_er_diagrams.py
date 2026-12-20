"""Generate crisp textbook-style monochrome Chen ERD & EERD PNG diagrams (2x HiDPI)."""

from __future__ import annotations

import math
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "data" / "images"
MIRROR_DIR = Path(r"D:\Hoc_Tap\261\database\CK\on_tap_html\assets\images")

FONT_REG = r"C:\Windows\Fonts\arial.ttf"
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"

BG = "#FAFAFA"
FILL_BOX = "#E8E8E8"
FILL_OVAL = "#FFFFFF"
INK = "#181818"
MUTED = "#4A4A4A"
SCALE = 2


class DiagramCanvas:
    def __init__(self, width: int, height: int, title: str | None = None) -> None:
        self.w = width
        self.h = height
        self.img = Image.new("RGB", (width * SCALE, height * SCALE), BG)
        self.d = ImageDraw.Draw(self.img)
        self.f_title = ImageFont.truetype(FONT_BOLD, 20 * SCALE)
        self.f_entity = ImageFont.truetype(FONT_BOLD, 15 * SCALE)
        self.f_rel = ImageFont.truetype(FONT_BOLD, 13 * SCALE)
        self.f_attr = ImageFont.truetype(FONT_REG, 13 * SCALE)
        self.f_card = ImageFont.truetype(FONT_BOLD, 14 * SCALE)
        self.f_small = ImageFont.truetype(FONT_REG, 12 * SCALE)
        self.f_sym = ImageFont.truetype(FONT_BOLD, 16 * SCALE)
        if title:
            self.text(width / 2, 26, title, font=self.f_title, fill=INK)

    def _p(self, x: float, y: float) -> tuple[float, float]:
        return (x * SCALE, y * SCALE)

    def text(
        self,
        cx: float,
        cy: float,
        label: str,
        font: ImageFont.FreeTypeFont | None = None,
        fill: str = INK,
        underline: str | None = None,  # "solid" | "dashed"
        bg_pad: int = 0,
    ) -> None:
        f = font or self.f_attr
        bbox = self.d.textbbox((0, 0), label, font=f)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = cx * SCALE - tw / 2 - bbox[0]
        ty = cy * SCALE - th / 2 - bbox[1]
        if bg_pad:
            pad = bg_pad * SCALE
            self.d.rectangle(
                [cx * SCALE - tw / 2 - pad, cy * SCALE - th / 2 - pad,
                 cx * SCALE + tw / 2 + pad, cy * SCALE + th / 2 + pad],
                fill=BG,
            )
        self.d.text((tx, ty), label, font=f, fill=fill)
        if underline in ("solid", "dashed"):
            uy = cy * SCALE + th / 2 + 2.5 * SCALE
            x1 = cx * SCALE - tw / 2
            x2 = cx * SCALE + tw / 2
            if underline == "solid":
                self.d.line([(x1, uy), (x2, uy)], fill=fill, width=max(1, int(1.6 * SCALE)))
            else:
                seg = 5 * SCALE
                gap = 3.5 * SCALE
                cur = x1
                while cur < x2:
                    self.d.line([(cur, uy), (min(cur + seg, x2), uy)], fill=fill, width=max(1, int(1.5 * SCALE)))
                    cur += seg + gap

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        double: bool = False,
        dashed: bool = False,
        width: float = 1.8,
    ) -> None:
        w = max(1, int(round(width * SCALE)))
        p1, p2 = self._p(x1, y1), self._p(x2, y2)
        if double:
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            length = math.hypot(dx, dy) or 1.0
            off = 2.6 * SCALE
            nx, ny = -dy / length * off, dx / length * off
            self.d.line([(p1[0] + nx, p1[1] + ny), (p2[0] + nx, p2[1] + ny)], fill=INK, width=w)
            self.d.line([(p1[0] - nx, p1[1] - ny), (p2[0] - nx, p2[1] - ny)], fill=INK, width=w)
        elif dashed:
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            length = math.hypot(dx, dy) or 1.0
            seg, gap = 7 * SCALE, 4.5 * SCALE
            cur = 0.0
            while cur < length:
                e = min(cur + seg, length)
                sx = p1[0] + dx * cur / length
                sy = p1[1] + dy * cur / length
                ex = p1[0] + dx * e / length
                ey = p1[1] + dy * e / length
                self.d.line([(sx, sy), (ex, ey)], fill=INK, width=w)
                cur += seg + gap
        else:
            self.d.line([p1, p2], fill=INK, width=w)

    def polyline(self, pts: list[tuple[float, float]], double: bool = False, width: float = 1.8) -> None:
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], double=double, width=width)

    def entity(self, cx: float, cy: float, w: float, h: float, label: str, weak: bool = False) -> None:
        x1, y1 = (cx - w / 2) * SCALE, (cy - h / 2) * SCALE
        x2, y2 = (cx + w / 2) * SCALE, (cy + h / 2) * SCALE
        lw = int(2 * SCALE)
        self.d.rectangle([x1, y1, x2, y2], fill=FILL_BOX, outline=INK, width=lw)
        if weak:
            pad = 4.5 * SCALE
            self.d.rectangle([x1 + pad, y1 + pad, x2 - pad, y2 - pad], outline=INK, width=max(1, int(1.5 * SCALE)))
        self.text(cx, cy, label, font=self.f_entity)

    def relationship(self, cx: float, cy: float, rw: float, rh: float, label: str, weak: bool = False) -> None:
        pts = [
            (cx * SCALE, (cy - rh) * SCALE),
            ((cx + rw) * SCALE, cy * SCALE),
            (cx * SCALE, (cy + rh) * SCALE),
            ((cx - rw) * SCALE, cy * SCALE),
        ]
        lw = int(2 * SCALE)
        self.d.polygon(pts, fill=FILL_BOX, outline=INK)
        self.d.line(pts + [pts[0]], fill=INK, width=lw)
        if weak:
            f = 0.84
            in_pts = [
                (cx * SCALE, (cy - rh * f) * SCALE),
                ((cx + rw * f) * SCALE, cy * SCALE),
                (cx * SCALE, (cy + rh * f) * SCALE),
                ((cx - rw * f) * SCALE, cy * SCALE),
            ]
            self.d.line(in_pts + [in_pts[0]], fill=INK, width=max(1, int(1.5 * SCALE)))
        self.text(cx, cy, label, font=self.f_rel)

    def attribute(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        label: str,
        key: bool = False,
        partial_key: bool = False,
        multivalued: bool = False,
        derived: bool = False,
    ) -> None:
        x1, y1 = (cx - rx) * SCALE, (cy - ry) * SCALE
        x2, y2 = (cx + rx) * SCALE, (cy + ry) * SCALE
        lw = max(1, int(1.6 * SCALE))
        if derived:
            self.d.ellipse([x1, y1, x2, y2], fill=FILL_OVAL)
            steps = 56
            for i in range(steps):
                if i % 2 == 0:
                    a1 = 2 * math.pi * i / steps
                    a2 = 2 * math.pi * (i + 1) / steps
                    px1 = (cx + rx * math.cos(a1)) * SCALE
                    py1 = (cy + ry * math.sin(a1)) * SCALE
                    px2 = (cx + rx * math.cos(a2)) * SCALE
                    py2 = (cy + ry * math.sin(a2)) * SCALE
                    self.d.line([(px1, py1), (px2, py2)], fill=INK, width=lw)
        else:
            self.d.ellipse([x1, y1, x2, y2], fill=FILL_OVAL, outline=INK, width=lw)
            if multivalued:
                pad = 3.8 * SCALE
                self.d.ellipse([x1 + pad, y1 + pad, x2 - pad, y2 - pad], outline=INK, width=max(1, int(1.4 * SCALE)))
        ul = "solid" if key else ("dashed" if partial_key else None)
        self.text(cx, cy, label, font=self.f_attr, underline=ul)

    def circle(self, cx: float, cy: float, r: float, label: str, fill: str = FILL_BOX) -> None:
        x1, y1 = (cx - r) * SCALE, (cy - r) * SCALE
        x2, y2 = (cx + r) * SCALE, (cy + r) * SCALE
        self.d.ellipse([x1, y1, x2, y2], fill=fill, outline=INK, width=int(2 * SCALE))
        self.text(cx, cy, label, font=self.f_sym)

    def subset_arc(self, cx: float, cy: float, r: float, angle_deg: float) -> None:
        """Draw Chen/Elmasri subset 'U-cup' symbol opening toward the superclass."""
        rad = math.radians(angle_deg)
        pts = []
        for i in range(25):
            a = rad - math.pi / 2 + math.pi * i / 24
            pts.append(((cx + r * math.cos(a)) * SCALE, (cy + r * math.sin(a)) * SCALE))
        self.d.line(pts, fill=INK, width=int(2.0 * SCALE))

    def card_label(self, cx: float, cy: float, label: str) -> None:
        self.text(cx, cy, label, font=self.f_card, fill=INK, bg_pad=2)

    def note_label(self, cx: float, cy: float, label: str) -> None:
        self.text(cx, cy, label, font=self.f_small, fill=MUTED, bg_pad=2)

    def box_caption(self, cx: float, cy: float, label: str) -> None:
        self.text(cx, cy, label, font=self.f_entity, fill=INK)

    def save(self, filename: str) -> Path:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        MIRROR_DIR.mkdir(parents=True, exist_ok=True)
        out = OUT_DIR / filename
        final = self.img.resize((self.w, self.h), Image.Resampling.LANCZOS)
        final.save(out, format="PNG", optimize=True)
        shutil.copy2(out, MIRROR_DIR / filename)
        return out


# ---------- 1. COMPANY Chen ERD (matching MemBau's uploaded reference) ----------
def build_erd_company() -> None:
    c = DiagramCanvas(1140, 685, "COMPANY — Sơ đồ Thực thể – Mối kết hợp (Chen ERD)")

    # Connections first (so shapes cleanly sit on top)
    # EMPLOYEE attributes
    emp_cx, emp_cy = 240, 290
    emp_attrs = [
        (76, 155, 38, 18, "Ssn", dict(key=True)),
        (135, 208, 38, 18, "Bdate", {}),
        (225, 145, 42, 18, "Name", {}),
        (335, 145, 44, 18, "Address", {}),
        (395, 200, 38, 18, "Salary", {}),
        (390, 250, 32, 16, "Sex", {}),
    ]
    c.line(emp_cx - 48, emp_cy - 18, 76, 155)
    for ax, ay, rx, ry, lbl, kw in emp_attrs[1:]:
        c.line(emp_cx, emp_cy, ax, ay)
    # Composite Name sub-attributes
    for sx, sy, slbl in [(155, 82, "Fname"), (225, 82, "Minit"), (295, 82, "Lname")]:
        c.line(225, 145, sx, sy)

    # DEPARTMENT attributes
    dept_cx, dept_cy = 925, 250
    for ax, ay in [(860, 160), (975, 160), (918, 106), (765, 268)]:
        c.line(dept_cx, dept_cy, ax, ay)

    # PROJECT attributes
    proj_cx, proj_cy = 925, 475
    for ax, ay in [(845, 570), (935, 600), (1020, 562)]:
        c.line(proj_cx, proj_cy, ax, ay)

    # DEPENDENT attributes
    dep_cx, dep_cy = 615, 580
    for ax, ay in [(495, 620), (572, 645), (656, 645), (740, 612)]:
        c.line(dep_cx, dep_cy, ax, ay)

    # Relationships lines
    # WORKS_FOR: EMP ==N== <WORKS_FOR> --1-- DEPT
    c.line(emp_cx, emp_cy - 12, 575, 192, double=True)
    c.line(575, 192, dept_cx, dept_cy - 12, double=True)
    # MANAGES: EMP --1-- <MANAGES> ==1== DEPT + Start_date
    c.line(emp_cx, emp_cy + 12, 575, 340, double=False)
    c.line(575, 340, dept_cx, dept_cy + 18, double=True)
    c.line(575, 340, 468, 272)
    # CONTROLS: DEPT --1-- <CONTROLS> ==N== PROJECT
    c.line(dept_cx, dept_cy, 925, 368, double=False)
    c.line(925, 368, proj_cx, proj_cy, double=True)
    # WORKS_ON: EMP ==M== <WORKS_ON> ==N== PROJECT + Hours
    c.line(emp_cx + 35, emp_cy + 20, 648, 455, double=True)
    c.line(648, 455, proj_cx, proj_cy, double=True)
    c.line(648, 455, 750, 398)
    # SUPERVISION (recursive on EMPLOYEE)
    c.line(emp_cx - 38, emp_cy + 20, 155, 515)
    c.line(emp_cx + 12, emp_cy + 20, 255, 515)
    c.line(155, 515, 220, 515)
    c.line(255, 515, 220, 515)
    # DEPENDENTS_OF: EMP --1-- <<DEPENDENTS_OF>> ==N== [DEPENDENT]
    c.line(emp_cx + 28, emp_cy + 20, 445, 538, double=False)
    c.line(445, 538, dep_cx, dep_cy, double=True)

    # Shapes
    for ax, ay, rx, ry, lbl, kw in emp_attrs:
        c.attribute(ax, ay, rx, ry, lbl, **kw)
    for sx, sy, slbl in [(155, 82, "Fname"), (225, 82, "Minit"), (295, 82, "Lname")]:
        c.attribute(sx, sy, 31, 16, slbl)

    c.attribute(860, 160, 36, 17, "Name", key=True)
    c.attribute(975, 160, 42, 17, "Number", key=True)
    c.attribute(918, 106, 52, 20, "Locations", multivalued=True)
    c.attribute(765, 268, 76, 19, "Number_of_employees", derived=True)

    c.attribute(845, 570, 36, 17, "Name", key=True)
    c.attribute(935, 600, 42, 17, "Number", key=True)
    c.attribute(1020, 562, 42, 17, "Location")

    c.attribute(468, 272, 46, 17, "Start_date")
    c.attribute(750, 398, 36, 17, "Hours")

    c.attribute(495, 620, 32, 16, "Name", partial_key=True)
    c.attribute(572, 645, 26, 15, "Sex")
    c.attribute(656, 645, 38, 16, "BirthDate")
    c.attribute(740, 612, 48, 16, "Relationship")

    c.entity(emp_cx, emp_cy, 132, 46, "EMPLOYEE")
    c.entity(dept_cx, dept_cy, 146, 46, "DEPARTMENT")
    c.entity(proj_cx, proj_cy, 128, 46, "PROJECT")
    c.entity(dep_cx, dep_cy, 138, 46, "DEPENDENT", weak=True)

    c.relationship(575, 192, 76, 40, "WORKS_FOR")
    c.relationship(575, 340, 70, 38, "MANAGES")
    c.relationship(925, 368, 68, 36, "CONTROLS")
    c.relationship(648, 455, 72, 38, "WORKS_ON")
    c.relationship(215, 520, 76, 42, "SUPERVISION")
    c.relationship(445, 538, 94, 46, "DEPENDENTS_OF", weak=True)

    # Cardinality & role labels
    c.card_label(492, 194, "N")
    c.card_label(665, 186, "1")
    c.card_label(490, 338, "1")
    c.card_label(664, 334, "1")
    c.card_label(942, 316, "1")
    c.card_label(942, 422, "N")
    c.card_label(555, 426, "M")
    c.card_label(736, 470, "N")
    c.card_label(142, 492, "1")
    c.card_label(285, 492, "N")
    c.note_label(125, 452, "Supervisor")
    c.note_label(308, 452, "Supervisee")
    c.card_label(368, 488, "1")
    c.card_label(536, 566, "N")

    c.save("erd_company.png")


# ---------- 2. HOSPITAL Chen ERD ----------
def build_erd_hospital() -> None:
    c = DiagramCanvas(1060, 580, "HOSPITAL — Sơ đồ Chen ERD (Khoa, Bác sĩ, Ca trực yếu, Bệnh nhân)")

    dept = (165, 175)
    doc = (520, 175)
    shift = (165, 455)
    pat = (880, 175)
    app = (880, 440)
    med = (520, 440)

    # Lines
    c.line(dept[0], dept[1], 345, 175, double=False)
    c.line(345, 175, doc[0], doc[1], double=True)
    c.line(dept[0], dept[1], 165, 315, double=False)
    c.line(165, 315, shift[0], shift[1], double=True)
    # MENTORS recursive on DOCTOR
    c.line(doc[0] - 32, doc[1] + 22, 465, 295)
    c.line(doc[0] + 32, doc[1] + 22, 575, 295)
    c.line(465, 295, 520, 295)
    c.line(575, 295, 520, 295)
    # CONDUCTS: DOCTOR --1-- <CONDUCTS> ==N== APPOINTMENT
    c.line(doc[0] + 55, doc[1] + 20, 700, 325, double=False)
    c.line(700, 325, app[0] - 55, app[1] - 20, double=True)
    # BOOKS: PATIENT --1-- <BOOKS> ==N== APPOINTMENT
    c.line(pat[0], pat[1], 880, 305, double=False)
    c.line(880, 305, app[0], app[1], double=True)
    # INCLUDES: APPOINTMENT --M-- <INCLUDES> --N-- MEDICINE + Dosage
    c.line(app[0], app[1], 700, 440, double=False)
    c.line(700, 440, med[0], med[1], double=False)
    c.line(700, 440, 700, 525)

    # Attributes
    c.line(dept[0], dept[1], 105, 95); c.attribute(105, 95, 40, 17, "DeptID", key=True)
    c.line(dept[0], dept[1], 225, 95); c.attribute(225, 95, 46, 17, "DeptName")
    c.line(doc[0], doc[1], 455, 95); c.attribute(455, 95, 38, 17, "DocID", key=True)
    c.line(doc[0], doc[1], 565, 95); c.attribute(565, 95, 44, 17, "DocName")
    c.line(shift[0], shift[1], 110, 535); c.attribute(110, 535, 42, 17, "ShiftNo", partial_key=True)
    c.line(shift[0], shift[1], 225, 535); c.attribute(225, 535, 42, 17, "ShiftDate")
    c.line(pat[0], pat[1], 830, 95); c.attribute(830, 95, 36, 17, "PatID", key=True)
    c.line(pat[0], pat[1], 935, 95); c.attribute(935, 95, 44, 17, "PatName")
    c.line(app[0], app[1], 835, 525); c.attribute(835, 525, 38, 17, "AppID", key=True)
    c.line(app[0], app[1], 935, 525); c.attribute(935, 525, 42, 17, "AppDate")
    c.line(med[0], med[1], 460, 525); c.attribute(460, 525, 44, 17, "MedCode", key=True)
    c.line(med[0], med[1], 575, 525); c.attribute(575, 525, 44, 17, "MedName")
    c.attribute(700, 525, 42, 17, "Dosage")

    # Entities & Relationships
    c.entity(*dept, 116, 46, "DEPT")
    c.entity(*doc, 128, 46, "DOCTOR")
    c.entity(*shift, 118, 46, "SHIFT", weak=True)
    c.entity(*pat, 126, 46, "PATIENT")
    c.entity(*app, 146, 46, "APPOINTMENT")
    c.entity(*med, 128, 46, "MEDICINE")

    c.relationship(345, 175, 64, 34, "WORKS_IN")
    c.relationship(165, 315, 72, 38, "HAS_SHIFT", weak=True)
    c.relationship(520, 295, 64, 36, "MENTORS")
    c.relationship(700, 325, 64, 34, "CONDUCTS")
    c.relationship(880, 305, 58, 34, "BOOKS")
    c.relationship(700, 440, 62, 34, "INCLUDES")

    c.card_label(265, 160, "1")
    c.card_label(430, 160, "N")
    c.card_label(182, 248, "1")
    c.card_label(182, 392, "N")
    c.card_label(450, 275, "1")
    c.card_label(592, 275, "N")
    c.note_label(426, 244, "Mentor")
    c.note_label(598, 298, "Resident")
    c.card_label(630, 285, "1")
    c.card_label(772, 355, "N")
    c.card_label(898, 245, "1")
    c.card_label(898, 375, "N")
    c.card_label(790, 425, "M")
    c.card_label(612, 425, "N")

    c.save("erd_hospital.png")


# ---------- 3. ECOMMERCE Chen ERD ----------
def build_erd_ecommerce() -> None:
    c = DiagramCanvas(1040, 560, "ECOMMERCE — Sơ đồ Chen ERD (Khách hàng, Đơn hàng, Sản phẩm, Đánh giá)")

    cust = (180, 190)
    orders = (540, 190)
    prod = (875, 190)
    review = (540, 435)
    rimg = (180, 435)

    c.line(cust[0], cust[1], 360, 190, double=False)
    c.line(360, 190, orders[0], orders[1], double=True)
    c.line(360, 190, 360, 105)
    # WISHLIST between CUSTOMER and PRODUCT (curved over top)
    c.polyline([(cust[0], cust[1] - 23), (180, 72), (540, 72), (875, 72), (prod[0], prod[1] - 23)])
    # CONTAINS between ORDERS and PRODUCT
    c.line(orders[0], orders[1], 710, 190, double=True)
    c.line(710, 190, prod[0], prod[1], double=False)
    # HAS_REVIEW: PRODUCT --1-- <HAS_REV> ==N== REVIEW
    c.polyline([(prod[0], prod[1] + 23), (875, 435), (710, 435), (review[0], review[1])], double=False)
    c.line(710, 435, review[0], review[1], double=True)
    # HAS_IMG: REVIEW --1-- <<HAS_IMG>> ==N== [REVIEW_IMAGE]
    c.line(review[0], review[1], 360, 435, double=False)
    c.line(360, 435, rimg[0], rimg[1], double=True)

    # Attributes
    c.line(cust[0], cust[1], 88, 120); c.attribute(88, 120, 38, 17, "CustID", key=True)
    c.line(cust[0], cust[1], 92, 265); c.attribute(92, 265, 52, 20, "CouponCodes", multivalued=True)
    c.line(orders[0], orders[1], 470, 275); c.attribute(470, 275, 40, 17, "OrderID", key=True)
    c.line(orders[0], orders[1], 610, 275); c.attribute(610, 275, 54, 18, "TotalAmount", derived=True)
    c.line(prod[0], prod[1], 960, 120); c.attribute(960, 120, 38, 17, "ProdID", key=True)
    c.line(prod[0], prod[1], 960, 265); c.attribute(960, 265, 36, 17, "Price")
    c.line(review[0], review[1], 540, 515); c.attribute(540, 515, 40, 17, "RevID", key=True)
    c.line(rimg[0], rimg[1], 115, 515); c.attribute(115, 515, 40, 17, "ImgSeq", partial_key=True)
    c.line(rimg[0], rimg[1], 245, 515); c.attribute(245, 515, 38, 17, "ImgURL")
    c.attribute(360, 105, 58, 17, "PlacedChannel")

    c.entity(*cust, 132, 46, "CUSTOMER")
    c.entity(*orders, 118, 46, "ORDERS")
    c.entity(*prod, 122, 46, "PRODUCT")
    c.entity(*review, 118, 46, "REVIEW")
    c.entity(*rimg, 146, 46, "REVIEW_IMAGE", weak=True)

    c.relationship(360, 190, 58, 34, "PLACES")
    c.relationship(540, 72, 64, 30, "WISHLIST")
    c.relationship(710, 190, 62, 34, "CONTAINS")
    c.relationship(710, 435, 60, 34, "HAS_REV")
    c.relationship(360, 435, 68, 38, "HAS_IMG", weak=True)

    c.card_label(280, 174, "1")
    c.card_label(445, 174, "N")
    c.card_label(235, 58, "M")
    c.card_label(790, 58, "N")
    c.card_label(625, 174, "M")
    c.card_label(790, 174, "N")
    c.card_label(830, 418, "1")
    c.card_label(622, 418, "N")
    c.card_label(455, 418, "1")
    c.card_label(275, 418, "N")

    c.save("erd_ecommerce.png")


# ---------- 4. AIRLINE Chen ERD (Weak Entity + Ternary) ----------
def build_erd_airline() -> None:
    c = DiagramCanvas(1040, 540, "AIRLINE — Thực thể yếu FLIGHT_LEG & Mối kết hợp bậc 3 ASSIGNMENT")

    airline = (160, 165)
    flight = (470, 165)
    leg = (470, 385)
    airport = (160, 385)
    pilot = (875, 250)
    aircraft = (875, 465)

    c.line(airline[0], airline[1], 315, 165, double=False)
    c.line(315, 165, flight[0], flight[1], double=True)
    c.line(flight[0], flight[1], 470, 275, double=False)
    c.line(470, 275, leg[0], leg[1], double=True)
    c.line(airport[0], airport[1], 315, 385, double=False)
    c.line(315, 385, leg[0], leg[1], double=True)
    # Ternary ASSIGNMENT linking FLIGHT_LEG, PILOT, AIRCRAFT
    c.line(leg[0] + 68, leg[1], 680, 385)
    c.line(680, 385, pilot[0], pilot[1])
    c.line(680, 385, aircraft[0], aircraft[1])

    c.line(airline[0], airline[1], 160, 92); c.attribute(160, 92, 52, 17, "AirlineCode", key=True)
    c.line(flight[0], flight[1], 470, 92); c.attribute(470, 92, 46, 17, "FlightNo", key=True)
    c.line(leg[0], leg[1], 470, 475); c.attribute(470, 475, 42, 17, "LegNo", partial_key=True)
    c.line(airport[0], airport[1], 160, 475); c.attribute(160, 475, 50, 17, "AirportCode", key=True)
    c.line(pilot[0], pilot[1], 960, 175); c.attribute(960, 175, 42, 17, "PilotID", key=True)
    c.line(aircraft[0], aircraft[1], 960, 390); c.attribute(960, 390, 42, 17, "PlaneID", key=True)

    c.entity(*airline, 120, 46, "AIRLINE")
    c.entity(*flight, 118, 46, "FLIGHT")
    c.entity(*leg, 138, 46, "FLIGHT_LEG", weak=True)
    c.entity(*airport, 120, 46, "AIRPORT")
    c.entity(*pilot, 112, 46, "PILOT")
    c.entity(*aircraft, 124, 46, "AIRCRAFT")

    c.relationship(315, 165, 58, 34, "OPERATES")
    c.relationship(470, 275, 62, 36, "HAS_LEG", weak=True)
    c.relationship(315, 385, 60, 34, "DEPARTS")
    c.relationship(680, 385, 72, 40, "ASSIGNMENT")

    c.card_label(242, 150, "1")
    c.card_label(395, 150, "N")
    c.card_label(486, 222, "1")
    c.card_label(486, 336, "N")
    c.card_label(240, 370, "1")
    c.card_label(382, 370, "N")
    c.card_label(578, 368, "M")
    c.card_label(792, 290, "N")
    c.card_label(792, 442, "1")
    c.note_label(715, 505, "Lưu ý: (FLIGHT_LEG, PILOT) → tối đa 1 AIRCRAFT")

    c.save("erd_airline.png")


# ---------- 5. FAN TRAP & CHASM TRAP ----------
def build_erd_traps() -> None:
    c = DiagramCanvas(1220, 460, "Bẫy kết nối trên ERD — Fan Trap (Trái) & Chasm Trap (Phải)")

    # Divider
    c.line(610, 58, 610, 435, dashed=True, width=1.4)

    # LEFT: FAN TRAP
    c.box_caption(305, 86, "Sơ đồ A: STAFF — DIVISION — BRANCH")
    c.line(78, 225, 532, 225)
    c.entity(78, 225, 88, 42, "STAFF")
    c.relationship(192, 225, 48, 30, "WORKS")
    c.entity(305, 225, 102, 42, "DIVISION")
    c.relationship(418, 225, 46, 30, "HAS")
    c.entity(532, 225, 92, 42, "BRANCH")
    c.card_label(134, 204, "N")
    c.card_label(246, 204, "1")
    c.card_label(366, 204, "1")
    c.card_label(476, 204, "N")
    c.note_label(305, 315, "D1 có nhân viên {SG37, SG14} và chi nhánh {B003, B007}.")
    c.note_label(305, 342, "Không xác định được SG37 làm ở chi nhánh nào!")
    c.note_label(305, 385, "Dấu hiệu: hai nhánh 1:N tỏa ra từ cùng thực thể DIVISION")

    # RIGHT: CHASM TRAP
    c.box_caption(915, 86, "Sơ đồ B: BRANCH — STAFF — PROPERTY_FOR_RENT")
    c.line(688, 225, 1142, 225)
    c.entity(688, 225, 92, 42, "BRANCH")
    c.relationship(798, 225, 46, 30, "HAS")
    c.entity(905, 225, 84, 42, "STAFF")
    c.relationship(1022, 225, 58, 32, "OVERSEES")
    c.entity(1142, 225, 108, 42, "PROPERTY")
    c.card_label(744, 204, "1")
    c.card_label(852, 204, "0..N")
    c.card_label(958, 204, "0..1")
    c.card_label(1084, 204, "0..N")
    c.note_label(915, 315, "Căn nhà PA14 chưa được giao cho STAFF nào phụ trách.")
    c.note_label(915, 342, "Không truy ngược được PA14 thuộc BRANCH nào!")
    c.note_label(915, 385, "Dấu hiệu: đường đi chứa tham gia tùy chọn (min = 0)")

    c.save("erd_traps.png")


# ---------- 6. (min, max) NOTATION ----------
def build_erd_minmax_uml() -> None:
    c = DiagramCanvas(1020, 440, "UNIVERSITY — Ký pháp (min, max) đặt sát cạnh thực thể")

    c.line(170, 165, 360, 165, double=True)
    c.line(360, 165, 550, 165, double=True)
    c.line(550, 165, 725, 165, double=False)
    c.line(725, 165, 895, 165, double=False)
    c.line(895, 165, 895, 310, double=False)
    c.line(895, 310, 725, 310, double=False)
    c.line(725, 310, 550, 310, double=True)
    c.line(725, 310, 725, 390)

    c.attribute(725, 390, 42, 18, "Grade")
    c.entity(155, 165, 140, 46, "DEPARTMENT")
    c.relationship(360, 165, 62, 34, "EMPLOYS")
    c.entity(550, 165, 128, 46, "LECTURER")
    c.relationship(725, 165, 58, 34, "ADVISES")
    c.entity(895, 165, 124, 46, "STUDENT")
    c.relationship(725, 310, 62, 34, "ENROLLS")
    c.entity(550, 310, 124, 46, "COURSE")

    c.card_label(262, 142, "(1, N)")
    c.card_label(455, 142, "(1, 1)")
    c.card_label(644, 142, "(0, N)")
    c.card_label(806, 142, "(0, 1)")
    c.card_label(820, 290, "(0, M)")
    c.card_label(638, 290, "(1, N)")

    c.note_label(510, 72, "Ghi chú: (min, max) đặt NGAY CẠNH thực thể đang xét số lần tham gia mối kết hợp")
    c.save("erd_minmax_uml.png")


# ---------- 7. EER HOSPITAL (Overlapping Total + Disjoint Partial Attribute-defined) ----------
def build_eer_hospital_staff() -> None:
    c = DiagramCanvas(1060, 490, "HOSPITAL — Sơ đồ EER: (o, Total) bên trái & (d, Partial) bên phải")

    c.line(530, 58, 530, 460, dashed=True, width=1.4)

    # LEFT: STAFF -> (o) Total -> DOCTOR, NURSE, ADMIN
    c.line(265, 138, 265, 222, double=True)
    for sx, sy, ang in [(115, 355, 125), (265, 355, 90), (415, 355, 55)]:
        c.line(265, 222, sx, sy - 23)
    c.entity(265, 115, 136, 46, "STAFF")
    c.circle(265, 222, 22, "o")
    c.subset_arc(190, 288, 12, 135)
    c.subset_arc(265, 296, 12, 90)
    c.subset_arc(340, 288, 12, 45)
    c.entity(115, 355, 112, 44, "DOCTOR")
    c.entity(265, 355, 112, 44, "NURSE")
    c.entity(415, 355, 112, 44, "ADMIN")
    c.note_label(265, 425, "Nét đôi từ STAFF xuống (o): Total + Overlapping")

    # RIGHT: PATIENT -> PatientType -> (d) Partial -> INPATIENT, OUTPATIENT
    c.line(795, 138, 795, 222, double=False)
    for sx in (680, 910):
        c.line(795, 222, sx, 332)
    c.entity(795, 115, 138, 46, "PATIENT")
    c.circle(795, 222, 22, "d")
    c.note_label(855, 178, "PatientType")
    c.subset_arc(738, 276, 12, 135)
    c.subset_arc(852, 276, 12, 45)
    c.entity(680, 355, 136, 44, "INPATIENT")
    c.entity(910, 355, 140, 44, "OUTPATIENT")
    c.note_label(795, 425, "Nét đơn từ PATIENT xuống (d): Partial + Disjoint")

    c.save("eer_hospital_staff.png")


# ---------- 8. EER UNIVERSITY LATTICE ----------
def build_eer_university_lattice() -> None:
    c = DiagramCanvas(1020, 560, "UNIVERSITY — Hệ thống phân cấp dạng Dàn (Specialization Lattice)")

    # PERSON -> (o) Partial -> EMPLOYEE, STUDENT, ALUMNUS
    c.line(510, 125, 510, 200, double=False)
    c.line(510, 200, 250, 290)
    c.line(510, 200, 510, 290)
    c.line(510, 200, 770, 290)
    # EMPLOYEE & STUDENT -> STUDENT_ASSISTANT (Shared Subclass)
    c.line(250, 335, 380, 465)
    c.line(510, 335, 380, 465)

    # Attributes on PERSON
    c.line(510, 102, 375, 102); c.attribute(375, 102, 36, 17, "SSN", key=True)
    c.line(510, 102, 645, 102); c.attribute(645, 102, 40, 17, "Name")
    c.line(250, 312, 118, 312); c.attribute(118, 312, 40, 17, "Salary")
    c.line(510, 312, 625, 382); c.attribute(625, 382, 40, 17, "Major")
    c.line(380, 488, 575, 488); c.attribute(575, 488, 54, 17, "PercentTime")

    c.entity(510, 102, 134, 46, "PERSON")
    c.circle(510, 200, 22, "o")
    c.subset_arc(382, 244, 12, 155)
    c.subset_arc(510, 250, 12, 90)
    c.subset_arc(638, 244, 12, 25)
    c.entity(250, 312, 136, 46, "EMPLOYEE")
    c.entity(510, 312, 128, 46, "STUDENT")
    c.entity(770, 312, 128, 46, "ALUMNUS")
    c.subset_arc(312, 398, 12, 45)
    c.subset_arc(448, 398, 12, 135)
    c.entity(380, 488, 198, 46, "STUDENT_ASSISTANT")
    c.note_label(380, 536, "Shared Subclass (Multiple Inheritance): kế thừa PERSON đúng 1 lần")

    c.save("eer_university_lattice.png")


# ---------- 9. EER VEHICLE REGISTRATION (Category / Union Type U) ----------
def build_eer_vehicle_category() -> None:
    c = DiagramCanvas(1080, 540, "VEHICLE REGISTRATION — Kiểu hợp Category / Union Type (U)")

    # Left: {PERSON, BANK, COMPANY} -> (U) Partial -> OWNER
    for sx in (120, 265, 415):
        c.line(sx, 145, 265, 265)
    c.line(265, 265, 265, 365, double=False)

    # Right: {CAR, TRUCK} -> (U) Total -> REGISTERED_VEHICLE
    for sx in (755, 925):
        c.line(sx, 145, 840, 265)
    c.line(840, 265, 840, 365, double=True)

    # Relationship OWNS between OWNER and REGISTERED_VEHICLE
    c.line(265, 390, 555, 390, double=False)
    c.line(555, 390, 840, 390, double=True)
    c.line(555, 390, 555, 472)
    c.attribute(555, 472, 58, 18, "PurchaseDate")

    # Keys on parent classes (different key types!)
    c.line(120, 122, 120, 74); c.attribute(120, 74, 34, 15, "SSN", key=True)
    c.line(265, 122, 265, 74); c.attribute(265, 74, 42, 15, "BName", key=True)
    c.line(415, 122, 415, 74); c.attribute(415, 74, 42, 15, "CName", key=True)
    c.line(755, 122, 755, 74); c.attribute(755, 74, 44, 15, "CarID", key=True)
    c.line(925, 122, 925, 74); c.attribute(925, 74, 46, 15, "TruckID", key=True)

    c.entity(120, 122, 114, 44, "PERSON")
    c.entity(265, 122, 108, 44, "BANK")
    c.entity(415, 122, 122, 44, "COMPANY")
    c.circle(265, 265, 23, "U")
    c.entity(265, 390, 126, 46, "OWNER")
    c.note_label(185, 322, "Partial (nét đơn)")

    c.entity(755, 122, 112, 44, "CAR")
    c.entity(925, 122, 118, 44, "TRUCK")
    c.circle(840, 265, 23, "U")
    c.entity(840, 390, 194, 46, "REGISTERED_VEHICLE")
    c.note_label(922, 322, "Total (nét đôi)")

    c.relationship(555, 390, 56, 34, "OWNS")
    c.card_label(435, 372, "M")
    c.card_label(665, 372, "N")

    c.save("eer_vehicle_category.png")


# ---------- 10. EER BANKING ----------
def build_eer_banking_accounts() -> None:
    c = DiagramCanvas(980, 490, "BANKING — Sơ đồ EER: Tài khoản (d, Total) & Quan hệ kế thừa")

    c.line(180, 165, 385, 165)
    c.line(385, 165, 595, 165, double=True)
    c.line(595, 188, 595, 285, double=True)
    c.line(595, 285, 445, 390)
    c.line(595, 285, 745, 390)

    c.line(180, 165, 180, 92); c.attribute(180, 92, 42, 17, "CustID", key=True)
    c.line(595, 165, 535, 92); c.attribute(535, 92, 42, 17, "AccNo", key=True)
    c.line(595, 165, 660, 92); c.attribute(660, 92, 44, 17, "Balance")
    c.line(445, 390, 445, 458); c.attribute(445, 458, 56, 17, "InterestRate")
    c.line(745, 390, 745, 458); c.attribute(745, 458, 64, 17, "OverdraftLimit")

    c.entity(180, 165, 134, 46, "CUSTOMER")
    c.relationship(385, 165, 56, 34, "HOLDS")
    c.entity(595, 165, 134, 46, "ACCOUNT")
    c.circle(595, 285, 22, "d")
    c.subset_arc(518, 340, 12, 135)
    c.subset_arc(672, 340, 12, 45)
    c.entity(445, 390, 152, 46, "SAVINGS_ACC")
    c.entity(745, 390, 162, 46, "CHECKING_ACC")

    c.card_label(288, 146, "M")
    c.card_label(486, 146, "N")
    c.note_label(690, 236, "Total (nét đôi) + Disjoint (d)")

    c.save("eer_banking_accounts.png")


def main() -> None:
    builders = [
        build_erd_company,
        build_erd_hospital,
        build_erd_ecommerce,
        build_erd_airline,
        build_erd_traps,
        build_erd_minmax_uml,
        build_eer_hospital_staff,
        build_eer_university_lattice,
        build_eer_vehicle_category,
        build_eer_banking_accounts,
    ]
    for fn in builders:
        fn()
    print(f"Generated {len(builders)} PNG diagrams into {OUT_DIR} and mirrored to {MIRROR_DIR}")


if __name__ == "__main__":
    main()
