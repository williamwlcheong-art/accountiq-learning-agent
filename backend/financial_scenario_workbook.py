"""Create a formula-linked Excel copy of the editable financial scenario.

The application model remains authoritative. This export uses the same annual
timing, tax, debt and balance-sheet conventions and contains no client files.
"""
from __future__ import annotations

from io import BytesIO
import re

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.properties import CalcProperties

from financial_scenario import build_financial_cash_flow_scenario
from financial_scenario_report import normalise_financial_scenario_payload

AMOUNT = '#,##0;(#,##0);"–"'
CASH_AMOUNT = '#,##0.00;(#,##0.00);"–"'
PERCENT = '0.0%;(0.0%);0.0%'
RATIO = '0.00"x";(0.00"x");"–"'
NAVY = "173953"
BLUE = "0000CC"
GREEN = "008000"


def _text_cell(sheet, address, value):
    # Period labels and currency are user supplied. Always write literal text.
    if value is not None:
        cell = sheet[address]
        cell.value = str(value)
        cell.data_type = "s"


def _format_sheet(sheet, title):
    sheet.sheet_view.showGridLines = False
    sheet.column_dimensions["A"].width = 3
    sheet.column_dimensions["B"].width = 43
    for column in "CDEF":
        sheet.column_dimensions[column].width = 29
    sheet["B2"] = title
    sheet["B2"].font = Font(name="Calibri", size=15, bold=True, color=NAVY)
    for row in sheet.iter_rows(min_row=5, max_row=73, min_col=2, max_col=6):
        for cell in row:
            cell.font = Font(name="Calibri", size=11, color="222222")
            cell.alignment = Alignment(vertical="center")
            cell.number_format = AMOUNT
    sheet.freeze_panes = "D7"
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0


def _band(sheet, row, label):
    sheet.cell(row, 2, label)
    for cell in sheet[row][1:6]:
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")


def _input(sheet, address, value, fmt=AMOUNT):
    cell = sheet[address]
    if value is not None:
        cell.value = value
    cell.number_format = fmt
    cell.font = Font(name="Calibri", size=11, color=BLUE)
    cell.fill = PatternFill("solid", fgColor="FFF2CC")


def _number_validation(sheet, addresses, low, high):
    validation = DataValidation(type="decimal", operator="between", formula1=str(low), formula2=str(high))
    validation.error = "Enter a number within the stated range."
    validation.errorTitle = "Invalid assumption"
    validation.showErrorMessage = True
    validation.allow_blank = False
    sheet.add_data_validation(validation)
    for address in addresses:
        validation.add(address)


def _add_case_comparison(workbook, inputs, forecast, periods):
    """Keep both cases live even when the Forecast selector changes."""
    comparison = workbook.create_sheet("Case comparison")
    comparison.sheet_view.showGridLines = False
    comparison.column_dimensions["A"].width = 3
    comparison.column_dimensions["B"].width = 45
    for col in "CDEFGH":
        comparison.column_dimensions[col].width = 23
    comparison["B2"] = "Base and downside comparison"
    comparison["B2"].font = Font(name="Calibri", size=15, bold=True, color=NAVY)
    comparison["B3"] = "Reporting currency"
    comparison["C3"] = "=Inputs!C6"
    comparison["B4"] = "Edit the yellow cells on Inputs to update both cases."
    comparison["B5"] = "Each case uses its own input and balance-sheet checks."
    comparison.freeze_panes = "C9"

    # Reuse the forecast formulas, with independent case selection and input
    # validation. The visible Forecast sheet keeps its existing case selector.
    input_status = inputs["C45"].value
    for case, status_row in (("Base", 55), ("Downside", 56)):
        inputs[f"B{status_row}"] = f"{case} comparison input status"
        inputs[f"C{status_row}"] = re.sub(r"\bC5\b", f'"{case}"', input_status)
        calculation = workbook.copy_worksheet(forecast)
        calculation.title = f"{case} calculation"
        for row in calculation:
            for cell in row:
                if cell.data_type != "f":
                    continue
                formula = cell.value.replace("Inputs!$C$5", f'"{case}"')
                formula = formula.replace("Inputs!$C$45", f"Inputs!$C${status_row}")
                formula = formula.replace("Inputs!C45", f"Inputs!C{status_row}")
                cell.value = formula
        calculation["C3"] = case
        calculation.sheet_state = "hidden"

    comparison["B7"] = "Input status"
    comparison["B8"] = "Balance-sheet status"
    comparison["C7"] = "=Inputs!C55"
    comparison["D7"] = "=Inputs!C56"
    comparison["C8"] = "='Base calculation'!C61"
    comparison["D8"] = "='Downside calculation'!C61"
    comparison.row_dimensions[8].height = 44
    for address in ("C8", "D8"):
        comparison[address].alignment = Alignment(vertical="center", wrap_text=True)
    comparison["C6"] = "Base"
    comparison["D6"] = "Downside"
    for index, period in enumerate(periods):
        for offset, case in enumerate(("Base", "Downside")):
            col = get_column_letter(3 + index * 2 + offset)
            comparison[f"{col}10"] = f"{period} · {case}"
            comparison[f"{col}10"].font = Font(name="Calibri", bold=True, color=NAVY)
            comparison[f"{col}10"].alignment = Alignment(vertical="center", wrap_text=True)
            source_col = get_column_letter(4 + index)
            for row, source_row in ((12, 22), (13, 23), (15, 40), (16, 41), (17, 42),
                                    (18, 45), (19, 75), (21, 29), (22, 76), (23, 78),
                                    (24, 77), (25, 48), (27, 56), (28, 57), (29, 58), (30, 59)):
                reference = f"'{case} calculation'!{source_col}{source_row}"
                cell = comparison[f"{col}{row}"]
                cell.value = f'=IF({reference}="","",{reference})'
                cell.number_format = RATIO if row in (23, 24, 25) else CASH_AMOUNT if row in (18, 19) else AMOUNT
                cell.font = Font(name="Calibri", size=11, color=GREEN)
    for row, label in {
        12: "Revenue", 13: "EBITDA", 15: "Operating cash flow", 16: "Investing cash flow",
        17: "Financing cash flow", 18: "Closing cash position", 19: "Year-end cash shortfall",
        21: "Closing interest-bearing debt", 22: "Net debt / (net cash)",
        23: "Gross debt / EBITDA", 24: "Net debt / EBITDA", 25: "Cash available / debt service",
        27: "Total assets", 28: "Total liabilities", 29: "Balance difference", 30: "Balance tolerance",
        32: "A blank balance-sheet figure requires review of the case status.",
        33: "Net debt is withheld after an unfunded year-end cash shortfall.",
        34: "Debt service covers modelled interest and principal only.",
        35: "Year-end cash does not capture intra-year funding needs.",
    }.items():
        comparison.cell(row, 2, label)
    _band(comparison, 37, "Closing cash difference · downside less base")
    comparison["B39"] = "Cash movement by period"
    for row, label in {
        40: "Opening cash difference", 41: "Operating cash-flow difference",
        42: "Investing cash-flow difference", 43: "Financing cash-flow difference",
        44: "Displayed rounding difference", 45: "Closing cash difference",
    }.items():
        comparison.cell(row, 2, label)
    for index, period in enumerate(periods):
        output = get_column_letter(3 + index)
        source = get_column_letter(4 + index)
        _text_cell(comparison, f"{output}39", period)
        comparison[f"{output}39"].alignment = Alignment(wrap_text=True, vertical="center")
        base = [f"'Base calculation'!{source}{row}" for row in (44, 40, 41, 42, 45)]
        down = [f"'Downside calculation'!{source}{row}" for row in (44, 40, 41, 42, 45)]
        checks = [
            'Inputs!$C$55="Ready"', 'Inputs!$C$56="Ready"',
            f"COUNT({','.join(base + down)})=10",
            f"ABS({base[4]}-SUM({','.join(base[:4])}))<=0.03",
            f"ABS({down[4]}-SUM({','.join(down[:4])}))<=0.03",
        ]
        gate = ",".join(checks)
        for row, left, right in zip((40, 41, 42, 43, 45), base, down):
            comparison[f"{output}{row}"] = f'=IFERROR(IF(AND({gate}),ROUND({right},2)-ROUND({left},2),""),"")'
            comparison[f"{output}{row}"].number_format = CASH_AMOUNT
        comparison[f"{output}44"] = (
            f'=IF(COUNT({output}40:{output}43,{output}45)<>5,"",'
            f'{output}45-SUM({output}40:{output}43))'
        )
        comparison[f"{output}44"].number_format = CASH_AMOUNT
    comparison["B47"] = "Blank differences require matching, reconciled cash roll-forwards."
    comparison["B48"] = "Opening cash includes differences carried from earlier years."
    comparison.row_dimensions[39].height = 32
    comparison.sheet_properties.pageSetUpPr.fitToPage = True
    comparison.row_dimensions[10].height = 32
    comparison.conditional_formatting.add("C19:H19", FormulaRule(
        formula=["AND(ISNUMBER(C19),C19>0)"], fill=PatternFill("solid", fgColor="FCE8E6")))
    comparison.conditional_formatting.add("C29:H29", FormulaRule(
        formula=["AND(ISNUMBER(C29),ABS(C29)>0.005)"], fill=PatternFill("solid", fgColor="FFF2CC")))
    comparison.page_setup.orientation = "landscape"
    comparison.page_setup.fitToWidth = 1
    comparison.page_setup.fitToHeight = 2
    comparison.print_area = "B2:H48"


def _add_monthly_cash_timing(workbook, schedule, projections, financing_schedule=None):
    """Link editable monthly allocations to the selected annual forecast case."""
    sheet = workbook.create_sheet("Monthly cash timing")
    sheet.sheet_view.showGridLines = False
    sheet.column_dimensions["A"].width = 3
    sheet.column_dimensions["B"].width = 32
    for column in "CDEFGHIJK":
        sheet.column_dimensions[column].width = 19
    sheet["B2"] = "Illustrative monthly cash timing"
    sheet["B2"].font = Font(name="Calibri", size=15, bold=True, color=NAVY)
    sheet["B3"] = "Edit yellow allocation cells. Each activity must total 100% per year."
    sheet.freeze_panes = "C8"
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    for index, (entry, projection, annual_col) in enumerate(zip(schedule, projections, "DEF")):
        period = projection["period_label"]
        labels = projection.get("cash_timing_month_labels")
        header = 7 + index * 16
        first, last = header + 1, header + 12
        total = last + 1
        status = header - 2
        sheet.cell(status, 2, period)
        financing_ready = f",'Monthly financing timing'!N{status}=\"Ready\"" if financing_schedule is not None else ""
        sheet.cell(status, 11, (
            f'=IF(AND(Forecast!$E$3="Ready"{financing_ready},COUNT(C{first}:E{last})=36,'
            f'MIN(C{first}:E{last})>=0,MAX(C{first}:E{last})<=1,'
            f'SUMPRODUCT(--(ABS(C{first}:E{last}*10000-ROUND(C{first}:E{last}*10000,0))>0.0000001))=0,'
            f'ABS(C{total}-1)<0.0000001,'
            f'ABS(D{total}-1)<0.0000001,ABS(E{total}-1)<0.0000001,'
            f'ABS(ROUND(Forecast!{annual_col}45,2)-ROUND(Forecast!{annual_col}44,2)'
            f'-ROUND(Forecast!{annual_col}40,2)-ROUND(Forecast!{annual_col}41,2)'
            f'-ROUND(Forecast!{annual_col}42,2))<0.020001),"Ready","Check inputs")'
        ))
        sheet.cell(status, 2).font = Font(name="Calibri", bold=True, color=NAVY)
        for col, label in enumerate(("Month", "Operating %", "Investing %", "Financing %",
                                      "Opening cash", "Operating", "Investing", "Financing",
                                      "Rounding", "Closing cash"), 2):
            cell = sheet.cell(header, col, label)
            cell.fill = PatternFill("solid", fgColor=NAVY)
            cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        if financing_schedule is not None:
            sheet.cell(header, 5, "Financing % (unused)")
        for month in range(12):
            row = first + month
            sheet.cell(row, 2, f"Month {month + 1} · {labels[month]}" if labels else month + 1)
            for col, key in zip("CDE", ("operations", "investing", "financing")):
                if col == "E" and financing_schedule is not None:
                    sheet[f"{col}{row}"] = entry[key][month] / 10000
                    sheet[f"{col}{row}"].number_format = "0.00%"
                else:
                    _input(sheet, f"{col}{row}", entry[key][month] / 10000, '0.00%')
            opening = f'ROUND(Forecast!{annual_col}44,2)' if month == 0 else f'K{row - 1}'
            formulas = {"F": opening}
            for weight_col, output_col, annual_row in zip("CDE", "GHI", (40, 41, 42)):
                if output_col == "I" and financing_schedule is not None:
                    formulas[output_col] = f"'Monthly financing timing'!M{row}"
                    continue
                cumulative = f'SUM({weight_col}${first}:{weight_col}{row})'
                # Use differences of rounded cumulative amounts to preserve cents.
                prior = f'SUM({weight_col}${first}:{weight_col}{row - 1})' if month else "0"
                formulas[output_col] = (f'ROUND(ROUND(Forecast!{annual_col}{annual_row},2)*{cumulative},2)'
                                        f'-ROUND(ROUND(Forecast!{annual_col}{annual_row},2)*{prior},2)')
            formulas["J"] = (f'ROUND(Forecast!{annual_col}45,2)-ROUND(Forecast!{annual_col}44,2)'
                               f'-ROUND(Forecast!{annual_col}40,2)-ROUND(Forecast!{annual_col}41,2)'
                               f'-ROUND(Forecast!{annual_col}42,2)') if month == 11 else "0"
            if month == 11 and financing_schedule is not None:
                formulas["J"] += (f"+ROUND(Forecast!{annual_col}42,2)"
                                  f"-SUM('Monthly financing timing'!H{total}:L{total})")
            formulas["K"] = f'SUM(F{row}:J{row})'
            for col, formula in formulas.items():
                sheet[f"{col}{row}"] = f'=IF($K${status}<>"Ready","",{formula})'
                sheet[f"{col}{row}"].number_format = CASH_AMOUNT
        sheet.cell(total, 2, "Annual total")
        for col in "CDE":
            sheet[f"{col}{total}"] = f'=SUM({col}{first}:{col}{last})'
            sheet[f"{col}{total}"].number_format = '0.00%'
        for col in "GHIJ":
            sheet[f"{col}{total}"] = f'=IF($K${status}<>"Ready","",SUM({col}{first}:{col}{last}))'
            sheet[f"{col}{total}"].number_format = CASH_AMOUNT
        sheet[f"K{total}"] = f'=IF($K${status}<>"Ready","",K{last})'
        sheet[f"K{total}"].number_format = CASH_AMOUNT
        _number_validation(sheet, [f"C{first}:E{last}"], 0, 1)
    sheet["B56"] = "Allocations are shared by base and downside. The Forecast case selector controls both."
    sheet["B57"] = "Monthly timing does not recalculate interest, borrowing or the balance sheet."
    sheet["B58"] = ("Financing is allocated by component. Operating and investing flows remain net."
                    if financing_schedule is not None else
                    "Net financing may conceal offsetting borrowing and repayments across months.")
    sheet["B60"] = "Cash needed to avoid month-end shortfalls"
    sheet["B60"].font = Font(name="Calibri", bold=True, color=NAVY)
    sheet["B61"] = "Forecast period"
    sheet["C61"] = "Lowest month-end cash"
    sheet["D61"] = "Cash needed"
    for index in range(3):
        row = 62 + index
        first, last, status = 8 + index * 16, 19 + index * 16, 5 + index * 16
        sheet[f"B{row}"] = f"=B{status}"
        sheet[f"C{row}"] = f'=IF(K{status}<>"Ready","",MIN(K{first}:K{last}))'
        sheet[f"D{row}"] = f'=IF(K{status}<>"Ready","",MAX(0,-C{row}))'
        for col in "CD":
            sheet[f"{col}{row}"].number_format = CASH_AMOUNT
    sheet["B66"] = "Cash needed lifts the lowest month-end balance to zero if available throughout the year."
    sheet["B67"] = "Excludes financing costs and within-month needs. Do not sum years."
    sheet["B69"] = "Three-year funding summary"
    sheet["B69"].font = Font(name="Calibri", bold=True, color=NAVY)
    sheet["B70"] = "Lowest month-end cash"
    sheet["C70"] = "Forecast period"
    sheet["D70"] = "Cash needed"
    sheet["B71"] = '=IF(COUNT(C62:C64)=3,MIN(C62:C64),"")'
    sheet["C71"] = '=IF(COUNT(C62:C64)=3,INDEX(B62:B64,MATCH(B71,C62:C64,0)),"")'
    sheet["D71"] = '=IF(COUNT(D62:D64)=3,MAX(D62:D64),"")'
    sheet["B73"] = "Cash needed assumes funding is available throughout the forecast."
    for cell in ("B71", "D71"):
        sheet[cell].number_format = CASH_AMOUNT
    if financing_schedule is not None:
        _add_monthly_financing_timing(workbook, financing_schedule)


def _add_monthly_financing_timing(workbook, schedule):
    from monthly_cash_timing import FINANCING_COMPONENTS

    sheet = workbook.create_sheet("Monthly financing timing")
    sheet.freeze_panes = "C8"
    sheet.sheet_view.showGridLines = False
    sheet["B2"] = "Monthly financing components"
    sheet["B3"] = "Edit each component's monthly percentages. Each column must total 100%."
    sheet.column_dimensions["B"].width = 26
    for column in "CDEFGHIJKLMN":
        sheet.column_dimensions[column].width = 19
    labels = ("Borrowing", "Owner capital", "Interest", "Principal", "Distributions")
    # Owner flows in rows 53 and 54 are withheld when the balance sheet
    # is unavailable. Rows 17 and 19 drive the cash-flow forecast directly.
    annual_rows = (27, 17, 30, 28, 19)
    for index, entry in enumerate(schedule):
        header, first, last, total = 7 + index * 16, 8 + index * 16, 19 + index * 16, 20 + index * 16
        annual_col = "DEF"[index]
        status = header - 2
        sheet.cell(status, 2, f"Forecast year {index + 1}")
        checks = ",".join(f"ABS(SUM({col}{first}:{col}{last})-1)<0.0000001" for col in "CDEFG")
        sheet.cell(status, 14, (
            f'=IF(AND(COUNT(C{first}:G{last})=60,MIN(C{first}:G{last})>=0,MAX(C{first}:G{last})<=1,'
            f'SUMPRODUCT(--(ABS(C{first}:G{last}*10000-ROUND(C{first}:G{last}*10000,0))>0.0000001))=0,'
            f'{checks}),"Ready","Check inputs")'
        ))
        for col, label in enumerate(("Month", *[f"{label} %" for label in labels], *labels, "Net financing"), 2):
            sheet.cell(header, col, label)
        for month in range(12):
            row = first + month
            sheet.cell(row, 2, f"Month {month + 1}")
            for key, col, output, annual_row, sign in zip(FINANCING_COMPONENTS, "CDEFG", "HIJKL", annual_rows, (1, 1, -1, -1, -1)):
                _input(sheet, f"{col}{row}", entry[key][month] / 10000, "0.00%")
                cumulative = f"SUM({col}${first}:{col}{row})"
                prior = f"SUM({col}${first}:{col}{row - 1})" if month else "0"
                sheet[f"{output}{row}"] = (
                    f'=IF($N${status}<>"Ready","",{sign}*(ROUND(ROUND(Forecast!{annual_col}{annual_row},2)*{cumulative},2)'
                    f'-ROUND(ROUND(Forecast!{annual_col}{annual_row},2)*{prior},2)))'
                )
                sheet[f"{output}{row}"].number_format = CASH_AMOUNT
            sheet[f"M{row}"] = f'=IF($N${status}<>"Ready","",SUM(H{row}:L{row}))'
            sheet[f"M{row}"].number_format = CASH_AMOUNT
        sheet.cell(total, 2, "Annual total")
        for col in "CDEFGHIJKLM":
            sheet[f"{col}{total}"] = f"=SUM({col}{first}:{col}{last})"
            sheet[f"{col}{total}"].number_format = "0.00%" if col in "CDEFG" else CASH_AMOUNT
        _number_validation(sheet, [f"C{first}:G{last}"], 0, 1)


def _add_cash_reserve(workbook, reserve, monthly):
    sheet = workbook.create_sheet("Cash reserve")
    sheet.sheet_view.showGridLines = False
    sheet.column_dimensions["A"].width = 3
    sheet.column_dimensions["B"].width = 34
    for col in "CDEFGH":
        sheet.column_dimensions[col].width = 24
    sheet["B2"] = "Operating cash reserve"
    sheet["B2"].font = Font(name="Calibri", size=15, bold=True, color=NAVY)
    sheet["B3"] = "Uses the case selected on Forecast. No funding is added."
    sheet["B5"] = "Minimum cash target"
    _input(sheet, "C5", reserve, CASH_AMOUNT)
    _number_validation(sheet, ["C5"], 0, 1e15)
    for col, label in zip("BCDEFGH", ("Forecast", "Closing cash", "Year-end headroom", "Year-end gap", "Lowest month-end headroom", "First month below target", "Peak month-end gap")):
        sheet[f"{col}7"] = label
        sheet[f"{col}7"].font = Font(name="Calibri", bold=True, color=NAVY)
        sheet[f"{col}7"].alignment = Alignment(wrap_text=True)
    for index, col in enumerate("DEF"):
        row = index + 8
        sheet[f"B{row}"] = f"=Forecast!{col}6"
        # Reserve decisions use the same cent precision as the displayed
        # application projections, even when the underlying forecast is fractional.
        sheet[f"C{row}"] = f'=IF(OR(Forecast!$E$3<>"Ready",NOT(ISNUMBER($C$5)),$C$5<0),"",ROUND(Forecast!{col}45,2))'
        sheet[f"D{row}"] = f'=IF(C{row}="","",C{row}-ROUND($C$5,2))'
        sheet[f"E{row}"] = f'=IF(D{row}="","",MAX(0,-D{row}))'
        if monthly:
            status = 5 + index * 16
            first, last = status + 3, status + 14
            sheet[f"F{row}"] = (f'=IF(OR(D{row}="",\'Monthly cash timing\'!K{status}<>"Ready"),"",'
                                 f'MIN(\'Monthly cash timing\'!K{first}:K{last})-ROUND($C$5,2))')
            first_breach = '"None"'
            for month in range(12, 0, -1):
                first_breach = (f"IF('Monthly cash timing'!K{first + month - 1}<ROUND($C$5,2),"
                                f'{month},{first_breach})')
            sheet[f"G{row}"] = f'=IF(F{row}="","",{first_breach})'
            sheet[f"H{row}"] = f'=IF(F{row}="","",MAX(0,-F{row}))'
        for letter in "CDEFH":
            sheet[f"{letter}{row}"].number_format = CASH_AMOUNT
    sheet["B13"] = "Negative headroom means cash is below the target."
    sheet["B14"] = "Monthly figures require a ready monthly timing schedule."
    sheet["B15"] = "Cash targets and month-end cash are rounded to cents."
    sheet["B17"] = "Reserve breach summary"
    sheet["B17"].font = Font(name="Calibri", size=15, bold=True, color=NAVY)
    for row, label in enumerate(("First year-end below target", "First month-end below target",
                                 "Largest year-end gap", "Largest month-end gap"), 18):
        sheet[f"B{row}"] = label
    sheet["C18"] = ('=IF(COUNT(D8:D10)<>3,"Unavailable",'
                    'IF(D8<0,B8,IF(D9<0,B9,IF(D10<0,B10,"None"))))')
    if monthly:
        sheet["C19"] = ('=IF(COUNT(F8:F10)<>3,"Unavailable",'
                        'IF(ISNUMBER(G8),B8&" · month "&G8,IF(ISNUMBER(G9),B9&" · month "&G9,'
                        'IF(ISNUMBER(G10),B10&" · month "&G10,"None"))))')
        sheet["C21"] = '=IF(COUNT(H8:H10)<>3,"Unavailable",MAX(H8:H10))'
    else:
        sheet["C19"] = "Monthly timing unavailable"
        sheet["C21"] = "Monthly timing unavailable"
    sheet["C20"] = '=IF(COUNT(E8:E10)<>3,"Unavailable",MAX(E8:E10))'
    for address in ("C20", "C21"):
        sheet[address].number_format = CASH_AMOUNT
    sheet["B23"] = "Largest gaps are not added across years. Monthly gaps use month-end balances."


def build_financial_scenario_workbook(payload: object) -> bytes:
    clean = normalise_financial_scenario_payload(payload)
    base, assumptions = clean["base"], clean["assumptions"]
    projections = build_financial_cash_flow_scenario(clean)["projections"]
    periods = [row["period_label"] for row in projections]
    workbook = Workbook()
    inputs = workbook.active
    inputs.title = "Inputs"
    forecast = workbook.create_sheet("Forecast")
    _format_sheet(inputs, "AccountIQ scenario inputs")
    _format_sheet(forecast, "Three-year financial forecast")
    workbook.calculation = CalcProperties(calcMode="auto", fullCalcOnLoad=True, forceFullCalc=True)
    workbook.properties.title = "AccountIQ financial scenario"
    workbook.properties.description = "Illustrative annual income, cash flow and selected balance sheet"

    _band(inputs, 5, "Case selected")
    _input(inputs, "C5", "Base", "General")
    downside = clean.get("downside_sensitivity")
    case_validation = DataValidation(type="list", formula1='"Base,Downside"' if downside else '"Base"')
    case_validation.showErrorMessage = True
    inputs.add_data_validation(case_validation)
    case_validation.add(inputs["C5"])
    _text_cell(inputs, "B6", "Reporting currency")
    _text_cell(inputs, "C6", base.get("currency") or "Not identified")
    _text_cell(inputs, "B7", "P&L source period")
    _text_cell(inputs, "C7", base.get("pnl_period") or "Not stated")
    _text_cell(inputs, "B8", "Opening balance-sheet date")
    _text_cell(inputs, "C8", base.get("balance_sheet_period") or "Not stated")
    _band(inputs, 9, "Opening figures, in whole currency units")
    base_fields = [
        ("revenue", "Annual revenue"), ("ebitda", "Annual EBITDA"), ("cash", "Cash and bank"),
        ("debt", "Interest-bearing debt"), ("operating_working_capital", "Operating working capital"),
        ("total_assets", "Total assets"), ("total_liabilities", "Total liabilities"),
        ("equity", "Equity"), ("fixed_assets", "Net fixed assets"),
        ("operating_current_assets", "Operating current assets excluding cash"),
        ("operating_current_liabilities", "Operating current liabilities"),
    ]
    for row, (key, label) in enumerate(base_fields, 10):
        inputs.cell(row, 2, label)
        value = base.get(key)
        _input(inputs, f"C{row}", float(value) if value is not None else None)
    inputs["C12"].number_format = CASH_AMOUNT
    _band(inputs, 22, "Annual assumptions")
    for col, period in zip("CDE", periods):
        inputs[f"{col}23"] = period
        inputs[f"{col}23"].font = Font(name="Calibri", bold=True, color=NAVY)
    driver_labels = {
        25: "Revenue growth", 26: "EBITDA margin", 27: "Capital expenditure / revenue",
        28: "Depreciation / revenue", 29: "Cash tax rate", 30: "Interest rate",
        31: "Operating working capital / revenue", 32: "Operating current assets / revenue",
        33: "Operating current liabilities / revenue", 34: "New borrowing",
        35: "Owner capital contributions", 36: "Requested principal repayment", 37: "Owner distributions",
    }
    for row, label in driver_labels.items():
        inputs.cell(row, 2, label)
    operating = clean.get("operating_schedule") or [assumptions] * 3
    rates = clean.get("tax_interest_schedule") or [assumptions] * 3
    depreciation = clean.get("depreciation_schedule") or [assumptions] * 3
    funding = clean.get("funding_schedule") or [{"new_borrowing": assumptions.get("annual_new_borrowing", 0),
                                                "owner_capital_contributions": assumptions.get("annual_owner_capital_contributions", 0)}] * 3
    repayments = clean.get("repayment_schedule") or [{"principal_repayment": assumptions.get("annual_principal_repayment", 0),
                                                      "owner_distributions": assumptions.get("annual_owner_distributions", 0)}] * 3
    wc_schedule = clean.get("working_capital_schedule")
    for i, col in enumerate("CDE"):
        wc = wc_schedule[i] if wc_schedule else assumptions
        drivers = [operating[i].get("revenue_growth_pct"), operating[i].get("ebitda_margin_pct"),
                   operating[i].get("capex_pct"), depreciation[i].get("depreciation_pct"),
                   rates[i].get("cash_tax_rate_pct"), rates[i].get("interest_rate_pct"),
                   None if wc_schedule else assumptions.get("operating_working_capital_pct"),
                   wc.get("operating_current_assets_pct"), wc.get("operating_current_liabilities_pct"),
                   funding[i]["new_borrowing"], funding[i]["owner_capital_contributions"],
                   repayments[i]["principal_repayment"], repayments[i]["owner_distributions"]]
        for row, value in zip(range(25, 38), drivers):
            _input(inputs, f"{col}{row}", (float(value) / 100 if row <= 33 else float(value)) if value is not None else None,
                   PERCENT if row <= 33 else AMOUNT)
    inputs["B39"] = "Working capital method"
    _text_cell(inputs, "C39", "Gross schedule" if wc_schedule else "Net ratio")
    inputs["B40"] = "Downside growth reduction"
    inputs["B41"] = "Downside margin reduction"
    inputs["B42"] = "Downside interest increase"
    for row, key in ((40, "revenue_growth_reduction_pp"), (41, "ebitda_margin_reduction_pp"),
                     (42, "interest_rate_increase_pp")):
        _input(inputs, f"C{row}", float(downside[key]) / 100 if downside else None, PERCENT)
    inputs["B45"] = "Input status"
    checks = ['COUNT(C10:C14)=5', 'C10>0', 'C12>=0', 'C13>=0',
              'OR(C5="Base",C5="Downside")' if downside else 'C5="Base"',
              'COUNT(C25:E30)=18', 'COUNT(C34:E37)=12', 'MIN(C34:E37)>=0',
              'MIN(C25:E25)>=-1', 'MAX(C25:E25)<=2', 'MIN(C26:E26)>=-2', 'MAX(C26:E26)<=2',
              'MIN(C27:E28)>=0', 'MAX(C27:E28)<=2', 'MIN(C29:E30)>=0', 'MAX(C29:E30)<=1',
              'MIN(C32:E33)>=0', 'MAX(C32:E33)<=2',
              'OR(AND(C39="Net ratio",COUNT(C31:E31)=3,MIN(C31:E31)>=-2,MAX(C31:E31)<=2),'
              'AND(C39="Gross schedule",COUNT(C32:E33)=6,MIN(C32:E33)>=0,MAX(C32:E33)<=2))',
              'OR(C5="Base",AND(COUNT(C40:C42)=3,MIN(C40:C42)>=0,C40<=3,C41<=4,C42<=1,'
              'MIN(C25:E25)-C40>=-1,MIN(C26:E26)-C41>=-2,MAX(C30:E30)+C42<=1))']
    inputs["C45"] = '=IFERROR(IF(AND(' + ','.join(checks) + '),"Ready","Check required inputs"),"Check required inputs")'
    inputs["B46"] = "Opening balance-sheet status"
    inputs["C46"] = ('=IF(COUNT(C15:C20)<>6,"Opening balances incomplete",'
                      'IF(OR(C15<=0,C18<0,C19<0,C20<0,ABS(C15-ABS(C16)-C17)>MAX(1,C15*0.005),'
                      'ABS(C19-C20-C14)>MAX(1,C15*0.005),ROUND(C15-C12-C19-C18,2)<0,'
                      'ROUND(ABS(C16)-C20-C13,2)<0),"Opening balances need review",'
                      'IF(COUNT(C32:E33)<>6,"Gross ratios missing","Ready")))')
    _number_validation(inputs, ["C25:E25"], -1, 2)
    _number_validation(inputs, ["C26:E26"], -2, 2)
    _number_validation(inputs, ["C27:E28", "C32:E33"], 0, 2)
    _number_validation(inputs, ["C29:E30"], 0, 1)
    _number_validation(inputs, ["C31:E31"], -2, 2)
    inputs["B49"] = "Edit the yellow cells. Amounts are in currency units."
    inputs["B50"] = "Downside changes apply to every forecast year."
    inputs["B51"] = "Review the Forecast balance-sheet status after changing inputs."
    inputs["B52"] = "Gross schedule uses rows 32–33. Net ratio uses row 31."
    inputs["B53"] = "Source dates are copied at export. Verify them before changing figures."
    if wc_schedule:
        for cell in inputs["C31:E31"][0]:
            cell.fill = PatternFill("solid", fgColor="E7E6E6")
            cell.font = Font(name="Calibri", size=11, color="666666")

    _band(forecast, 5, "Forecast assumptions")
    forecast["B3"] = "Case selected"
    forecast["C3"] = "=Inputs!C5"
    forecast["D3"] = "Input status"
    forecast["E3"] = "=Inputs!C45"
    forecast["B4"] = "Reporting currency"
    forecast["C4"] = "=Inputs!C6"
    for address in ("C3", "E3", "C4"):
        forecast[address].font = Font(name="Calibri", size=11, color=GREEN, bold=True)
    forecast["B6"] = "Measure"
    forecast["C6"] = "Opening / base"
    for col, period in zip("DEF", periods):
        forecast[f"{col}6"] = period
    for row, label in zip(range(7, 20), driver_labels.values()):
        forecast.cell(row, 2, label)
    for row, label in {
        22: "Revenue", 23: "EBITDA", 24: "Depreciation and amortisation", 25: "EBIT",
        26: "Opening interest-bearing debt", 27: "New borrowing", 28: "Principal repaid",
        29: "Closing interest-bearing debt", 30: "Interest expense", 31: "Profit before tax",
        32: "Estimated cash tax", 33: "Net profit after tax", 35: "Operating current assets",
        36: "Operating current liabilities", 37: "Net operating working capital", 38: "Change in operating working capital",
        40: "Cash from operating activities", 41: "Cash from investing activities", 42: "Cash from financing activities",
        43: "Net change in cash", 44: "Opening cash position", 45: "Closing cash position", 46: "Cash available for debt service",
        47: "Modelled debt service", 48: "Cash available / debt service", 50: "Net fixed assets",
        51: "Opening equity", 52: "Net profit after tax", 53: "Owner capital contributions", 54: "Owner distributions",
        55: "Closing equity", 56: "Total assets", 57: "Total liabilities", 58: "Assets less liabilities and equity",
        59: "Balance-check tolerance", 60: "Principal repayment review",
    }.items():
        forecast.cell(row, 2, label)
    _band(forecast, 21, "Income and debt")
    _band(forecast, 34, "Operating working capital")
    _band(forecast, 39, "Cash flow")
    _band(forecast, 49, "Selected balance sheet")
    forecast["B61"] = "Balance-sheet status"
    gross_net_checks = ",".join(
        f'ABS({col}71)>MAX(0.005,4*2^(INT(LOG(MAX(1,ABS({col}35),ABS({col}36),ABS({col}37)),2))-52))'
        for col in "DEF"
    )
    forecast["C61"] = ('=IF(Inputs!C45<>"Ready","Check required inputs",IF(Inputs!C46<>"Ready",Inputs!C46,'
                       'IF(OR(D45<0,E45<0,F45<0),"Cash shortfall",'
                       'IF(OR(D63<-0.005,E63<-0.005,F63<-0.005),'
                       '"Fixed assets below zero",IF(OR(ABS(D70)>MAX(1,ABS(C66)*0.005),'
                       'ABS(E70)>MAX(1,ABS(D66)*0.005),ABS(F70)>MAX(1,ABS(E66)*0.005),'
                       + gross_net_checks + '),'
                       '"Working capital does not reconcile",IF(OR(ABS(D68)>D69,ABS(E68)>E69,ABS(F68)>F69),'
                       '"Balance sheet does not reconcile","Available"))))))')
    _band(forecast, 62, "Supporting calculations, unvalidated")
    for row, label in {63: "Fixed assets before minimum", 64: "Net fixed assets", 65: "Equity",
                       66: "Total assets", 67: "Total liabilities", 68: "Balance difference",
                       69: "Balance tolerance", 70: "Working-capital reconciliation",
                       71: "Gross less net working capital"}.items():
        forecast.cell(row, 2, label)
    opening = {22: 10, 23: 11, 29: 13, 35: 19, 36: 20, 37: 14, 45: 12,
               50: 18, 55: 17, 56: 15, 57: 16, 64: 18, 65: 17, 66: 15, 67: 16}
    for row, source_row in opening.items():
        forecast[f"C{row}"] = f'=IF(COUNT(Inputs!C{source_row})=0,"",Inputs!C{source_row})'
    forecast["C67"] = '=IF(COUNT(Inputs!C16)=0,"",ABS(Inputs!C16))'
    forecast["C57"] = '=IF(COUNT(Inputs!C16)=0,"",ABS(Inputs!C16))'
    forecast["C45"].number_format = CASH_AMOUNT
    for i, col in enumerate("DEF"):
        prev = get_column_letter(3 + i)
        inp = get_column_letter(3 + i)
        ref = lambda row: f"Inputs!{inp}{row}"
        formulas = {
            7: f'{ref(25)}-IF(Inputs!$C$5="Downside",Inputs!$C$40,0)',
            8: f'{ref(26)}-IF(Inputs!$C$5="Downside",Inputs!$C$41,0)',
            9: ref(27), 10: ref(28), 11: ref(29),
            12: f'{ref(30)}+IF(Inputs!$C$5="Downside",Inputs!$C$42,0)',
            13: f'IF(Inputs!$C$39="Gross schedule",{ref(32)}-{ref(33)},{ref(31)})',
            14: f'IF(COUNT({ref(32)})=0,"",{ref(32)})', 15: f'IF(COUNT({ref(33)})=0,"",{ref(33)})',
            16: ref(34), 17: ref(35), 18: ref(36), 19: ref(37),
            22: f'{prev}22*(1+{col}7)', 23: f'{col}22*{col}8', 24: f'{col}22*{col}10',
            25: f'{col}23-{col}24', 26: f'{prev}29', 27: f'{col}16', 28: f'MIN({col}26,{col}18)',
            29: f'{col}26+{col}27-{col}28', 30: f'({col}26+{col}29)/2*{col}12',
            31: f'{col}25-{col}30', 32: f'MAX({col}31,0)*{col}11', 33: f'{col}31-{col}32',
            35: f'IF(COUNT({ref(32)})=0,"",{col}22*{col}14)',
            36: f'IF(COUNT({ref(33)})=0,"",{col}22*{col}15)',
            37: f'{col}22*{col}13', 38: f'{col}37-{prev}37',
            40: f'{col}23-{col}32-{col}38', 41: f'-{col}22*{col}9',
            42: f'{col}27+{col}17-{col}30-{col}28-{col}19', 43: f'SUM({col}40:{col}42)',
            44: f'{prev}45', 45: f'IF(ABS({col}44+{col}43)<0.005,0,{col}44+{col}43)', 46: f'{col}40+{col}41',
            47: f'{col}30+{col}28', 48: f'IF({col}47=0,"N/M",{col}46/{col}47)',
            63: f'{prev}64-{col}41-{col}24', 64: f'MAX(0,{col}63)',
            65: f'{prev}65+{col}33+{col}17-{col}19',
            66: f'{prev}66+{col}45-{prev}45+{col}35-{prev}35+{col}64-{prev}64',
            67: f'{prev}67+{col}36-{prev}36+{col}27-{col}28',
            68: f'{col}66-{col}67-{col}65', 69: f'MAX(1,ABS({col}66)*0.005)',
            70: f'({col}35-{prev}35)-({col}36-{prev}36)-{col}38',
            71: f'({col}35-{col}36)-{col}37',
        }
        for row, formula in formulas.items():
            gate = 'Inputs!$C$45<>"Ready"' if row < 63 else 'OR(Inputs!$C$45<>"Ready",Inputs!$C$46<>"Ready")'
            forecast[f"{col}{row}"] = f'=IF({gate},"",{formula})'
            forecast[f"{col}{row}"].font = Font(name="Calibri", size=11, color=GREEN if row <= 19 else "222222")
        display = {50: f"{col}64", 51: f"{prev}65", 52: f"{col}33", 53: f"{col}17",
                   54: f"{col}19", 55: f"{col}65", 56: f"{col}66", 57: f"{col}67",
                   58: f"{col}68", 59: f"{col}69"}
        for row, formula in display.items():
            forecast[f"{col}{row}"] = f'=IF($C$61<>"Available","",{formula})'
        forecast[f"{col}60"] = (
            f'=IF(Inputs!$C$45<>"Ready","",IF({col}18>{col}26,"Capped at opening debt","Within opening debt"))'
        )
        for row in range(7, 16):
            forecast[f"{col}{row}"].number_format = PERCENT
        for row in (44, 45):
            forecast[f"{col}{row}"].number_format = CASH_AMOUNT
        forecast[f"{col}48"].number_format = RATIO
    for sheet in (inputs, forecast):
        for row in sheet.iter_rows(min_row=5, max_row=73, min_col=3, max_col=6):
            for cell in row:
                if cell.data_type == "f" and cell.number_format == "General":
                    cell.number_format = "General"
    forecast.conditional_formatting.add("D58:F58", FormulaRule(formula=["ABS(D58)>D59"],
        fill=PatternFill("solid", fgColor="FCE8E6")))
    # These intermediate balances can be inspected in Excel's outline. They
    # remain unvalidated until the selected balance-sheet status is Available.
    forecast.row_dimensions.group(63, 71, hidden=True)
    forecast.print_area = "B2:F83"
    forecast["B72"] = "Interest uses average opening and closing debt."
    forecast["B73"] = "Principal is capped at opening debt. Cash shortfalls are not automatically funded."
    forecast["B74"] = "Closing cash below 0.005 currency units in magnitude is treated as zero."
    forecast["B75"] = "Year-end cash shortfall"
    for col in "DEF":
        forecast[f"{col}75"] = f'=IF(Inputs!$C$45<>"Ready","",MAX(0,-{col}45))'
        forecast[f"{col}75"].number_format = CASH_AMOUNT
        forecast[f"{col}76"] = (
            f'=IF(Inputs!$C$45<>"Ready","",IF(MIN($D$45:{col}45)<0,"",{col}29-{col}45))'
        )
        forecast[f"{col}76"].number_format = CASH_AMOUNT
        forecast[f"{col}77"] = f'=IF(OR({col}76="",{col}23<=0),"",{col}76/{col}23)'
        forecast[f"{col}77"].number_format = RATIO
        forecast[f"{col}78"] = (
            f'=IF(OR(Inputs!$C$45<>"Ready",{col}23<=0),"",{col}29/{col}23)'
        )
        forecast[f"{col}78"].number_format = RATIO
    forecast["B76"] = "Net debt / (net cash)"
    forecast["B77"] = "Net debt / EBITDA"
    forecast["B78"] = "Gross debt / EBITDA"
    forecast["B79"] = "Net debt is withheld after any unfunded year-end shortfall."
    forecast["B81"] = "Other assets held constant"
    forecast["B82"] = "Other liabilities held constant"
    forecast["B83"] = "Residuals exclude the separately modelled gross balances."
    if base.get("customer_funds_present"):
        forecast.print_area = "B2:F87"
        forecast.merge_cells("B85:F87")
        forecast["B85"] = (
            "Customer funds were identified in the starting statements. Confirm opening cash and "
            "operating working capital exclude segregated funds. Other assets and liabilities "
            "are held constant and customer-funds movements are not forecast."
        )
        forecast["B85"].alignment = Alignment(wrap_text=True, vertical="center")
        forecast["B85"].font = Font(name="Calibri", size=11, bold=True, color="9C5700")
    for col in "DEF":
        forecast[f"{col}81"] = f'=IF($C$61<>"Available","",MAX(0,Inputs!$C$15-Inputs!$C$12-Inputs!$C$19-Inputs!$C$18))'
        forecast[f"{col}82"] = f'=IF($C$61<>"Available","",MAX(0,ABS(Inputs!$C$16)-Inputs!$C$20-Inputs!$C$13))'
        for row in (81, 82):
            forecast[f"{col}{row}"].number_format = CASH_AMOUNT

    _band(forecast, 90, "Profit to operating cash")
    for row, label in {
        91: "Indicative profit after tax", 92: "Add depreciation and amortisation",
        93: "Add interest classified in financing", 94: "Cash effect of operating working-capital change",
        95: "Difference at displayed precision", 96: "Net cash from operating activities",
    }.items():
        forecast.cell(row, 2, label)
    for col in "DEF":
        bridge = {91: f"{col}33", 92: f"{col}24", 93: f"{col}30", 94: f"-{col}38", 96: f"{col}40",
                  95: f"ROUND(ROUND({col}40,2)-SUM(ROUND({col}33,2),ROUND({col}24,2),ROUND({col}30,2),-ROUND({col}38,2)),2)"}
        for row, formula in bridge.items():
            forecast[f"{col}{row}"] = f'=IF(Inputs!$C$45<>"Ready","",{formula})'
            forecast[f"{col}{row}"].number_format = CASH_AMOUNT
    forecast["B97"] = "An increase in operating working capital uses cash. Interest is classified in financing."
    forecast.print_area = "B2:F97"

    forecast.column_dimensions["B"].width = 52
    forecast.print_options.horizontalCentered = True
    if downside:
        inputs["B54"] = "See Case comparison for both cases side by side."
        _add_case_comparison(workbook, inputs, forecast, periods)
    if "monthly_cash_timing_schedule" in clean:
        _add_monthly_cash_timing(workbook, clean["monthly_cash_timing_schedule"], projections,
                                 clean.get("monthly_financing_timing_schedule"))
    if clean.get("minimum_cash_reserve") is not None:
        _add_cash_reserve(workbook, float(clean["minimum_cash_reserve"]), "monthly_cash_timing_schedule" in clean)
        from scenario_reverse_stress_workbook import add_reverse_stress

        add_reverse_stress(workbook, downside=bool(downside),
                           monthly="monthly_cash_timing_schedule" in clean,
                           financing="monthly_financing_timing_schedule" in clean)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
