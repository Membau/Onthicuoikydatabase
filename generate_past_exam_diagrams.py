"""Generate 8 crisp monochrome PNG diagrams for HCMUT past exams HK142 & HK202."""

from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from generate_er_diagrams import DiagramCanvas  # noqa: E402


# 1. HK142 Q7 — Composite attribute equivalence (A) & Báo/phát hành (B)
def build_hk142_q7() -> None:
    c = DiagramCanvas(980, 520, "HK142 Câu 7 — So sánh tương đương hai sơ đồ thuộc tính A và B")
    c.line(20, 260, 960, 260, dashed=True, width=1.4)

    # Row A: Composite Họ và Tên <-> separated Họ, Tên
    c.box_caption(58, 140, "A.")
    # Left of A
    c.line(245, 195, 155, 130)
    c.line(245, 195, 290, 130)
    c.line(290, 130, 245, 78)
    c.line(290, 130, 340, 78)
    c.entity(245, 195, 120, 42, "Nhân viên")
    c.attribute(155, 130, 40, 17, "Mã NV", key=True)
    c.attribute(290, 130, 54, 18, "Họ và Tên")
    c.attribute(245, 78, 30, 15, "Họ")
    c.attribute(340, 78, 32, 15, "Tên")
    c.text(470, 145, "tương đương", font=c.f_card)
    # Right of A
    c.line(700, 195, 610, 130)
    c.line(700, 195, 700, 108)
    c.line(700, 195, 790, 130)
    c.entity(700, 195, 120, 42, "Nhân viên")
    c.attribute(610, 130, 40, 17, "Mã NV", key=True)
    c.attribute(700, 108, 32, 16, "Họ")
    c.attribute(790, 130, 34, 16, "Tên")

    # Row B: Báo with relationship phát hành <-> Báo with attribute Ngày bắt đầu
    c.box_caption(58, 395, "B.")
    # Left of B
    c.line(245, 455, 155, 390)
    c.line(245, 455, 215, 328)
    c.line(245, 455, 300, 382)
    c.line(300, 382, 355, 328)
    c.entity(245, 455, 110, 42, "Báo")
    c.attribute(155, 390, 30, 16, "ID", key=True)
    c.attribute(215, 328, 44, 16, "số lượng")
    c.relationship(300, 382, 54, 28, "phát hành")
    c.attribute(355, 328, 56, 17, "Ngày bắt đầu")
    c.text(470, 395, "tương đương", font=c.f_card)
    # Right of B
    c.line(700, 455, 610, 390)
    c.line(700, 455, 675, 328)
    c.line(700, 455, 790, 390)
    c.entity(700, 455, 110, 42, "Báo")
    c.attribute(610, 390, 30, 16, "ID", key=True)
    c.attribute(675, 328, 44, 16, "số lượng")
    c.attribute(790, 390, 56, 17, "Ngày bắt đầu")

    c.save("hk142_q7_attrs.png")


# 2. HK142 Q25 — Nhân viên tín dụng -> (d) Partial -> {Cá nhân, Doanh nghiệp}
def build_hk142_q25() -> None:
    c = DiagramCanvas(780, 360, "HK142 Câu 25 — EERD Nhân viên tín dụng (d, Partial)")
    c.line(390, 118, 390, 195, double=False)
    c.line(390, 195, 225, 290)
    c.line(390, 195, 555, 290)
    c.entity(390, 95, 220, 46, "Nhân viên tín dụng")
    c.circle(390, 195, 22, "d")
    c.subset_arc(308, 242, 12, 120)
    c.subset_arc(472, 242, 12, 60)
    c.entity(225, 290, 150, 44, "Cá nhân")
    c.entity(555, 290, 160, 44, "Doanh nghiệp")
    c.save("hk142_q25_eer.png")


# 3. HK142 Q28 — Nhân Viên --1-- <Quản Lý> --1-- Phòng Ban
def build_hk142_q28() -> None:
    c = DiagramCanvas(880, 300, "HK142 Câu 28 — Ánh xạ mối kết hợp 1:1 Quản Lý")
    c.line(180, 150, 700, 150)
    c.line(180, 150, 180, 82); c.attribute(180, 82, 42, 17, "Mã NV", key=True)
    c.line(180, 150, 180, 222); c.attribute(180, 222, 44, 17, "Tên NV")
    c.line(700, 150, 700, 82); c.attribute(700, 82, 42, 17, "Mã PB", key=True)
    c.line(700, 150, 700, 222); c.attribute(700, 222, 44, 17, "Tên PB")
    c.entity(180, 150, 140, 46, "Nhân Viên")
    c.relationship(440, 150, 70, 38, "Quản Lý")
    c.entity(700, 150, 140, 46, "Phòng Ban")
    c.card_label(312, 128, "1")
    c.card_label(568, 128, "1")
    c.save("hk142_q28_1to1.png")


# 4. HK202 Q2 — Employee -> Contractor (4 options A, B, C, D)
def build_hk202_q2() -> None:
    c = DiagramCanvas(860, 500, "HK202 Câu 2 — Chọn EERD đúng mô tả Employee và Contractor")
    panels = [
        (215, 165, "A.", None, False),
        (645, 165, "B.", "d", False),
        (215, 380, "C.", "o", False),
        (645, 380, "D.", None, True),
    ]
    for cx, cy, lbl, sym, dbl in panels:
        c.box_caption(cx - 125, cy - 82, lbl)
        if sym:
            c.line(cx, cy - 62, cx, cy, double=dbl)
            c.line(cx, cy, cx, cy + 68)
            c.circle(cx, cy, 20, sym)
            c.subset_arc(cx, cy + 40, 11, 90)
        else:
            c.line(cx, cy - 62, cx, cy + 68, double=dbl)
            c.subset_arc(cx, cy + 4, 12, 90)
        c.entity(cx, cy - 82, 155, 42, "Employee")
        c.entity(cx, cy + 82, 155, 42, "Contractor")
    c.save("hk202_q2_contractor.png")


# 5. HK202 Q7 — Fan trap: Nhân viên ==N== <làm tại> --1-- Chi nhánh --1-- <thuộc> --N-- Thiết bị
def build_hk202_q7() -> None:
    c = DiagramCanvas(920, 380, "HK202 Câu 7 — Xác định bẫy kết nối trên ERD")
    c.line(150, 115, 430, 115, double=True)
    c.line(430, 115, 750, 115, double=False)
    c.line(750, 115, 750, 290, double=False)
    c.line(750, 290, 150, 290, double=False)
    c.entity(150, 115, 150, 46, "Nhân viên")
    c.relationship(430, 115, 68, 36, "làm tại")
    c.entity(750, 115, 150, 46, "Chi nhánh")
    c.relationship(750, 290, 62, 36, "thuộc")
    c.entity(150, 290, 150, 46, "Thiết bị")
    c.card_label(292, 90, "N")
    c.card_label(575, 90, "1")
    c.card_label(772, 198, "1")
    c.card_label(580, 268, "N")
    c.save("hk202_q7_fantrap.png")


# 6. HK202 Q16 — A(a1,a2) ==1== <R(r)> ==1== B(b1,b2) (both total)
def build_hk202_q16() -> None:
    c = DiagramCanvas(880, 300, "HK202 Câu 16 — Ánh xạ 1:1 Total cả hai phía (A và B)")
    c.line(180, 185, 700, 185, double=True)
    c.line(180, 185, 120, 95); c.attribute(120, 95, 36, 17, "a1", key=True)
    c.line(180, 185, 240, 95); c.attribute(240, 95, 36, 17, "a2")
    c.line(440, 185, 440, 95); c.attribute(440, 95, 34, 17, "r")
    c.line(700, 185, 640, 95); c.attribute(640, 95, 36, 17, "b1", key=True)
    c.line(700, 185, 760, 95); c.attribute(760, 95, 36, 17, "b2")
    c.entity(180, 185, 140, 48, "A")
    c.relationship(440, 185, 66, 38, "R")
    c.entity(700, 185, 140, 48, "B")
    c.card_label(305, 158, "1")
    c.card_label(575, 158, "1")
    c.save("hk202_q16_1to1_total.png")


# 7. HK202 Q27 — Hoá đơn / Sản phẩm / Khách hàng (a: binary, b: ternary)
def build_hk202_q27() -> None:
    c = DiagramCanvas(980, 560, "HK202 Câu 27 — So sánh ERD (a) hai nhị phân và (b) một tam phân")
    c.line(20, 290, 960, 290, dashed=True, width=1.4)

    # (a)
    c.box_caption(45, 72, "a.")
    c.line(195, 145, 790, 145, double=True)
    c.line(195, 145, 195, 240, double=True)
    c.line(195, 240, 345, 240, double=True)
    c.line(345, 240, 540, 240, double=False)
    c.line(195, 145, 115, 86); c.attribute(115, 86, 40, 16, "Mã HĐ", key=True)
    c.line(195, 145, 265, 86); c.attribute(265, 86, 48, 16, "Ngày xuất")
    c.line(790, 145, 735, 86); c.attribute(735, 86, 40, 16, "Mã SP", key=True)
    c.line(790, 145, 855, 86); c.attribute(855, 86, 40, 16, "Tên SP")
    c.line(540, 240, 540, 190); c.attribute(540, 190, 42, 15, "Mã KH", key=True)
    c.line(540, 240, 685, 240); c.attribute(685, 240, 44, 15, "Tên KH")
    c.entity(195, 145, 130, 42, "Hoá đơn")
    c.relationship(490, 145, 62, 32, "bao gồm")
    c.entity(790, 145, 130, 42, "Sản phẩm")
    c.relationship(345, 240, 52, 28, "thuộc")
    c.entity(540, 240, 126, 40, "Khách hàng")
    c.card_label(345, 125, "1")
    c.card_label(635, 125, "N")
    c.card_label(222, 214, "N")
    c.card_label(438, 224, "1")

    # (b)
    c.box_caption(45, 328, "b.")
    c.line(195, 395, 790, 395)
    c.line(490, 395, 490, 505)
    c.line(195, 395, 115, 336); c.attribute(115, 336, 40, 16, "Mã HĐ", key=True)
    c.line(195, 395, 265, 336); c.attribute(265, 336, 48, 16, "Ngày xuất")
    c.line(790, 395, 735, 336); c.attribute(735, 336, 40, 16, "Mã SP", key=True)
    c.line(790, 395, 855, 336); c.attribute(855, 336, 40, 16, "Tên SP")
    c.line(490, 505, 345, 505); c.attribute(345, 505, 42, 16, "Mã KH", key=True)
    c.line(490, 505, 635, 505); c.attribute(635, 505, 44, 16, "Tên KH")
    c.entity(195, 395, 130, 42, "Hoá đơn")
    c.relationship(490, 395, 64, 34, "bao gồm")
    c.entity(790, 395, 130, 42, "Sản phẩm")
    c.entity(490, 505, 136, 42, "Khách hàng")
    c.card_label(345, 376, "1")
    c.card_label(635, 376, "N")
    c.card_label(512, 452, "1")

    c.save("hk202_q27_invoice_erd.png")


# 8. HK202 Q34 — REGISTERED_VEHICLE <- (U) Partial <- {CAR, TRUCK}
def build_hk202_q34() -> None:
    c = DiagramCanvas(960, 500, "HK202 Câu 34 — EERD Category / Union Type (REGISTERED_VEHICLE)")
    c.line(480, 128, 480, 232, double=False)
    c.line(480, 232, 310, 355)
    c.line(480, 232, 650, 355)

    # Attributes
    c.line(480, 128, 665, 76); c.attribute(665, 76, 68, 17, "LicensePlateNo", key=True)
    c.line(310, 355, 135, 428); c.attribute(135, 428, 44, 17, "VehicleId", key=True)
    c.line(310, 355, 100, 355); c.attribute(100, 355, 38, 16, "CStyle")
    c.line(310, 355, 150, 290); c.attribute(150, 290, 40, 16, "CMake")
    c.line(310, 355, 225, 260); c.attribute(225, 260, 40, 16, "CModel")
    c.line(310, 355, 315, 240); c.attribute(315, 240, 36, 16, "CYear")

    c.line(650, 355, 825, 428); c.attribute(825, 428, 44, 17, "VehicleId", key=True)
    c.line(650, 355, 860, 355); c.attribute(860, 355, 42, 16, "Tonnage")
    c.line(650, 355, 810, 290); c.attribute(810, 290, 40, 16, "TModel")
    c.line(650, 355, 735, 260); c.attribute(735, 260, 40, 16, "TMake")
    c.line(650, 355, 650, 240); c.attribute(650, 240, 36, 16, "TYear")

    c.entity(480, 128, 224, 46, "REGISTERED_VEHICLE")
    c.subset_arc(480, 182, 14, 270)
    c.circle(480, 232, 24, "U")
    c.entity(310, 355, 122, 44, "CAR")
    c.entity(650, 355, 128, 44, "TRUCK")
    c.note_label(480, 442, "Chú ý: đường nối từ (U) lên REGISTERED_VEHICLE là nét đơn (Partial Category)")
    c.save("hk202_q34_vehicle_u.png")


def main() -> None:
    builders = [
        build_hk142_q7,
        build_hk142_q25,
        build_hk142_q28,
        build_hk202_q2,
        build_hk202_q7,
        build_hk202_q16,
        build_hk202_q27,
        build_hk202_q34,
    ]
    for fn in builders:
        fn()
    print(f"Generated {len(builders)} past-exam diagrams.")


if __name__ == "__main__":
    main()
