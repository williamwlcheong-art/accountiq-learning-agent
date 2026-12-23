"""Formula-linked base-case reserve reverse stress for the scenario workbook."""
from openpyxl.styles import Font


def add_reverse_stress(workbook, *, downside, monthly, financing):
    """Search whole basis points using the same bounds as the application.

    Each hidden calculation block retains unrounded annual cash and allocates
    rounded flows to months. The search always uses the base case.
    """
    sheet = workbook.create_sheet("Reserve reverse stress")
    calc = workbook.create_sheet("Reserve stress calculation")
    sheet.sheet_view.showGridLines = False
    sheet.column_dimensions["A"].width = 3
    sheet.column_dimensions["B"].width = 42
    for col in "CDEFGH":
        sheet.column_dimensions[col].width = 23
    sheet["B2"] = "Cash reserve reverse stress"
    sheet["B2"].font = Font(size=15, bold=True, color="173953")
    for row, label in enumerate(("Input status", "Status", "Margin reduction", "Lowest cash", "First breach year", "First breach month"), 3):
        sheet[f"B{row}"] = label
    for row, label in enumerate(("Maximum tested reduction", "Lowest cash year", "Lowest cash month"), 29):
        sheet[f"B{row}"] = label
    sheet["B34"] = "Uses the base case regardless of the Forecast selector."
    sheet["B35"] = "The first reduction is tested in whole basis points."
    sheet["B36"] = "A breach means cash is strictly below the rounded reserve target."
    sheet["B37"] = "Month-end balances are used when a monthly timing schedule is present."
    sheet["B38"] = "The search changes EBITDA margins uniformly and leaves other assumptions unchanged."
    base = "'Base calculation'" if downside else "Forecast"
    status = "Inputs!C55" if downside else "Inputs!C45"
    checks = [f'{status}="Ready"', 'ISNUMBER(\'Cash reserve\'!C5)', "'Cash reserve'!C5>=0"]
    if monthly:
        for index in range(3):
            first, last = 8 + 16 * index, 19 + 16 * index
            for col in "CD" + ("" if financing else "E"):
                area = f"'Monthly cash timing'!{col}{first}:{col}{last}"
                checks.extend((f"COUNT({area})=12", f"MIN({area})>=0", f"MAX({area})<=1",
                               f"ABS(SUM({area})-1)<0.0000001",
                               f"SUMPRODUCT(--(ABS({area}*10000-ROUND({area}*10000,0))>0.0000001))=0"))
            if financing:
                for col in "CDEFG":
                    area = f"'Monthly financing timing'!{col}{first}:{col}{last}"
                    checks.extend((f"COUNT({area})=12", f"MIN({area})>=0", f"MAX({area})<=1",
                                   f"ABS(SUM({area})-1)<0.0000001",
                                   f"SUMPRODUCT(--(ABS({area}*10000-ROUND({area}*10000,0))>0.0000001))=0"))
    sheet["C3"] = '=IFERROR(IF(AND(' + ",".join(checks) + '),"Ready","Unavailable"),"Unavailable")'
    # B is the candidate in basis points, C the lowest cash, D the breach flag,
    # E/F the first breach location, G/H the current search bounds.
    sheet["B10"] = 0
    sheet["B11"] = '=MAX(0,MIN(40000,INT((MIN(Inputs!C26:E26)+2)*10000+0.0000001)))'
    for index in range(18):
        row = 10 + index
        start = 1 + index * 39
        if index >= 2:
            prev = row - 1
            if index == 2:
                sheet[f"G{row}"] = "=0"
                sheet[f"H{row}"] = "=B11"
            else:
                sheet[f"G{row}"] = f"=IF(D{prev}=1,G{prev},B{prev})"
                sheet[f"H{row}"] = f"=IF(D{prev}=1,B{prev},H{prev})"
            sheet[f"B{row}"] = f"=INT((G{row}+H{row})/2)"
        lows, years, months = [], [], []
        for year, col in enumerate("DEF"):
            r = start + 13 * year
            p = f"{base}!{col}"
            target = "ROUND('Cash reserve'!$C$5,2)"
            calc[f"A{r}"] = f"= 'Reserve reverse stress'!B{row}/10000"
            shock = f"A{r}"
            calc[f"B{r}"] = f"={p}40-{p}23+{p}22*({p}8-{shock})+{p}32-MAX({p}31-{p}22*{shock},0)*{p}11"
            calc[f"C{r}"] = f"={p}41"
            calc[f"D{r}"] = f"={p}42"
            calc[f"E{r}"] = "=Inputs!C12" if year == 0 else f"=F{r - 13}"
            calc[f"F{r}"] = f'=IF(ABS(E{r}+B{r}+C{r}+D{r})<0.005,0,E{r}+B{r}+C{r}+D{r})'
            calc[f"G{r}"] = f"=ROUND(F{r},2)"
            if monthly:
                first = 8 + 16 * year
                for month in range(12):
                    mr = r + month + 1
                    if month == 11:
                        calc[f"C{mr}"] = f"=G{r}"
                    else:
                        end = first + month
                        terms = [f"ROUND(ROUND(E{r},2),2)"]
                        for annual, weight in (("B", "C"), ("C", "D")):
                            terms.append(f"ROUND(ROUND({annual}{r},2)*SUM('Monthly cash timing'!{weight}{first}:{weight}{end}),2)")
                        if financing:
                            for weight, source, sign in zip("CDEFG", (27, 17, 30, 28, 19), (1, 1, -1, -1, -1)):
                                terms.append(f"({sign})*ROUND(ROUND({p}{source},2)*SUM('Monthly financing timing'!{weight}{first}:{weight}{end}),2)")
                        else:
                            terms.append(f"ROUND(ROUND(D{r},2)*SUM('Monthly cash timing'!E{first}:E{end}),2)")
                        calc[f"C{mr}"] = "=" + "+".join(terms)
                    calc[f"I{mr}"] = f"=IF(C{mr}<{target},1,0)"
                calc[f"H{r}"] = f"=MIN(C{r+1}:C{r+12})"
                calc[f"J{r}"] = f'=IFERROR(MATCH(1,I{r+1}:I{r+12},0),0)'
                calc[f"L{r}"] = f'=MATCH(H{r},C{r+1}:C{r+12},0)'
                # Match the application's cent-based range and reconciliation
                # checks. An unavailable monthly result must never become an
                # annual-only answer.
                limit = "9007199254740991"
                checks = [f"ABS(ROUND({ref}*100,0))<={limit}" for ref in
                          (f"B{r}", f"C{r}", f"D{r}", f"E{r}", f"F{r}")]
                checks.append(f"MAX(ABS(MIN(C{r+1}:C{r+12})),ABS(MAX(C{r+1}:C{r+12})))*100<={limit}")
                checks.append(f"ABS(ROUND(G{r}*100,0)-ROUND(E{r}*100,0)-ROUND(B{r}*100,0)-ROUND(C{r}*100,0)-ROUND(D{r}*100,0))<=2")
                if financing:
                    parts = [f"({sign})*ROUND({p}{source}*100,0)" for source, sign in
                             zip((27, 17, 30, 28, 19), (1, 1, -1, -1, -1))]
                    checks.append(f"ABS(ROUND(D{r}*100,0)-({'+'.join(parts)}))<=3")
                calc[f"K{r}"] = '=IFERROR(IF(AND(' + ",".join(checks) + '),1,0),0)'
            else:
                calc[f"H{r}"] = f"=G{r}"
                calc[f"J{r}"] = "=0"
                calc[f"K{r}"] = "=1"
                calc[f"L{r}"] = "=0"
            calc[f"I{r}"] = f"=IF(H{r}<{target},1,0)"
            lows.append(f"'Reserve stress calculation'!H{r}")
            years.append(f"'Reserve stress calculation'!I{r}")
            months.append(f"'Reserve stress calculation'!J{r}")
        validity = ",".join(f"'Reserve stress calculation'!K{start + 13 * y}" for y in range(3))
        sheet[f"D{row}"] = (f'=IF($C$3<>"Ready",-1,IFERROR(IF(SUM({validity})<>3,-1,'
                              f'IF(SUM({",".join(years)})>0,1,0)),-1))')
        sheet[f"C{row}"] = f'=IF(D{row}=-1,"",MIN({",".join(lows)}))'
        sheet[f"E{row}"] = f'=IF(D{row}<>1,0,IF({years[0]}=1,1,IF({years[1]}=1,2,3)))'
        sheet[f"F{row}"] = f'=IF(E{row}=0,0,IF(E{row}=1,{months[0]},IF(E{row}=2,{months[1]},{months[2]})))'
        lowest_year = f'IF({lows[0]}<=MIN({lows[1]},{lows[2]}),1,IF({lows[1]}<={lows[2]},2,3))'
        sheet[f"I{row}"] = f'=IF(D{row}=-1,0,{lowest_year})'
        month_refs = [f"'Reserve stress calculation'!L{start + 13 * y}" for y in range(3)]
        sheet[f"J{row}"] = f'=IF(I{row}=1,{month_refs[0]},IF(I{row}=2,{month_refs[1]},{month_refs[2]}))'
    sheet["C4"] = ('=IF(OR(C3<>"Ready",D10=-1),"Unavailable",IF(D10=1,"Baseline below reserve",'
                   'IF(D11=-1,"Unavailable",IF(D11=0,"No breach in range",'
                   'IF(COUNTIF(D12:D27,-1)>0,"Unavailable","Breach found")))))')
    sheet["C5"] = '=IF(C4="Baseline below reserve",0,IF(C4="Breach found",IF(D27=1,B27,H27)/100,""))'
    sheet["C5"].number_format = '0.00" pp"'
    chosen = 'IF(C4="Baseline below reserve",10,IF(C4="No breach in range",11,MATCH(ROUND(C5*100,0),B10:B27,0)+9))'
    sheet["C6"] = f'=IF(C4="Unavailable","",INDEX(C10:C27,{chosen}-9))'
    sheet["C6"].number_format = '#,##0.00;(#,##0.00);"–"'
    sheet["C7"] = f'=IF(OR(C4="Unavailable",C4="No breach in range"),"",INDEX(E10:E27,{chosen}-9))'
    sheet["C8"] = (f'=IF(OR(C4="Unavailable",C4="No breach in range"),"",INDEX(F10:F27,{chosen}-9))'
                    if monthly else '=""')
    sheet["C29"] = '=IF(OR(C4="Unavailable",C4="Baseline below reserve"),"",B11/100)'
    sheet["C29"].number_format = '0.00" pp"'
    sheet["C30"] = f'=IF(C4="Unavailable","",INDEX(I10:I27,{chosen}-9))'
    sheet["C31"] = f'=IF(C4="Unavailable","",INDEX(J10:J27,{chosen}-9))' if monthly else '=""'
    for row in range(10, 28):
        sheet.row_dimensions[row].hidden = True
    calc.sheet_state = "hidden"
