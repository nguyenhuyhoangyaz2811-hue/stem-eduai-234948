"""
Script xuất báo cáo kết quả kiểm thử G4.1 ra file Excel chuyên nghiệp (.xlsx)
Đầu ra: docs/testing/G4.1_BangKetQua_TestCase_STEM_EduAI_234948.xlsx
"""

from __future__ import annotations

import math
import platform
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import fastapi
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

TESTS_DIR = Path(__file__).resolve().parent
BACKEND_DIR = TESTS_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent

for p in (str(BACKEND_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from test_g4_1_suite import run_all_test_cases  # noqa: E402

OUTPUT_XLSX = PROJECT_ROOT / "docs" / "testing" / "G4.1_BangKetQua_TestCase_STEM_EduAI_234948.xlsx"

FONT_FAMILY = "Times New Roman"

# Bảng màu chuẩn thương hiệu STEM-EduAI
NAVY = "1F4E79"
TEAL = "0F766E"
SLATE_HEADER = "E2E8F0"
ZEBRA_LIGHT = "F8FAFC"
WHITE = "FFFFFF"
PASS_BG = "DCFCE7"
PASS_FG = "166534"
FAIL_BG = "FEE2E2"
FAIL_FG = "991B1B"
BORDER_COLOR = "CBD5E1"
DARK_TEXT = "0F172A"
MUTED_TEXT = "475569"

THIN_SIDE = Side(style="thin", color=BORDER_COLOR)
MED_NAVY = Side(style="medium", color=NAVY)
ALL_THIN_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)


def _font(size: int = 11, bold: bool = False, italic: bool = False, color: str = DARK_TEXT) -> Font:
    return Font(name=FONT_FAMILY, size=size, bold=bold, italic=italic, color=color)


def _fill(hex_color: str) -> PatternFill:
    return PatternFill(start_color=hex_color, end_color=hex_color, fill_type="solid")


def _estimate_row_height(texts: List[str], col_widths: List[float], font_size: int = 10, min_height: float = 24.0) -> float:
    max_lines = 1
    for text, width in zip(texts, col_widths):
        s = str(text or "")
        effective_chars = max(int((width - 2) * (10.5 / font_size)), 8)
        lines = 0
        for part in s.split("\n"):
            lines += max(1, math.ceil(len(part) / effective_chars))
        if lines > max_lines:
            max_lines = lines
    return max(min_height, max_lines * (font_size * 1.48) + 8)


def _style_table_header(ws, row_idx: int, col_start: int, col_end: int, bg_hex: str = NAVY) -> None:
    ws.row_dimensions[row_idx].height = 28
    for c in range(col_start, col_end + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.font = _font(11, bold=True, color=WHITE)
        cell.fill = _fill(bg_hex)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = ALL_THIN_BORDER


def build_excel_report(results: List[Dict], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()

    # =========================================================================
    # SHEET 1: TongQuan_KiemThu
    # =========================================================================
    ws_sum = wb.active
    ws_sum.title = "TongQuan_KiemThu"
    ws_sum.views.sheetView[0].showGridLines = True

    detail_start_row = 5
    detail_end_row = detail_start_row + len(results) - 1
    sh_ref = "Bang_TestCase_ChiTiet"

    # Banner tiêu đề
    ws_sum.merge_cells("A1:F1")
    ws_sum["A1"] = "TRƯỜNG ĐẠI HỌC NAM CẦN THƠ — KHOA CÔNG NGHỆ THÔNG TIN"
    ws_sum["A1"].font = _font(12, bold=True, color=WHITE)
    ws_sum["A1"].fill = _fill(NAVY)
    ws_sum["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws_sum.row_dimensions[1].height = 26

    ws_sum.merge_cells("A2:F2")
    ws_sum["A2"] = "BÁO CÁO KẾT QUẢ KIỂM THỬ CHỨC NĂNG, BẢO MẬT RBAC & KIỂM THỬ BIÊN (BVA) — MỐC G4.1"
    ws_sum["A2"].font = _font(13, bold=True, color=WHITE)
    ws_sum["A2"].fill = _fill(TEAL)
    ws_sum["A2"].alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws_sum.row_dimensions[2].height = 32

    ws_sum.row_dimensions[3].height = 10

    # Phần 1: Thông tin đồ án & môi trường kiểm thử
    ws_sum.merge_cells("A4:F4")
    ws_sum["A4"] = "1. THÔNG TIN ĐỒ ÁN & MÔI TRƯỜNG KIỂM THỬ"
    ws_sum["A4"].font = _font(11, bold=True, color=WHITE)
    ws_sum["A4"].fill = _fill(NAVY)
    ws_sum["A4"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_sum.row_dimensions[4].height = 24

    env_str = (
        f"Python {platform.python_version()} | FastAPI {fastapi.__version__} | "
        f"SQLite {sqlite3.sqlite_version} (CSDL tạm 3NF độc lập) | Pytest + TestClient"
    )
    meta_rows = [
        ("Tên đề tài", "Xây dựng Hệ thống Hỗ trợ Việc Học STEM cho Học sinh (STEM-EduAI) — Đề tài 125"),
        ("Sinh viên thực hiện", "Nguyễn Huy Hoàng"),
        ("MSSV / Lớp", "234948 — Lớp DH23TIN05"),
        ("Đơn vị đào tạo", "Khoa Công nghệ Thông tin, Trường Đại học Nam Cần Thơ"),
        ("Ngày thực hiện kiểm thử", datetime.now().strftime("%d/%m/%Y %H:%M:%S")),
        ("Môi trường kiểm thử", env_str),
        ("Phạm vi kiểm thử (G4.1)", "Xác thực & RBAC (FR-01,02), CRUD STEM & FK (FR-03..06), Mô phỏng Canvas BVA (FR-09), Master-Detail & ACID/AI (FR-07,10,11), Dashboard/CSV/Backup (FR-12..14)"),
    ]

    cur_row = 5
    for label, val in meta_rows:
        ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=2)
        ws_sum.merge_cells(start_row=cur_row, start_column=3, end_row=cur_row, end_column=6)
        c_lbl = ws_sum.cell(row=cur_row, column=1, value=label)
        c_val = ws_sum.cell(row=cur_row, column=3, value=val)
        c_lbl.font = _font(11, bold=True, color=NAVY)
        c_lbl.fill = _fill(ZEBRA_LIGHT)
        c_lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1, wrap_text=True)
        c_val.font = _font(11, color=DARK_TEXT)
        c_val.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        for col in range(1, 7):
            ws_sum.cell(row=cur_row, column=col).border = ALL_THIN_BORDER
        ws_sum.row_dimensions[cur_row].height = 24 if len(val) < 95 else 34
        cur_row += 1

    cur_row += 1

    # Phần 2: Tổng hợp kết quả kiểm thử (dùng công thức Excel động)
    ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=6)
    ws_sum.cell(row=cur_row, column=1, value="2. TỔNG HỢP KẾT QUẢ THỰC THI (CÔNG THỨC EXCEL TỰ ĐỘNG)")
    ws_sum.cell(row=cur_row, column=1).font = _font(11, bold=True, color=WHITE)
    ws_sum.cell(row=cur_row, column=1).fill = _fill(NAVY)
    ws_sum.cell(row=cur_row, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_sum.row_dimensions[cur_row].height = 24
    cur_row += 1

    kpi_headers = ["Chỉ số kiểm thử", "Giá trị", "Đơn vị", "Công thức / Tiêu chuẩn đánh giá"]
    ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=2)
    ws_sum.merge_cells(start_row=cur_row, start_column=5, end_row=cur_row, end_column=6)
    ws_sum.cell(row=cur_row, column=1, value=kpi_headers[0])
    ws_sum.cell(row=cur_row, column=3, value=kpi_headers[1])
    ws_sum.cell(row=cur_row, column=4, value=kpi_headers[2])
    ws_sum.cell(row=cur_row, column=5, value=kpi_headers[3])
    _style_table_header(ws_sum, cur_row, 1, 6, TEAL)
    cur_row += 1

    total_row_idx = cur_row
    pass_row_idx = cur_row + 1
    fail_row_idx = cur_row + 2
    rate_row_idx = cur_row + 3
    avg_ms_row_idx = cur_row + 4

    kpi_specs = [
        ("Tổng số Test Case đã thực thi", f"=COUNTA({sh_ref}!B{detail_start_row}:B{detail_end_row})", "Test Case", "Tối thiểu >= 32 Test Case phủ đủ 4 phân hệ", "0", None, None),
        ("Số lượng Test Case ĐẠT (PASS)", f'=COUNTIF({sh_ref}!L{detail_start_row}:L{detail_end_row},"PASS")', "Test Case", "Mục tiêu 100% đạt yêu cầu SRS & BVA", "0", PASS_BG, PASS_FG),
        ("Số lượng Test Case KHÔNG ĐẠT (FAIL)", f'=COUNTIF({sh_ref}!L{detail_start_row}:L{detail_end_row},"FAIL")', "Test Case", "Bằng 0 sau khi tối ưu & khắc phục lỗi", "0", FAIL_BG, FAIL_FG),
        ("Tỷ lệ đạt (Pass Rate)", f"=IF(C{total_row_idx}=0,0,C{pass_row_idx}/C{total_row_idx})", "%", "Đạt chuẩn nghiệm thu G4.1 (>= 95%)", "0.0%", PASS_BG, PASS_FG),
        ("Thời gian phản hồi trung bình", f"=AVERAGE({sh_ref}!K{detail_start_row}:K{detail_end_row})", "ms", "Yêu cầu hiệu năng NFR-01 (< 2000 ms)", "0.00", None, None),
    ]

    for lbl, formula, unit, desc, num_fmt, bg, fg in kpi_specs:
        ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=2)
        ws_sum.merge_cells(start_row=cur_row, start_column=5, end_row=cur_row, end_column=6)
        c1 = ws_sum.cell(row=cur_row, column=1, value=lbl)
        c3 = ws_sum.cell(row=cur_row, column=3, value=formula)
        c4 = ws_sum.cell(row=cur_row, column=4, value=unit)
        c5 = ws_sum.cell(row=cur_row, column=5, value=desc)

        c1.font = _font(11, bold=True)
        c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        c3.font = _font(12, bold=True, color=fg or NAVY)
        c3.alignment = Alignment(horizontal="center", vertical="center")
        c3.number_format = num_fmt
        if bg:
            c3.fill = _fill(bg)
        c4.font = _font(11, color=MUTED_TEXT)
        c4.alignment = Alignment(horizontal="center", vertical="center")
        c5.font = _font(10, italic=True, color=MUTED_TEXT)
        c5.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        for col in range(1, 7):
            ws_sum.cell(row=cur_row, column=col).border = ALL_THIN_BORDER
        ws_sum.row_dimensions[cur_row].height = 24
        cur_row += 1

    cur_row += 1

    # Phần 3: Thống kê theo Loại kiểm thử
    ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=6)
    ws_sum.cell(row=cur_row, column=1, value="3. PHÂN BỔ KẾT QUẢ THEO LOẠI KIỂM THỬ")
    ws_sum.cell(row=cur_row, column=1).font = _font(11, bold=True, color=WHITE)
    ws_sum.cell(row=cur_row, column=1).fill = _fill(NAVY)
    ws_sum.cell(row=cur_row, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_sum.row_dimensions[cur_row].height = 24
    cur_row += 1

    ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=2)
    ws_sum.cell(row=cur_row, column=1, value="Loại kiểm thử")
    ws_sum.cell(row=cur_row, column=3, value="Tổng số TC")
    ws_sum.cell(row=cur_row, column=4, value="PASS")
    ws_sum.cell(row=cur_row, column=5, value="FAIL")
    ws_sum.cell(row=cur_row, column=6, value="Tỷ lệ đạt (%)")
    _style_table_header(ws_sum, cur_row, 1, 6, TEAL)
    cur_row += 1

    categories = ["Chức năng", "Kiểm thử biên BVA", "Bảo mật RBAC", "ACID & AI"]
    cat_start = cur_row
    for cat in categories:
        ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=2)
        ws_sum.cell(row=cur_row, column=1, value=cat).font = _font(11, bold=True)
        ws_sum.cell(row=cur_row, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)

        c_tot = ws_sum.cell(row=cur_row, column=3, value=f'=COUNTIF({sh_ref}!$D${detail_start_row}:$D${detail_end_row},A{cur_row})')
        c_pas = ws_sum.cell(row=cur_row, column=4, value=f'=COUNTIFS({sh_ref}!$D${detail_start_row}:$D${detail_end_row},A{cur_row},{sh_ref}!$L${detail_start_row}:$L${detail_end_row},"PASS")')
        c_fai = ws_sum.cell(row=cur_row, column=5, value=f'=COUNTIFS({sh_ref}!$D${detail_start_row}:$D${detail_end_row},A{cur_row},{sh_ref}!$L${detail_start_row}:$L${detail_end_row},"FAIL")')
        c_rat = ws_sum.cell(row=cur_row, column=6, value=f"=IF(C{cur_row}=0,0,D{cur_row}/C{cur_row})")

        for cc, fmt in [(c_tot, "0"), (c_pas, "0"), (c_fai, "0"), (c_rat, "0.0%")]:
            cc.font = _font(11)
            cc.alignment = Alignment(horizontal="center", vertical="center")
            cc.number_format = fmt
        c_pas.fill = _fill(PASS_BG)
        c_pas.font = _font(11, bold=True, color=PASS_FG)
        for col in range(1, 7):
            ws_sum.cell(row=cur_row, column=col).border = ALL_THIN_BORDER
        ws_sum.row_dimensions[cur_row].height = 23
        cur_row += 1

    cat_end = cur_row - 1
    ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=2)
    ws_sum.cell(row=cur_row, column=1, value="TỔNG CỘNG").font = _font(11, bold=True, color=NAVY)
    ws_sum.cell(row=cur_row, column=1).alignment = Alignment(horizontal="center", vertical="center")
    ws_sum.cell(row=cur_row, column=3, value=f"=SUM(C{cat_start}:C{cat_end})").number_format = "0"
    ws_sum.cell(row=cur_row, column=4, value=f"=SUM(D{cat_start}:D{cat_end})").number_format = "0"
    ws_sum.cell(row=cur_row, column=5, value=f"=SUM(E{cat_start}:E{cat_end})").number_format = "0"
    ws_sum.cell(row=cur_row, column=6, value=f"=IF(C{cur_row}=0,0,D{cur_row}/C{cur_row})").number_format = "0.0%"
    for col in range(1, 7):
        cell = ws_sum.cell(row=cur_row, column=col)
        cell.font = _font(11, bold=True, color=NAVY)
        cell.fill = _fill(SLATE_HEADER)
        if col >= 3:
            cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = ALL_THIN_BORDER
    ws_sum.row_dimensions[cur_row].height = 25
    cur_row += 2

    # Phần 4: Thống kê theo Phân hệ (Module)
    ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=6)
    ws_sum.cell(row=cur_row, column=1, value="4. PHÂN BỔ KẾT QUẢ THEO PHÂN HỆ (MODULE)")
    ws_sum.cell(row=cur_row, column=1).font = _font(11, bold=True, color=WHITE)
    ws_sum.cell(row=cur_row, column=1).fill = _fill(NAVY)
    ws_sum.cell(row=cur_row, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_sum.row_dimensions[cur_row].height = 24
    cur_row += 1

    ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=2)
    ws_sum.cell(row=cur_row, column=1, value="Phân hệ chức năng (Module)")
    ws_sum.cell(row=cur_row, column=3, value="Tổng số TC")
    ws_sum.cell(row=cur_row, column=4, value="PASS")
    ws_sum.cell(row=cur_row, column=5, value="FAIL")
    ws_sum.cell(row=cur_row, column=6, value="Tỷ lệ đạt (%)")
    _style_table_header(ws_sum, cur_row, 1, 6, TEAL)
    cur_row += 1

    unique_modules: List[str] = []
    for r in results:
        if r["module"] not in unique_modules:
            unique_modules.append(r["module"])

    mod_start = cur_row
    for mod in unique_modules:
        ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=2)
        ws_sum.cell(row=cur_row, column=1, value=mod).font = _font(11)
        ws_sum.cell(row=cur_row, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)

        c_tot = ws_sum.cell(row=cur_row, column=3, value=f'=COUNTIF({sh_ref}!$C${detail_start_row}:$C${detail_end_row},A{cur_row})')
        c_pas = ws_sum.cell(row=cur_row, column=4, value=f'=COUNTIFS({sh_ref}!$C${detail_start_row}:$C${detail_end_row},A{cur_row},{sh_ref}!$L${detail_start_row}:$L${detail_end_row},"PASS")')
        c_fai = ws_sum.cell(row=cur_row, column=5, value=f'=COUNTIFS({sh_ref}!$C${detail_start_row}:$C${detail_end_row},A{cur_row},{sh_ref}!$L${detail_start_row}:$L${detail_end_row},"FAIL")')
        c_rat = ws_sum.cell(row=cur_row, column=6, value=f"=IF(C{cur_row}=0,0,D{cur_row}/C{cur_row})")

        for cc, fmt in [(c_tot, "0"), (c_pas, "0"), (c_fai, "0"), (c_rat, "0.0%")]:
            cc.font = _font(11)
            cc.alignment = Alignment(horizontal="center", vertical="center")
            cc.number_format = fmt
        c_pas.fill = _fill(PASS_BG)
        c_pas.font = _font(11, bold=True, color=PASS_FG)
        for col in range(1, 7):
            ws_sum.cell(row=cur_row, column=col).border = ALL_THIN_BORDER
        ws_sum.row_dimensions[cur_row].height = 23
        cur_row += 1

    mod_end = cur_row - 1
    ws_sum.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=2)
    ws_sum.cell(row=cur_row, column=1, value="TỔNG CỘNG").font = _font(11, bold=True, color=NAVY)
    ws_sum.cell(row=cur_row, column=1).alignment = Alignment(horizontal="center", vertical="center")
    ws_sum.cell(row=cur_row, column=3, value=f"=SUM(C{mod_start}:C{mod_end})").number_format = "0"
    ws_sum.cell(row=cur_row, column=4, value=f"=SUM(D{mod_start}:D{mod_end})").number_format = "0"
    ws_sum.cell(row=cur_row, column=5, value=f"=SUM(E{mod_start}:E{mod_end})").number_format = "0"
    ws_sum.cell(row=cur_row, column=6, value=f"=IF(C{cur_row}=0,0,D{cur_row}/C{cur_row})").number_format = "0.0%"
    for col in range(1, 7):
        cell = ws_sum.cell(row=cur_row, column=col)
        cell.font = _font(11, bold=True, color=NAVY)
        cell.fill = _fill(SLATE_HEADER)
        if col >= 3:
            cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = ALL_THIN_BORDER
    ws_sum.row_dimensions[cur_row].height = 25

    sum_col_widths = [18, 26, 16, 14, 18, 22]
    for idx, w in enumerate(sum_col_widths, start=1):
        ws_sum.column_dimensions[get_column_letter(idx)].width = w

    ws_sum.page_setup.orientation = ws_sum.ORIENTATION_PORTRAIT
    ws_sum.page_setup.paperSize = ws_sum.PAPERSIZE_A4
    ws_sum.sheet_properties.pageSetUpPr.fitToPage = True
    ws_sum.page_setup.fitToWidth = 1
    ws_sum.page_setup.fitToHeight = 0

    # =========================================================================
    # SHEET 2: Bang_TestCase_ChiTiet
    # =========================================================================
    ws_det = wb.create_sheet(title=sh_ref)
    ws_det.views.sheetView[0].showGridLines = True

    ws_det.merge_cells("A1:M1")
    ws_det["A1"] = "BẢNG KỊCH BẢN & KẾT QUẢ KIỂM THỬ CHI TIẾT — DỰ ÁN STEM-EduAI (ĐỀ TÀI 125 — MỐC G4.1)"
    ws_det["A1"].font = _font(13, bold=True, color=WHITE)
    ws_det["A1"].fill = _fill(NAVY)
    ws_det["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws_det.row_dimensions[1].height = 28

    ws_det.merge_cells("A2:M2")
    ws_det["A2"] = (
        f"Sinh viên: Nguyễn Huy Hoàng | MSSV: 234948 | Lớp: DH23TIN05 | "
        f"Khoa CNTT, ĐH Nam Cần Thơ | Thời điểm chạy: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    )
    ws_det["A2"].font = _font(10, italic=True, color=WHITE)
    ws_det["A2"].fill = _fill(TEAL)
    ws_det["A2"].alignment = Alignment(horizontal="center", vertical="center")
    ws_det.row_dimensions[2].height = 22

    ws_det.row_dimensions[3].height = 8

    headers = [
        "STT",
        "Mã TC",
        "Phân hệ (Module)",
        "Loại kiểm thử",
        "Tên kịch bản Test Case",
        "Tiền điều kiện",
        "Dữ liệu đầu vào (Input)",
        "Các bước thực hiện",
        "Kết quả mong đợi (Expected)",
        "Kết quả thực tế (Actual)",
        "Thời gian (ms)",
        "Trạng thái",
        "Ghi chú",
    ]
    col_widths = [6, 9, 25, 17, 32, 26, 28, 30, 32, 34, 13, 12, 24]

    for idx, (h_text, w) in enumerate(zip(headers, col_widths), start=1):
        ws_det.cell(row=4, column=idx, value=h_text)
        ws_det.column_dimensions[get_column_letter(idx)].width = w
    _style_table_header(ws_det, 4, 1, 13, NAVY)
    ws_det.row_dimensions[4].height = 30

    for i, r in enumerate(results):
        row_idx = detail_start_row + i
        row_vals = [
            r["stt"],
            r["tc_id"],
            r["module"],
            r["category"],
            r["title"],
            r["precondition"],
            r["input_data"],
            r["steps"],
            r["expected"],
            r["actual"],
            r["duration_ms"],
            r["status"],
            r["note"],
        ]
        bg_row = ZEBRA_LIGHT if i % 2 == 1 else WHITE
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws_det.cell(row=row_idx, column=c_idx, value=val)
            cell.border = ALL_THIN_BORDER
            cell.fill = _fill(bg_row)

            if c_idx in (1, 2, 4, 12):
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            elif c_idx == 11:
                cell.alignment = Alignment(horizontal="right", vertical="center")
                cell.number_format = "0.00"
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

            if c_idx == 2:
                cell.font = _font(10, bold=True, color=NAVY)
            elif c_idx == 12:
                if val == "PASS":
                    cell.fill = _fill(PASS_BG)
                    cell.font = _font(10, bold=True, color=PASS_FG)
                else:
                    cell.fill = _fill(FAIL_BG)
                    cell.font = _font(10, bold=True, color=FAIL_FG)
            else:
                cell.font = _font(10, color=DARK_TEXT)

        ws_det.row_dimensions[row_idx].height = _estimate_row_height(row_vals, col_widths, font_size=10, min_height=26.0)

    # Dòng tổng kết cuối bảng
    footer_row = detail_end_row + 1
    ws_det.merge_cells(start_row=footer_row, start_column=1, end_row=footer_row, end_column=10)
    ws_det.cell(row=footer_row, column=1, value="TỔNG KẾT THỰC THI KIỂM THỬ TỰ ĐỘNG G4.1").alignment = Alignment(
        horizontal="right", vertical="center"
    )
    ws_det.cell(row=footer_row, column=11, value=f"=SUM(K{detail_start_row}:K{detail_end_row})").number_format = "0.00"
    ws_det.cell(row=footer_row, column=11).alignment = Alignment(horizontal="right", vertical="center")
    ws_det.cell(
        row=footer_row,
        column=12,
        value=f'=COUNTIF(L{detail_start_row}:L{detail_end_row},"PASS")&"/"&COUNTA(B{detail_start_row}:B{detail_end_row})',
    ).alignment = Alignment(horizontal="center", vertical="center")
    ws_det.cell(
        row=footer_row,
        column=13,
        value=f'=TEXT(COUNTIF(L{detail_start_row}:L{detail_end_row},"PASS")/COUNTA(B{detail_start_row}:B{detail_end_row}),"0.0%")&" ĐẠT"',
    ).alignment = Alignment(horizontal="center", vertical="center")

    for col in range(1, 14):
        c = ws_det.cell(row=footer_row, column=col)
        c.font = _font(10, bold=True, color=NAVY)
        c.fill = _fill(SLATE_HEADER)
        c.border = ALL_THIN_BORDER
    ws_det.row_dimensions[footer_row].height = 26

    # Freeze Panes & AutoFilter
    ws_det.freeze_panes = "A5"
    ws_det.auto_filter.ref = f"A4:M{detail_end_row}"

    # Cấu hình in khổ A4 ngang (Landscape)
    ws_det.page_setup.orientation = ws_det.ORIENTATION_LANDSCAPE
    ws_det.page_setup.paperSize = ws_det.PAPERSIZE_A4
    ws_det.sheet_properties.pageSetUpPr.fitToPage = True
    ws_det.page_setup.fitToWidth = 1
    ws_det.page_setup.fitToHeight = 0

    wb.save(output_path)
    return output_path


def main() -> int:
    results = run_all_test_cases()
    pass_cnt = sum(1 for r in results if r["status"] == "PASS")
    fail_cnt = len(results) - pass_cnt
    out = build_excel_report(results, OUTPUT_XLSX)

    print(f"=== G4.1 TEST EXECUTION REPORT ===")
    print(f"Total : {len(results)}")
    print(f"PASS  : {pass_cnt}")
    print(f"FAIL  : {fail_cnt}")
    print(f"Excel : {out}")
    if fail_cnt > 0:
        print("\nFailed Test Cases:")
        for r in results:
            if r["status"] != "PASS":
                print(f"  - [{r['tc_id']}] {r['title']} -> {r['actual']}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
