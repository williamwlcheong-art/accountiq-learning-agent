"""Verify the private pilot with fictional PDF accounts and real app routes.

No client files, seeded financial rows, demo extraction, mocked generation,
external payments or messages. The automated release is a test, not professional
approval. The chosen output folder is created owner-only and stores synthetic
artifacts plus generated test credentials; keep it private and do not commit it.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
import hashlib
import json
import os
import re
import secrets
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def scenario_check_amount(value):
    """Format the model's balance-check amount without losing fractional units."""
    precision = 2 if round(value, 2) != round(value) else 0
    formatted = f"{abs(value):,.{precision}f}"
    return f"NZD ({formatted})" if value < 0 else f"NZD {formatted}"


def create_accounts(path, year, *, include_fx_effect=True):
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase.pdfmetrics import stringWidth
    years=[year,year-1]
    metrics={2024:[1200000,600000,490000,110000,30000,15000,65000,18200,46800],
             2025:[1350000,675000,500000,175000,35000,14000,126000,35280,90720],
             2026:[1440000,720000,510000,210000,40000,12000,158000,44240,113760]}
    if year==2025: metrics[2025]=[1320000,660000,500000,160000,35000,14000,111000,31080,79920]
    labels=['Workshop service receipts','Gross profit','Operating expenses','EBITDA','Depreciation','Interest expense','Profit before tax','Income tax expense','Net profit']
    pnl_keys=['revenue','gross_profit','operating_expenses','ebitda','depreciation','interest_expense','pbt','tax','net_profit']
    c=canvas.Canvas(str(path)); c.setTitle('Fictional Workshop - synthetic financial statements')
    def header(title):
        c.setFont('Helvetica-Bold',15);c.drawString(48,790,'SYNTHETIC SAMPLE - Fictional Workshop Ltd')
        c.setFont('Helvetica',10);c.drawString(48,770,'Invented data for application verification. No actual client or audit.')
        c.setFont('Helvetica-Bold',13);c.drawString(48,738,title)
        c.setFont('Helvetica',11);c.drawString(48,710,f'Year ended 31 March {year}')
        c.drawString(300,686,str(year));c.drawString(425,686,str(year-1))
    def rows(labels,values):
        for i,label in enumerate(labels):
            y=657-i*27
            label_width=stringWidth(label,'Helvetica',11)
            label_font_size=min(11,11*277/max(label_width,1))
            c.setFont('Helvetica',label_font_size)
            c.drawString(48,y,label)
            c.setFont('Helvetica',11)
            for j,num in enumerate(values[i]):
                if num is not None: c.drawRightString(375+j*125,y,f'{num:,.0f}')
        c.setFont('Helvetica',9);c.drawString(48,50,'All values NZD. These are fabricated accounts, not management representations.')
    header('Profit and Loss'); rows(labels,[[metrics[y][i] for y in years] for i in range(len(labels))]); c.showPage()
    # Make current debt and operating cash flows explicit so the financial
    # analysis model is exercised with source-backed components. Include
    # generic current/non-current liabilities under their statement headings
    # to exercise maturity classification through report compilation.
    bs={2024:[50000,150000,70000,270000,330000,600000,80000,20000,20000,140000,160000,320000,280000],
        2025:[65000,165000,75000,305000,345000,650000,90000,20000,20000,150000,140000,310000,340000],
        2026:[80000,180000,80000,340000,360000,700000,100000,20000,20000,160000,120000,300000,400000]}
    labels=['Cash and bank','Trade debtors','Inventory','Total current assets','Property plant and equipment','Total assets','Current Liabilities','Trade creditors','Current portion of long term debt','Income tax payable','Provisions','Contract liabilities','Total current liabilities','Non-current Liabilities','Provisions','Long term debt','Total liabilities','Total equity']
    bs_rows={
        year:[
            bs[year][0],bs[year][1],bs[year][2],bs[year][3],bs[year][4],bs[year][5],
            None,bs[year][6],bs[year][7],bs[year][8],10000,10000,bs[year][9],
            None,20000,bs[year][10],bs[year][11],bs[year][12],
        ]
        for year in years
    }
    header('Balance Sheet');rows(labels,[[bs_rows[y][i] for y in years] for i in range(len(labels))]);c.showPage()
    bs_keys=['cash_and_bank','trade_debtors','inventory','total_current_assets','fixed_assets_net','total_assets','trade_creditors','short_term_debt','other_current_liab','total_current_liab','long_term_debt','total_liabilities','shareholders_equity']
    # Annual cash-flow statements reconcile to the change in cash shown in the
    # balance sheets. All numbers remain explicitly fictional.
    header('Cash Flow Statement')
    # Keep the foreign-exchange effect separate and make each year reconcile:
    # operating + investing + financing + FX effect = net cash movement.
    values={
        2024:[80000,-35000,-31250,1250,15000],
        2025:[120000,-40000,-66000,1000,15000],
        2026:[155000,-50000,-94000,4000,15000],
    }
    pre_tax_cash_generated={2024:96000,2025:140000,2026:180000}
    interest_paid={2024:-10000,2025:-12000,2026:-13000}
    tax_paid={2024:-6000,2025:-8000,2026:-12000}
    cash_flow_labels=[
        'Cash generated from operations','Interest paid','Income tax paid',
        'Net cash from operating activities','Cash flows from investing activities',
        'Cash flows from financing activities',
    ]
    cf_keys=['operating_cashflow','investing_cashflow','financing_cashflow']
    cf_value_indexes=[0,1,2]
    if include_fx_effect:
        cash_flow_labels.append(
            'Effect of exchange rate changes on cash and cash equivalents'
        )
        cf_keys.append('effect_of_exchange_rate_changes')
        cf_value_indexes.append(3)
    cash_flow_labels.append('Net change in cash and cash equivalents')
    cf_keys.append('net_change_in_cash')
    cf_value_indexes.append(4)
    cf_source_rows={
        year:[
            pre_tax_cash_generated[year],interest_paid[year],tax_paid[year],
            values[year][0],values[year][1],values[year][2],
            *([values[year][3]] if include_fx_effect else []),
            values[year][4],
        ]
        for year in years
    }
    rows(
        cash_flow_labels,
        [[cf_source_rows[y][i] for y in years] for i in range(len(cash_flow_labels))],
    )
    c.save()
    pnl_expectations={}
    for period in years:
        pnl_row=dict(zip(pnl_keys,metrics[period]))
        for key in ('operating_expenses','depreciation','interest_expense'):
            pnl_row[key]=-abs(pnl_row[key])
        # Tax retains the source amount sign; the explicit source caption is
        # what determines expense-versus-benefit treatment in the earnings
        # bridge and final report table.
        pnl_expectations[f'FY{period}']=pnl_row
    return {
        'pnl':pnl_expectations,
        'bs':{
            f'FY{period}':{
                **dict(zip(bs_keys,bs[period])),
                'other_current_liab':bs[period][8]+20000,
                'other_noncurrent_liab':20000,
            }
            for period in years
        },
        'cf':{
            f'FY{period}':{
                key:values[period][value_index]
                for key,value_index in zip(cf_keys,cf_value_indexes,strict=True)
            }
            for period in years
        },
    }


def create_scanned_fx_effect_pdf(path):
    """Create an image-only cash-flow FX schedule for OCR acceptance testing."""
    import shutil
    from io import BytesIO

    from PIL import Image, ImageDraw, ImageFont
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    if not shutil.which('tesseract'):
        raise RuntimeError('The scanned-FX verifier requires Tesseract OCR.')

    document=canvas.Canvas(str(path),pagesize=(612,396))
    title_font=ImageFont.load_default(size=44)
    body_font=ImageFont.load_default(size=38)
    pages=[
        (2025,[2025,2024],[1000,1250],[1720,2220]),
        (2026,[2026],[4000],[1720]),
    ]
    for page_index,(year,periods,values,column_x) in enumerate(pages):
        image=Image.new('RGB',(2550,1650),'white')
        draw=ImageDraw.Draw(image)
        draw.text((150,100),'SYNTHETIC SAMPLE - FICTIONAL WORKSHOP LTD',font=body_font,fill='black')
        draw.text((150,190),'Cash Flow Statement',font=title_font,fill='black')
        draw.text((150,280),'All values NZD',font=body_font,fill='black')
        draw.text((150,390),f'Year ended 31 March {year}',font=body_font,fill='black')
        for x,period in zip(column_x,periods,strict=True):
            draw.text((x,390),str(period),font=body_font,fill='black')
        label='Effect of exchange rate changes on cash and cash equivalents'
        draw.text((150,570),label,font=body_font,fill='black')
        for x,value in zip(column_x,values,strict=True):
            draw.text((x,570),f'{value:,}',font=body_font,fill='black')

        image_buffer=BytesIO()
        image.save(image_buffer,format='PNG')
        image_buffer.seek(0)
        document.drawImage(ImageReader(image_buffer),0,0,width=612,height=396)
        if page_index < len(pages)-1:
            document.showPage()
    document.save()


@contextmanager
def _private_output_permissions():
    """Restrict all synthetic verification output to the current local user."""
    previous_umask = os.umask(0o077)
    try:
        yield
    finally:
        os.umask(previous_umask)


def run(
    out,
    *,
    include_scanned_fx_effect=False,
    scenario_opening_balance_difference_nzd=0.0,
    valuation_date="2026-11-28",
    valuation_industry=None,
    industry_rationale=None,
    scenario_funding_case=False,
    scenario_year_specific_funding=False,
    scenario_year_specific_operations=False,
    scenario_year_specific_repayments=False,
    scenario_year_specific_working_capital=False,
    scenario_year_specific_tax_interest=False,
    verify_source_transcription=False,
    verify_financed_valuation=False,
    verify_valuation_working_capital=False,
):
    # The verifier writes statement PDFs, a SQLite database, full reports, and
    # a generated operator credential. Protect all nested output, including
    # files created by the application, not only the top-level directory.
    with _private_output_permissions():
        return _run_with_private_output(
            out,
            include_scanned_fx_effect=include_scanned_fx_effect,
            scenario_opening_balance_difference_nzd=scenario_opening_balance_difference_nzd,
            valuation_date=date.fromisoformat(valuation_date).isoformat(),
            valuation_industry=valuation_industry,
            industry_rationale=industry_rationale,
            scenario_funding_case=scenario_funding_case,
            scenario_year_specific_funding=scenario_year_specific_funding,
            scenario_year_specific_operations=scenario_year_specific_operations,
            scenario_year_specific_repayments=scenario_year_specific_repayments,
            scenario_year_specific_working_capital=scenario_year_specific_working_capital,
            scenario_year_specific_tax_interest=scenario_year_specific_tax_interest,
            verify_source_transcription=verify_source_transcription,
            verify_financed_valuation=verify_financed_valuation,
            verify_valuation_working_capital=verify_valuation_working_capital,
        )


def _run_with_private_output(
    out,
    *,
    include_scanned_fx_effect=False,
    scenario_opening_balance_difference_nzd=0.0,
    valuation_date="2026-11-28",
    valuation_industry=None,
    industry_rationale=None,
    scenario_funding_case=False,
    scenario_year_specific_funding=False,
    scenario_year_specific_operations=False,
    scenario_year_specific_repayments=False,
    scenario_year_specific_working_capital=False,
    scenario_year_specific_tax_interest=False,
    verify_source_transcription=False,
    verify_financed_valuation=False,
    verify_valuation_working_capital=False,
):
    # This folder contains an automatically generated operator password as
    # well as synthetic reports and source files; keep the whole artifact set
    # private even when it is written under a shared temporary directory.
    if not 0 <= scenario_opening_balance_difference_nzd <= 3000:
        raise ValueError("Synthetic scenario balance difference must be between NZD 0 and NZD 3,000.")
    if industry_rationale and not valuation_industry:
        raise ValueError("An industry rationale requires a selected valuation industry.")
    if verify_financed_valuation and not valuation_industry:
        raise ValueError("The financed verification requires an explicit supported valuation industry.")
    if verify_valuation_working_capital and not valuation_industry:
        raise ValueError("The working-capital verification requires an explicit supported valuation industry.")
    out.mkdir(parents=True,exist_ok=False,mode=0o700)
    os.environ.update({
        'ACCOUNTIQ_DB_PATH':str(out/'data/accountiq.db'),
        'ACCOUNTIQ_DATA_DIR':str(out/'data'),
        'ACCOUNTIQ_PILOT_MODE':'false',
        'ACCOUNTIQ_DEMO_MODE':'false',
        'ACCOUNTIQ_E2E_MODE':'false',
        'ACCOUNTIQ_AUTH_DISABLED':'false',
        'ACCOUNTIQ_REPORT_GENERATION_MODE':'evidence',
        'ACCOUNTIQ_SELF_REGISTRATION_ENABLED':'false',
        # TestClient uses local HTTP; production cookie security is unchanged.
        'COOKIE_SECURE':'false',
        'OPENAI_API_KEY':'',
        'SMTP_HOST':'',
        'OWNER_EMAIL':'pilot-verification@example.invalid',
        'SECRET_KEY':secrets.token_urlsafe(48),
    })
    sys.path.insert(0,str(ROOT/'backend'))
    from fastapi.testclient import TestClient
    import main
    app=main.app
    import sqlite3
    import pdfplumber
    from pilot import CHECKS
    from market_intelligence import _format_value, load_current_market_intelligence
    from report_quality import (
        audit_bank_credit_report_html,
        audit_bank_credit_report_pdf,
        audit_valuation_report_content,
        audit_valuation_report_html,
        audit_valuation_report_pdf,
    )
    files=[]
    source_expectations={}
    for year in (2025,2026):
        file=out/f'synthetic-accounts-{year}.pdf'
        expected=create_accounts(file,year,include_fx_effect=not include_scanned_fx_effect)
        files.append(file)
        for statement,periods in expected.items():
            source_expectations.setdefault(statement,{}).update(periods)
    scanned_fx_filename=None
    if include_scanned_fx_effect:
        scanned_fx_file=out/'synthetic-cash-flow-fx-scan.pdf'
        create_scanned_fx_effect_pdf(scanned_fx_file)
        files.append(scanned_fx_file)
        scanned_fx_filename=scanned_fx_file.name
        scanned_fx_expectations={
            'FY2024':{'effect_of_exchange_rate_changes':1250},
            'FY2025':{'effect_of_exchange_rate_changes':1000},
            'FY2026':{'effect_of_exchange_rate_changes':4000},
        }
        for period,rows in scanned_fx_expectations.items():
            source_expectations.setdefault('cf',{}).setdefault(period,{}).update(rows)
    password=secrets.token_urlsafe(24)
    _, market_snapshot=load_current_market_intelligence()
    proof={
        'data':'entirely fictional',
        'engine':'evidence',
        'demo_mode':False,
        'e2e_mode':False,
        'live_payment':False,
        'external_message_sent':False,
        'expected_market_snapshot_id':market_snapshot['snapshot_id'],
        'scanned_fx_pdf_included':include_scanned_fx_effect,
    }
    def save(name,value): (out/name).write_text(json.dumps(value,indent=2))
    def money(value):
        formatted=f"${abs(value):,.0f}"
        return f"({formatted})" if value<0 else formatted
    def verify_scenario_debt_rollforward(appendix, projections):
        rows={item[0]:item[1:] for item in appendix['debt_service_scenario_table']['rows']}
        cash_rows={item[0]:item[1:] for item in appendix['cash_flow_scenario_table']['rows']}
        balance_rows={item[0]:item[1:] for item in appendix['selected_balance_sheet_scenario_table']['rows']}
        amount_rows={
            'Opening interest-bearing debt':'opening_interest_bearing_debt',
            'New borrowing received':'new_borrowing',
            'Interest':'interest',
            'Principal repayment':'principal_repayment',
            'Modelled debt service':'modelled_debt_service',
            'Closing interest-bearing debt':'closing_interest_bearing_debt',
            'Net debt / (net cash)':'net_debt',
        }
        ratio_rows={
            'Closing gross debt / EBITDA':'closing_gross_debt_to_ebitda',
            'Closing net debt / EBITDA (negative = net cash)':'closing_net_debt_to_ebitda',
            'EBIT / modelled interest':'ebit_to_modelled_interest_cover',
            'Cash available / modelled debt service':'cash_available_to_debt_service_coverage',
        }
        for label,key in amount_rows.items():
            expected=[]
            for projection in projections:
                value=projection[key]
                formatted=f"{abs(value):,.0f}"
                expected.append(f"NZD ({formatted})" if value<0 else f"NZD {formatted}")
            assert rows[label]==expected,(label,rows.get(label),expected)
        for label,key in ratio_rows.items():
            expected=[
                'N/M' if projection[key] is None else f"{projection[key]:.2f}x"
                for projection in projections
            ]
            assert rows[label]==expected,(label,rows.get(label),expected)
        for table,label,key in (
            (cash_rows,'New borrowing received','new_borrowing'),
            (cash_rows,'Owner capital contributions received','owner_capital_contributions'),
            (cash_rows,'Owner distributions or dividends paid','owner_distributions'),
            (balance_rows,'Owner capital contributions','owner_capital_contributions'),
        ):
            expected=[f"NZD {projection[key]:,.0f}" for projection in projections]
            assert table[label]==expected,(label,table.get(label),expected)
        return True
    def verify_market_context(content, section_key):
        section=content.get(section_key)
        assert isinstance(section,dict),f'Missing {section_key} market section'
        metadata=section.get('market_snapshot') or {}
        assert metadata.get('snapshot_id')==market_snapshot['snapshot_id'],metadata
        assert metadata.get('as_of_date')==market_snapshot['as_of_date'],metadata
        assert metadata.get('next_review_date')==market_snapshot['next_review_date'],metadata
        assert len(section.get('table',{}).get('rows',[]))==len(market_snapshot['macro_indicators'])
        expected_rows=[
            [
                str(item.get('label') or ''),
                _format_value(item.get('value'),str(item.get('unit') or '')),
                str(item.get('period') or ''),
            ]
            for item in market_snapshot['macro_indicators']
        ]
        actual_rows=[row[:3] for row in section['table']['rows']]
        assert actual_rows==expected_rows,(actual_rows,expected_rows)
        assert section.get('market_sources_table',{}).get('rows'),section
        assert section.get('market_charts'),section
        return metadata
    # Retain attempted content before the real quality gate, including failures.
    # This observer never substitutes calculations, research or rendering.
    from auth import hash_password
    real_delivery = main._prepare_report_delivery
    async def capture_delivery(row, answers):
        save('attempted-report-content.json', json.loads(row['content']))
        save('attempted-report-intake.json', answers)
        report_kind = 'bank-credit' if row['report_type']=='bank_credit_paper' else 'valuation'
        save(f'attempted-{report_kind}-report-content.json', json.loads(row['content']))
        save(f'attempted-{report_kind}-report-intake.json', answers)
        await real_delivery(row, answers)
    main._prepare_report_delivery = capture_delivery
    def expect(response,status=200):
        assert response.status_code==status,(response.request.url.path,response.status_code,response.text[:2000])
        return response.json()
    with TestClient(app) as client:
        # Public registration is intentionally closed in the current product.
        # Bootstrap only the fictional operator in this isolated verification DB,
        # then exercise the regular login and authenticated pilot routes.
        with sqlite3.connect(main.DB_PATH) as db:
            db.execute(
                'insert into users (email,hashed_pw,is_admin) values (?,?,1)',
                ('pilot-verification@example.invalid',hash_password(password)),
            )
            db.commit()
        expect(client.post('/auth/login',data={'email':'pilot-verification@example.invalid','password':password}))
        assert expect(client.get('/auth/me'))['is_admin']==1
        assert client.post('/auth/register',data={'email':'closed@example.invalid','password':'not-used-123'}).status_code==403
        os.environ['ACCOUNTIQ_PILOT_MODE']='true'
        assert client.post('/auth/register',data={'email':'closed@example.invalid','password':'not-used-123'}).status_code==403
        upload=expect(client.post('/wizard/upload',data={'business_name':'SYNTHETIC SAMPLE - Fictional Workshop Ltd'},files=[('files',(p.name,p.read_bytes(),'application/pdf')) for p in files]),201)
        assert upload['demo_mode'] is False
        for doc in upload['document_ids']:
            assert expect(client.get(f'/wizard/document/{doc}/status'))['extraction_status']=='done'
            lines=expect(client.get(f'/wizard/document/{doc}/line-items'))
            if lines['currency'] is None:
                assert lines['currency_confirmation_allowed'],lines
                with sqlite3.connect(main.DB_PATH) as db:
                    raw_source=db.execute(
                        'select raw_provider_response from documents where id=?',(doc,)
                    ).fetchone()[0]
                source_pages=json.loads(raw_source).get('source_pages') or []
                assert re.search(r'\bNZD\b',' '.join(str(page) for page in source_pages)),source_pages
                expect(client.post(
                    f'/wizard/document/{doc}/currency-confirmation',
                    json={'currency':'NZD'},
                ))
                lines=expect(client.get(f'/wizard/document/{doc}/line-items'))
                proof['currency_confirmed_from_explicit_source']=True
            assert lines['currency']=='NZD' and lines['currency_source'] in {
                'source_identified','user_confirmed'
            }, lines
            if lines['unit'] is None:
                assert lines['unit_confirmation_allowed'] is True, lines
                expect(client.post(f'/wizard/document/{doc}/unit-confirmation',json={'unit':'whole'}))
                lines=expect(client.get(f'/wizard/document/{doc}/line-items'))
                assert lines['unit']=='whole' and lines['unit_source']=='user_confirmed', lines
            fx_line=next(
                (item for item in lines['line_items']
                 if item['raw_label']=='Effect of exchange rate changes on cash and cash equivalents'),
                None,
            )
            if scanned_fx_filename and lines['filename']==scanned_fx_filename:
                assert fx_line and fx_line['canonical_key']=='effect_of_exchange_rate_changes',fx_line
                with sqlite3.connect(main.DB_PATH) as db:
                    has_ocr=db.execute(
                        'select has_ocr from documents where id=?',(doc,)
                    ).fetchone()[0]
                assert has_ocr==1,has_ocr
                proof['scanned_fx_effect_source_line_recognized']=True
                save(f'source-{doc}.json',lines)
                continue
            generated_subtotal=next(
                item for item in lines['line_items']
                if item['raw_label']=='Cash generated from operations'
            )
            assert generated_subtotal['canonical_key'] is None
            assert generated_subtotal['mapping_status']=='unmapped'
            assert any(
                item['raw_label']=='Net cash from operating activities'
                and item['canonical_key']=='operating_cashflow'
                for item in lines['line_items']
            )
            if include_scanned_fx_effect:
                assert fx_line is None,fx_line
            else:
                assert fx_line and fx_line['canonical_key']=='effect_of_exchange_rate_changes',fx_line
                proof['fx_effect_source_line_recognized']=True
            proof['cash_generated_intermediate_subtotal_held_for_review']=True
            proof['explicit_net_operating_cash_flow_used']=True
            mappings={
                'Workshop service receipts':'revenue',
                'Long term debt':'long_term_debt',
                'Current portion of long term debt':'short_term_debt',
                'Total current assets':'total_current_assets',
                'Total current liabilities':'total_current_liab',
                'Operating expenses':'operating_expenses',
            }
            chosen=[{'line_index':line['line_index'],'canonical_key':mappings[line['raw_label']]} for line in lines['line_items'] if line['raw_label'] in mappings]
            assert chosen,'Unfamiliar revenue line must be present for explicit review'
            expect(client.post(f'/wizard/document/{doc}/mappings',json={'mappings':chosen}))
            save(f'source-{doc}.json',expect(client.get(f'/wizard/document/{doc}/line-items')))
        if verify_source_transcription:
            # Simulate one OCR transcription error in the isolated synthetic
            # database after real PDF ingestion and classification.
            doc=next(
                doc for doc in upload['document_ids']
                if expect(client.get(f'/wizard/document/{doc}/line-items'))['filename']=='synthetic-accounts-2026.pdf'
            )
            with sqlite3.connect(main.DB_PATH) as db:
                raw=db.execute('SELECT raw_provider_response FROM documents WHERE id=?',(doc,)).fetchone()[0]
                parsed=json.loads(raw)
                for collection in ('rows','line_items'):
                    matches=[item for item in parsed[collection] if item.get('canonical_key')=='gross_profit'
                             and item.get('raw_label')=='Gross profit' and '2026' in item.get('values',{})]
                    assert len(matches)==1,matches
                    assert matches[0]['values']['2026']==720000
                    matches[0]['values']['2026']=710000
                db.execute('UPDATE documents SET raw_provider_response=? WHERE id=?',(json.dumps(parsed),doc))
                changed=db.execute(
                    "UPDATE financial_rows SET value=710000 WHERE document_id=? AND row_key='gross_profit' AND period='2026'",
                    (doc,),
                )
                assert changed.rowcount==1,changed.rowcount
            lines=expect(client.get(f'/wizard/document/{doc}/line-items'))
            candidate=next(item for item in lines['value_review_candidates']
                           if item['label']=='Gross profit' and item['period']=='2026')
            assert candidate['expected_value']==710000,candidate
            expect(client.post(f'/wizard/document/{doc}/value-review',json={
                'row_id':candidate['row_id'],'expected_value':710000,'source_value':720000,
                'reason':'transcription','confirmed_source':True,
            }))
            proof['simulated_source_transcription_corrected']={
                'filename':'synthetic-accounts-2026.pdf','page':candidate['source_page'],
                'period':'2026','extracted':710000,'reviewed':720000,'unit':'NZD whole dollars',
            }
        payload={'company_id':upload['company_id'],'source_document_ids':upload['document_ids']}
        review=expect(client.post('/wizard/financial-review',json=payload)); assert review['unresolved_conflict_ids']
        overrides={}
        for conflict in review['conflicts']:
            source=next(s for s in conflict['sources'] if s['filename']=='synthetic-accounts-2026.pdf')
            overrides[conflict['id']]=source['document_id']
        payload['financial_reconciliation_overrides']=overrides
        review=expect(client.post('/wizard/financial-review',json=payload));save('financial-review.json',review)
        assert not review['unresolved_conflict_ids'] and review['readiness']['valuation_advisory']['ready']
        identity_reviews=review.get('document_identity_review') or []
        assert len(identity_reviews)==len(upload['document_ids']),identity_reviews
        assert all(item['status']=='matched' for item in identity_reviews),identity_reviews
        proof['all_source_documents_match_selected_business']=True
        observed_rows={
            (row['statement'],row['period'],row['row_key']):row['value']
            for row in review['rows']
        }
        expected_row_keys={
            (statement,period,key)
            for statement,periods in source_expectations.items()
            for period,expected_rows in periods.items()
            for key in expected_rows
        }
        observed_row_keys=[
            (row['statement'],row['period'],row['row_key'])
            for row in review['rows']
        ]
        assert (
            len(observed_row_keys)==len(expected_row_keys)
            and set(observed_row_keys)==expected_row_keys
        ),{
            'unexpected':sorted(set(observed_row_keys)-expected_row_keys),
            'missing':sorted(expected_row_keys-set(observed_row_keys)),
            'duplicate_count':len(observed_row_keys)-len(set(observed_row_keys)),
        }
        proof['all_extracted_rows_match_expected_source_keys']=True
        proof['expected_source_period_row_count']=len(expected_row_keys)
        assert len(expected_row_keys)==84,len(expected_row_keys)
        for statement,periods in source_expectations.items():
            for period,expected_rows in periods.items():
                for key,expected_value in expected_rows.items():
                    actual=observed_rows.get((statement,period,key))
                    assert actual is not None and abs(actual-expected_value)<0.01,(
                        statement,period,key,actual,expected_value
                    )
        for period in review['balance_sheet']['periods']:
            statuses={check['name']:check['status'] for check in period['checks']}
            assert statuses.get('Assets = liabilities + equity')=='balanced',statuses
            assert statuses.get('Current-asset components')=='reconciled',statuses
            assert statuses.get('Current-liability components')=='reconciled',statuses
        for period in review['cash_flow']['periods']:
            if include_scanned_fx_effect:
                # A separately uploaded FX schedule cannot establish the same
                # reporting perimeter. Its value is retained without a tie-out.
                assert period['separate_exchange_source'] and not period['checks'],period
                assert period['reported_cash_movement_includes_exchange_effect'] is None,period
            else:
                assert period['checks'] and all(check['status']=='reconciled' for check in period['checks']),period
            classifications={item['key']:item['value'] for item in period['classifications']}
            expected_fx=source_expectations['cf'][period['period']]['effect_of_exchange_rate_changes']
            assert classifications.get('effect_of_exchange_rate_changes')==expected_fx,(period,expected_fx)
            expected_conversion={
                'FY2024':1.7094,
                'FY2025':1.3228,
                'FY2026':1.3625,
            }[period['period']]
            if period['period']=='FY2025':
                # The selected profit is from the later comparative report,
                # while operating cash flow remains in the earlier file.
                selected = {
                    row['row_key']: row.get('document_id') for row in review['rows']
                    if row['period']==period['period'] and row['row_key'] in ('net_profit','operating_cashflow')
                }
                assert selected['net_profit'] != selected['operating_cashflow'],selected
                assert period['operating_cash_conversion_status']=='source_mismatch',period
                assert period['operating_cash_conversion'] is None,period
            else:
                assert period['operating_cash_conversion_status']=='available',period
                assert abs(period['operating_cash_conversion']-expected_conversion)<0.0001,period
            if not include_scanned_fx_effect:
                fx_check=next(check for check in period['checks'] if 'exchange-rate effect' in check['name'].lower())
                assert fx_check['status']=='reconciled',fx_check
        proof['fx_effect_values_and_reconciliations_verified']={
            period['period']:{
                'effect_of_exchange_rate_changes':next(
                    item['value'] for item in period['classifications']
                    if item['key']=='effect_of_exchange_rate_changes'
                ),
                'cash_flow_check':'withheld_separate_source' if include_scanned_fx_effect else next(
                    check['status'] for check in period['checks']
                    if 'exchange-rate effect' in check['name'].lower()
                ),
            }
            for period in review['cash_flow']['periods']
        }
        proof['all_extracted_statement_rows_verified']=True
        proof['cash_conversion_values_and_annual_period_alignment_verified']={
            period['period']:{
                'ratio':period['operating_cash_conversion'],
                'status':period['operating_cash_conversion_status'],
            }
            for period in review['cash_flow']['periods']
        }
        proof['liability_maturity_values_verified']={
            period:{
                'other_current_liab':observed_rows[('bs',period,'other_current_liab')],
                'other_noncurrent_liab':observed_rows[('bs',period,'other_noncurrent_liab')],
            }
            for period in ('FY2024','FY2025','FY2026')
        }
        assert all(
            values=={'other_current_liab':40000.0,'other_noncurrent_liab':20000.0}
            for values in proof['liability_maturity_values_verified'].values()
        ),proof['liability_maturity_values_verified']
        proof['all_balance_sheet_and_cash_flow_checks_verified']=not include_scanned_fx_effect
        if include_scanned_fx_effect:
            proof['separate_fx_reconciliation_withheld_as_expected']=True
        for key,value in [('revenue',1440000),('ebitda',210000),('net_profit',113760),('total_assets',700000),('total_current_assets',340000),('total_current_liab',160000),('short_term_debt',20000),('long_term_debt',120000)]:
            assert any(r['row_key']==key and r['period']=='FY2026' and abs(r['value']-value)<1 for r in review['rows']),(key,value)
        model={item['key']:item for item in review['financial_analysis_model']['metrics']}
        for key,value in [('working_capital',180000),('cash_ratio',0.5),('gross_debt',140000),('net_debt',60000),('gross_debt_to_ebitda',2/3),('operating_plus_investing_cash_flow',105000),('operating_cash_flow_to_ebitda',155000/210000)]:
            actual=model[key]['values']['FY2026']
            assert actual is not None and abs(actual-value)<0.01,(key,actual,value)
        fy26_cashflow=next(item for item in review['cash_flow']['periods'] if item['period']=='FY2026')
        assert next(item for item in fy26_cashflow['classifications'] if item['key']=='net_change_in_cash')['value']==15000
        assert next(
            item for item in fy26_cashflow['classifications']
            if item['key']=='effect_of_exchange_rate_changes'
        )['value']==4000
        assert all(check['status']=='reconciled' for check in fy26_cashflow['checks']),fy26_cashflow
        fy26_balance={
            row['row_key']:row['value']
            for row in review['rows']
            if row['statement']=='bs' and row['period']=='FY2026'
        }
        derived_other_current_assets=(
            fy26_balance['total_current_assets']
            - abs(fy26_balance['cash_and_bank'])
            - abs(fy26_balance['trade_debtors'])
            - abs(fy26_balance['inventory'])
        )
        assert derived_other_current_assets>=0,derived_other_current_assets
        scenario_opening_working_capital=(
            abs(fy26_balance['trade_debtors'])
            + abs(fy26_balance['inventory'])
            + derived_other_current_assets
            - abs(fy26_balance['trade_creditors'])
            - abs(fy26_balance['other_current_liab'])
        )
        assert scenario_opening_working_capital==120000,scenario_opening_working_capital
        scenario_opening_operating_current_assets=(
            abs(fy26_balance['trade_debtors'])
            + abs(fy26_balance['inventory'])
            + derived_other_current_assets
        )
        scenario_opening_operating_current_liabilities=(
            abs(fy26_balance['trade_creditors'])
            + abs(fy26_balance['other_current_liab'])
        )
        assert (
            scenario_opening_operating_current_assets
            - scenario_opening_operating_current_liabilities
            == scenario_opening_working_capital
        ),(scenario_opening_operating_current_assets,
           scenario_opening_operating_current_liabilities,
           scenario_opening_working_capital)
        scenario_payload={
            'minimum_cash_reserve':150000.25,
            'monthly_cash_timing_schedule':[
                {activity:[833]*11+[837] for activity in ('operations','investing','financing')}
                for _ in range(3)
            ],
            'base':{
                'revenue':1440000,
                'ebitda':210000,
                'cash':80000,
                'debt':140000,
                'operating_working_capital':scenario_opening_working_capital,
                'total_assets':fy26_balance['total_assets'],
                'total_liabilities':fy26_balance['total_liabilities'],
                'equity':(
                    fy26_balance['shareholders_equity']
                    - scenario_opening_balance_difference_nzd
                ),
                'fixed_assets':fy26_balance['fixed_assets_net'],
                'operating_current_assets':scenario_opening_operating_current_assets,
                'operating_current_liabilities':scenario_opening_operating_current_liabilities,
                'currency':'NZD',
                'pnl_period':'Year ended 31 March 2026',
                'balance_sheet_period':'As at 31 March 2026',
            },
            'assumptions':{
                'revenue_growth_pct':5,
                'ebitda_margin_pct':210000/1440000*100,
                'depreciation_pct':40000/1440000*100,
                'cash_tax_rate_pct':28,
                'capex_pct':3,
                'operating_working_capital_pct':scenario_opening_working_capital/1440000*100,
                'operating_current_assets_pct':scenario_opening_operating_current_assets/1440000*100,
                'operating_current_liabilities_pct':scenario_opening_operating_current_liabilities/1440000*100,
                'interest_rate_pct':8.5,
                'annual_principal_repayment':20000,
            },
            'downside_sensitivity':{
                'revenue_growth_reduction_pp':5,
                'ebitda_margin_reduction_pp':2,
                'interest_rate_increase_pp':2,
            },
        }
        funding_case = scenario_funding_case or scenario_year_specific_funding
        if scenario_year_specific_tax_interest:
            assumptions = scenario_payload['assumptions']
            scenario_payload['tax_interest_schedule'] = [
                {key: assumptions.pop(key) for key in ('cash_tax_rate_pct', 'interest_rate_pct')},
                {'cash_tax_rate_pct': 25, 'interest_rate_pct': 10},
                {'cash_tax_rate_pct': 20, 'interest_rate_pct': 12},
            ]
        if scenario_year_specific_operations:
            assumptions = scenario_payload['assumptions']
            scenario_payload['operating_schedule'] = [
                {key: assumptions.pop(key) for key in ('revenue_growth_pct', 'ebitda_margin_pct', 'capex_pct')},
                {'revenue_growth_pct': -5, 'ebitda_margin_pct': 16, 'capex_pct': 0},
                {'revenue_growth_pct': 12, 'ebitda_margin_pct': 18, 'capex_pct': 8},
            ]
        if scenario_year_specific_funding:
            scenario_payload['funding_schedule'] = [
                {'new_borrowing': 60000, 'owner_capital_contributions': 25000},
                {'new_borrowing': 0, 'owner_capital_contributions': 0},
                {'new_borrowing': 10000, 'owner_capital_contributions': 5000},
            ]
        elif scenario_funding_case:
            scenario_payload['assumptions'].update({
                'annual_new_borrowing':60000,
                'annual_owner_capital_contributions':25000,
            })
        if scenario_year_specific_repayments:
            del scenario_payload['assumptions']['annual_principal_repayment']
            scenario_payload['repayment_schedule'] = [
                {'principal_repayment': 20000, 'owner_distributions': 0},
                {'principal_repayment': 0, 'owner_distributions': 10000},
                {'principal_repayment': 40000, 'owner_distributions': 15000},
            ]
        if scenario_year_specific_working_capital:
            assumptions = scenario_payload['assumptions']
            scenario_payload['working_capital_schedule'] = [
                {key: assumptions.pop(key) for key in ('operating_current_assets_pct', 'operating_current_liabilities_pct')},
                {'operating_current_assets_pct': 20, 'operating_current_liabilities_pct': 9},
                {'operating_current_assets_pct': 22, 'operating_current_liabilities_pct': 11},
            ]
            del assumptions['operating_working_capital_pct']
        funding_cash_change = 83164 if funding_case else 0
        funding_downside_cash_change = 82732 if funding_case else 0
        funding_debt = 60000 if funding_case else 0
        funding_equity_change = 23164 if funding_case else 0
        funding_downside_equity_change = 22732 if funding_case else 0
        scenario=expect(client.post('/wizard/financial-scenario',json=scenario_payload))
        for case in (scenario, scenario['downside_sensitivity']['result']):
            reserve = case['cash_reserve']
            assert reserve['minimum_cash_reserve'] == scenario_payload['minimum_cash_reserve']
            for year, projection in zip(reserve['years'], case['projections'], strict=True):
                headroom = projection['closing_cash'] - reserve['minimum_cash_reserve']
                assert abs(year['year_end_headroom'] - headroom) < 0.011
                assert abs(year['year_end_reserve_gap'] - max(0, -headroom)) < 0.011
            if case.get('monthly_cash_timing'):
                for year, timing in zip(reserve['years'], case['monthly_cash_timing'], strict=True):
                    if timing['status'] == 'available':
                        first = next((month['month'] for month in timing['months']
                                      if Decimal(str(month['closing'])) + Decimal('0.005')
                                      <= Decimal(str(reserve['minimum_cash_reserve']))), None)
                        assert year['first_month_below_reserve'] == first
        proof['scenario_cash_reserve_verified'] = True
        proof['scenario_opening_balance_difference_nzd']=scenario_opening_balance_difference_nzd
        proof['scenario_funding_case']=scenario_funding_case
        proof['scenario_year_specific_funding']=scenario_year_specific_funding
        proof['scenario_year_specific_operations']=scenario_year_specific_operations
        proof['scenario_year_specific_repayments']=scenario_year_specific_repayments
        proof['scenario_year_specific_working_capital']=scenario_year_specific_working_capital
        proof['scenario_year_specific_tax_interest']=scenario_year_specific_tax_interest
        if scenario_year_specific_tax_interest:
            for case, increase in ((scenario, 0), (scenario['downside_sensitivity']['result'], 2)):
                for row, rates in zip(case['projections'], scenario_payload['tax_interest_schedule'], strict=True):
                    average_debt = (row['opening_interest_bearing_debt'] + row['closing_interest_bearing_debt']) / 2
                    assert abs(row['interest'] - average_debt * (rates['interest_rate_pct'] + increase) / 100) < 0.02
                    assert abs(row['estimated_cash_tax'] - max(row['profit_before_tax'], 0) * rates['cash_tax_rate_pct'] / 100) < 0.02
        if scenario_year_specific_working_capital:
            for case in (scenario, scenario['downside_sensitivity']['result']):
                opening_wc = scenario_opening_working_capital
                for row, (asset_pct, liability_pct) in zip(case['projections'][1:], ((20, 9), (22, 11)), strict=True):
                    assets = row['revenue'] * asset_pct / 100
                    liabilities = row['revenue'] * liability_pct / 100
                    assert abs(row['closing_operating_current_assets'] - assets) < 0.01
                    assert abs(row['closing_operating_current_liabilities'] - liabilities) < 0.01
                    assert abs(row['closing_operating_working_capital'] - (assets - liabilities)) < 0.01
                for row in case['projections']:
                    assert abs(row['change_in_operating_working_capital'] -
                               (row['closing_operating_working_capital'] - opening_wc)) < 0.01
                    opening_wc = row['closing_operating_working_capital']
        if scenario_year_specific_operations:
            assert [row['revenue'] for row in scenario['projections']] == [1512000, 1436400, 1608768]
            assert [row['ebitda'] for row in scenario['projections']] == [220500, 229824, 289578.24]
            assert [row['capital_expenditure'] for row in scenario['projections']] == [45360, 0, 128701.44]
            assert [row['revenue'] for row in scenario['downside_sensitivity']['result']['projections']] == [1440000, 1296000, 1386720]
        if scenario_year_specific_funding:
            projections = scenario['projections']
            assert [row['new_borrowing'] for row in projections] == [60000, 0, 10000]
            assert [row['owner_capital_contributions'] for row in projections] == [25000, 0, 5000]
            if scenario_year_specific_repayments:
                assert [row['closing_interest_bearing_debt'] for row in projections] == [180000, 180000, 150000]
                if not scenario_year_specific_tax_interest:
                    assert [row['interest'] for row in projections] == [13600, 15300, 14025]
            else:
                assert [row['closing_interest_bearing_debt'] for row in projections] == [180000, 160000, 150000]
                if not scenario_year_specific_tax_interest:
                    assert [row['interest'] for row in projections] == [13600, 14450, 13175]
        if scenario_year_specific_repayments:
            for case in (scenario, scenario['downside_sensitivity']['result']):
                opening_debt = 140000
                for year, (row, requested, distribution) in enumerate(zip(case['projections'], (20000, 0, 40000), (0, 10000, 15000), strict=True)):
                    assert row['opening_interest_bearing_debt'] == opening_debt
                    assert row['principal_repayment'] == min(opening_debt, requested)
                    assert row['owner_distributions'] == distribution
                    closing_debt = opening_debt + row['new_borrowing'] - min(opening_debt, requested)
                    assert row['closing_interest_bearing_debt'] == closing_debt
                    base_rate = scenario_payload['tax_interest_schedule'][year]['interest_rate_pct'] if scenario_year_specific_tax_interest else 8.5
                    rate = (base_rate + (2 if case is not scenario else 0)) / 100
                    assert abs(row['interest'] - (opening_debt + closing_debt) / 2 * rate) < 0.01
                    opening_debt = closing_debt
        expected_balance_status=(
            'within_review_tolerance'
            if scenario_opening_balance_difference_nzd>1
            else 'balanced'
        )
        save('financial-scenario.json',scenario)
        assert len(scenario['projections'])==3,scenario
        expected_forecast_labels=[
            'Year ending 31 March 2027',
            'Year ending 31 March 2028',
            'Year ending 31 March 2029',
        ]
        assert [item['period_label'] for item in scenario['projections']]==expected_forecast_labels
        year1=scenario['projections'][0]
        for key,value in [
            ('revenue',1512000),
            ('ebitda',220500),
            ('closing_operating_working_capital',126000),
            ('closing_interest_bearing_debt',120000+funding_debt),
            ('closing_cash',171204+funding_cash_change),
            ('cash_available_to_debt_service_coverage',122968/33600 if funding_case else 122254/31050),
        ]:
            assert abs(year1[key]-value)<0.01,(key,year1[key],value)
        assert not scenario['alerts'],scenario['alerts']
        assert any('not a complete set of prospective financial statements' in warning
                   for warning in scenario['warnings'])
        balance_sheet_scenario=scenario['balance_sheet_projection']
        assert balance_sheet_scenario['available'],balance_sheet_scenario
        assert [item['period_label'] for item in balance_sheet_scenario['projections']]==expected_forecast_labels
        year1_balance=balance_sheet_scenario['projections'][0]
        for key,value in [
            ('closing_cash',171204+funding_cash_change),
            ('closing_operating_current_assets',273000),
            ('closing_operating_current_liabilities',147000),
            ('closing_fixed_assets',363360),
            ('total_assets',807564+funding_cash_change),
            ('total_liabilities',287000+funding_debt),
            ('closing_equity',520564+funding_equity_change-scenario_opening_balance_difference_nzd),
            ('total_liabilities_and_equity',807564+funding_cash_change-scenario_opening_balance_difference_nzd),
            ('balance_check',scenario_opening_balance_difference_nzd),
        ]:
            assert abs(year1_balance[key]-value)<0.01,(key,year1_balance[key],value)
        assert all(item['status']==expected_balance_status for item in balance_sheet_scenario['projections'])
        if expected_balance_status=='within_review_tolerance':
            assert any(
                'opening balance sheet differs by' in warning
                and 'review tolerance' in warning
                for warning in scenario['warnings']
            ),scenario['warnings']
        downside_comparison=scenario['downside_sensitivity']
        downside_result=downside_comparison['result']
        assert downside_comparison['changes']=={
            'revenue_growth_percentage_points':-5,
            'ebitda_margin_percentage_points':-2,
            'interest_rate_percentage_points':2,
        },downside_comparison['changes']
        downside_projections=downside_result['projections']
        assert len(downside_projections)==3,downside_result
        assert [item['period_label'] for item in downside_projections]==expected_forecast_labels
        downside_year1=downside_projections[0]
        for key,value in [
            ('revenue',1440000),
            ('ebitda',181200),
            ('interest',16800 if funding_case else 13650),
            ('closing_cash',148636+funding_downside_cash_change),
            ('closing_interest_bearing_debt',120000+funding_debt),
            ('cash_available_for_debt_service',103168 if funding_case else 102286),
            ('cash_available_to_debt_service_coverage',103168/36800 if funding_case else 102286/33650),
        ]:
            assert abs(downside_year1[key]-value)<0.01,(key,downside_year1[key],value)
        downside_balance=downside_result['balance_sheet_projection']
        assert downside_balance['available'],downside_balance
        assert [item['period_label'] for item in downside_balance['projections']]==expected_forecast_labels
        downside_year1_balance=downside_balance['projections'][0]
        for key,value in [
            ('closing_cash',148636+funding_downside_cash_change),
            ('closing_operating_current_assets',260000),
            ('closing_operating_current_liabilities',140000),
            ('closing_fixed_assets',363200),
            ('total_assets',771836+funding_downside_cash_change),
            ('total_liabilities',280000+funding_debt),
            ('closing_equity',491836+funding_downside_equity_change-scenario_opening_balance_difference_nzd),
            ('total_liabilities_and_equity',771836+funding_downside_cash_change-scenario_opening_balance_difference_nzd),
            ('balance_check',scenario_opening_balance_difference_nzd),
        ]:
            assert abs(downside_year1_balance[key]-value)<0.01,(
                key,downside_year1_balance[key],value
            )
        assert all(item['status']==expected_balance_status for item in downside_balance['projections'])
        for base_projection,stress_projection in zip(
            scenario['projections'],downside_projections,strict=True
        ):
            assert stress_projection['revenue']<=base_projection['revenue']
            assert stress_projection['ebitda']<=base_projection['ebitda']
            assert stress_projection['interest']>=base_projection['interest']
            assert stress_projection['closing_interest_bearing_debt']==base_projection[
                'closing_interest_bearing_debt'
            ]
            assert stress_projection['closing_cash']<=base_projection['closing_cash']
            assert stress_projection['cash_available_for_debt_service']<=base_projection[
                'cash_available_for_debt_service'
            ]
        intake={
            'valuation_purpose':'understand_value',
            'owner_dependency':'unknown',
            'customer_concentration':'unknown',
            'revenue_quality':'unknown',
            'revenue_outlook':'not_sure',
            'normalisations':[],
            'operations_and_services':'Fictional passenger-vehicle collision repair and panel beating services.',
            'debt_override':140000,
            'cash_override':80000,
            'valuation_date':valuation_date,
            'source_information':'Fictional verification only; opening cash and debt are read from the uploaded FY2026 synthetic balance sheet.',
            'private_context':'Entirely fictional application verification. No real client, approved engagement or professional review. Do not rely on the illustrated valuation.',
            'reviewed_business_profile':'Saved business profile (version 1): Fictional workshop services and management cover.',
            'public_source_urls':[],
            'public_source_unavailable':True,
        }
        if valuation_industry:
            intake['damodaran_industry']=valuation_industry
            if industry_rationale:
                intake['damodaran_industry_rationale']=industry_rationale
        if verify_financed_valuation:
            intake['valuation_financing']={
                'basis':'market_value_financed', 'target_de_pct':40, 'cost_of_debt_pct':8,
                'tax_pct':25, 'source':'Fictional target market values, lender quote and forecast tax assumption.',
                'as_of':'2026-11-01', 'confirmed':True,
            }
        if verify_valuation_working_capital:
            intake['valuation_working_capital']={
                'ratio_pct':15.25, 'source':'Fictional operating balance budget reviewed for forecast.',
                'as_of':'2026-11-01', 'confirmed':True,
            }
        job=expect(client.post('/wizard/report/generate',json={
            **payload,
            'report_type':'valuation_advisory',
            'intake_answers':intake,
            'financial_scenario':{
                'include_in_report':True,
                'calculation_payload':scenario_payload,
            },
        }),201)
        report_id=job['report_id']; base=f'/admin/pilot/reports/{report_id}'
        status=expect(client.get(f'/wizard/report/{report_id}/status'));save('generation-status.json',status)
        assert status['status']=='done' and status['delivery_status']=='awaiting_review',status
        for suffix in ('view','pdf'): assert client.get(f'/wizard/report/{report_id}/{suffix}').status_code==403
        preview=client.get(base+'/pdf');assert preview.status_code==200,preview.text[:2000]
        (out/'operator-preview.pdf').write_bytes(preview.content)
        with pdfplumber.open(out/'operator-preview.pdf') as pdf:
            assert all('UNRELEASED OPERATOR PREVIEW' in (p.extract_text() or '') for p in pdf.pages)
            preview_text='\n'.join(p.extract_text() or '' for p in pdf.pages)
            assert 'Depreciation and amortisation' in ' '.join(preview_text.split())
            assert 'Operating cash reserve headroom' in preview_text and 'NZD 150,000.25' in preview_text
            if verify_valuation_working_capital:
                assert 'Fictional operating balance budget reviewed for forecast.' in re.sub(r'\s+', ' ', preview_text)
                assert '2026-11-01' in preview_text
            if verify_source_transcription:
                assert 'Source transcription limitation:' in preview_text
            if scenario_year_specific_tax_interest:
                assert 'Forecast year 3 cash tax rate' in preview_text and '20.00%' in preview_text
                assert 'Forecast year 3 interest rate' in preview_text and '12.00%' in preview_text
            assert 'Management Financial Scenario (Illustrative)' in preview_text
            if scenario_year_specific_operations:
                assert 'Forecast year 2 revenue growth' in preview_text and '-5.00%' in preview_text
            if scenario_year_specific_repayments:
                assert 'Forecast year 3 requested principal repayment' in preview_text and 'NZD 40,000' in preview_text
            if scenario_year_specific_working_capital:
                assert 'Forecast year 2 operating current assets / revenue' in preview_text and '20.00%' in preview_text
            assert 'NZD 1,512,000' in preview_text
            assert 'Balance-check status' in preview_text
            assert 'Balance-check difference' in preview_text
            assert 'Balance-check tolerance' in preview_text
            if expected_balance_status=='within_review_tolerance':
                assert 'within review tolerance' in preview_text
                assert 'NZD 3,000' in preview_text
        detail=expect(client.get(base))
        body={'fingerprint':detail['report']['fingerprint'],'summary_fingerprint':'0'*64,'checks':dict.fromkeys(CHECKS,True),
              'note':'AUTOMATED SYNTHETIC VERIFICATION ONLY. No professional client approval. Accounts and assumptions are entirely fictional; the missing client inputs and exit-readiness follow-ups are disclosed.'}
        assert client.post(base+'/release',json=body).status_code==409
        expect(client.post(base+'/payment',json={'status':'waived','reference':'SYNTHETIC-VERIFICATION-NO-FEE','amount_minor':0,'note':'Authorised software verification fixture only. No invoice, client payment, or revenue is represented.'}))
        assert client.post(base+'/release',json=body).status_code==409
        summary={
            'purpose':'Fictional internal valuation review.',
            'reviewer':'Synthetic reviewer',
            'evidence':'The fictional accounts support an indicative range with stated limitations.',
            'issues':['Customer concentration needs verification.','Owner remuneration needs review.',
                      'Forecast assumptions remain uncertain.'],
            'actions':[{'action':f'Obtain schedule {n}','reason':'Confirm the source assumptions.',
                        'owner_timing':'Owner next month'} for n in range(1,4)],
            'conversation':'Arrange a review discussion after checking the source.',
        }
        saved_summary=expect(client.post(base+'/client-summary',json={
            'fingerprint':body['fingerprint'],'summary':summary,
        }))
        body['summary_fingerprint']=saved_summary['summary_fingerprint']
        expect(client.post(base+'/release',json=body))
        summary_pdf=client.get(base+'/released-client-summary')
        assert summary_pdf.status_code==200 and summary_pdf.content.startswith(b'%PDF')
        (out/'pilot-synthetic-client-summary.pdf').write_bytes(summary_pdf.content)
        with pdfplumber.open(out/'pilot-synthetic-client-summary.pdf') as doc:
            summary_text=' '.join(page.extract_text() or '' for page in doc.pages)
            assert 'Customer concentration needs verification.' in summary_text
            assert 'Practical next steps' in summary_text
        proof['reviewed_client_summary_release_verified']=True
        html=client.get(f'/wizard/report/{report_id}/view');assert html.status_code==200
        assert 'Historical financial movements' in html.text
        assert 'Fictional workshop services and management cover.' in html.text
        assert 'Why closing cash differs' in html.text
        assert 'Depreciation and amortisation' in html.text
        if verify_valuation_working_capital:
            assert 'Fictional operating balance budget reviewed for forecast.' in html.text
            assert 'Adviser estimate as at 2026-11-01' in html.text
        if verify_source_transcription:
            assert 'Source transcription limitation:' in html.text
        if valuation_industry:
            assert 'selection has not been independently verified' in html.text
            if industry_rationale:
                from html import escape
                assert escape(industry_rationale) in html.text
        assert 'Management Financial Scenario (Illustrative)' in html.text
        assert 'Operating cash reserve headroom' in html.text and 'NZD 150,000.25' in html.text
        if scenario_year_specific_operations:
            assert 'Forecast year 2 revenue growth' in html.text and '-5.00%' in html.text
            assert 'Forecast year 3 capital expenditure / revenue' in html.text and '8.00%' in html.text
        if scenario_year_specific_repayments:
            assert 'Forecast year 3 requested principal repayment' in html.text and 'NZD 40,000' in html.text
        if scenario_year_specific_working_capital:
            assert 'Forecast year 2 operating current assets / revenue' in html.text and '20.00%' in html.text
            assert 'Closing operating current liabilities' in html.text
        assert 'NZD 1,512,000' in html.text
        assert 'Balance-check status' in html.text
        assert 'Balance-check difference' in html.text
        assert 'Balance-check tolerance' in html.text
        if funding_case:
            assert 'New borrowing received' in html.text and 'NZD 60,000' in html.text
            assert 'Owner capital contributions received' in html.text and 'NZD 25,000' in html.text
        if expected_balance_status=='within_review_tolerance':
            assert 'within review tolerance' in html.text
            assert 'NZD 3,000' in html.text
        pdf=client.get(base+'/released-pdf');assert pdf.status_code==200,pdf.text[:1000]
        (out/'pilot-synthetic-sample.pdf').write_bytes(pdf.content);(out/'pilot-synthetic-sample.html').write_text(html.text)
        with pdfplumber.open(out/'pilot-synthetic-sample.pdf') as doc:
            proof['pdf_pages']=len(doc.pages)
            assert all('SYNTHETIC SAMPLE' in (p.extract_text() or '') for p in doc.pages)
            assert all('UNRELEASED OPERATOR PREVIEW' not in (p.extract_text() or '') for p in doc.pages)
            released_text='\n'.join(p.extract_text() or '' for p in doc.pages)
            assert 'Fictional workshop services and management cover.' in re.sub(r'\s+', ' ', released_text)
            assert 'Historical financial movements' in released_text
            assert 'Why closing cash differs' in released_text
            assert 'Operating cash reserve headroom' in released_text and 'NZD 150,000.25' in released_text
            if verify_valuation_working_capital:
                assert 'Fictional operating balance budget reviewed for forecast.' in re.sub(r'\s+', ' ', released_text)
                assert '2026-11-01' in released_text
            if verify_source_transcription:
                assert 'Source transcription limitation:' in released_text
            if scenario_year_specific_tax_interest:
                assert 'Forecast year 3 cash tax rate' in released_text and '20.00%' in released_text
                assert 'Forecast year 3 interest rate' in released_text and '12.00%' in released_text
            if scenario_year_specific_operations:
                assert 'Forecast year 2 revenue growth' in released_text and '-5.00%' in released_text
                assert 'Forecast year 3 capital expenditure / revenue' in released_text and '8.00%' in released_text
            if scenario_year_specific_repayments:
                assert 'Forecast year 3 requested principal repayment' in released_text and 'NZD 40,000' in released_text
            if scenario_year_specific_working_capital:
                assert 'Forecast year 2 operating current assets / revenue' in released_text and '20.00%' in released_text
            assert 'Balance-check status' in released_text
            if valuation_industry:
                compact_text=re.sub(r'\s+', ' ', released_text)
                assert 'selection has not been independently verified' in compact_text
                if industry_rationale:
                    assert re.sub(r'\s+', ' ', industry_rationale) in compact_text
            assert 'Balance-check difference' in released_text
            assert 'Balance-check tolerance' in released_text
            if funding_case:
                assert 'New borrowing received' in released_text and 'NZD 60,000' in released_text
                assert 'Owner capital contributions received' in released_text and 'NZD 25,000' in released_text
            if expected_balance_status=='within_review_tolerance':
                assert 'within review tolerance' in released_text
                assert 'NZD 3,000' in released_text
        expect(client.post(base+'/delivered',json={
            'note':'SIMULATED delivery record for automated verification. No recipient was contacted and no files were sent.',
            'fingerprint':body['fingerprint'], 'summary_fingerprint':body['summary_fingerprint'],
        }))
        proof.update(status='passed',report_id=report_id,upload=upload,conflicts_resolved=len(overrides),regular_download_blocked_before_release=True,unpaid_release_blocked=True,watermark_verified=True)
        save('review-history.json',expect(client.get(base)))
        with sqlite3.connect(out/'data/accountiq.db') as db:
            row=db.execute('select content,research_evidence from reports where id=?',(report_id,)).fetchone()
            valuation_content=json.loads(row[0])
            assert 'Fictional workshop services and management cover.' in valuation_content['business_overview']
            schedule = {entry[0]: entry[1:] for entry in valuation_content['dcf_analysis']['cash_flow_schedule']['rows']}
            def displayed_amount(value):
                text = str(value).replace('$', '').replace(',', '').strip()
                return -float(text[1:-1]) if text.startswith('(') and text.endswith(')') else float(text)
            for ebitda, depreciation, ebit, tax, capex, working_capital, fcff in zip(*(
                map(displayed_amount, schedule[key]) for key in (
                    'EBITDA', 'Depreciation and amortisation', 'EBIT', 'Tax', 'Maintenance capex',
                    'Change in operating working capital', 'Free cash flow to firm'
                )
            ), strict=True):
                assert abs(ebitda - depreciation - ebit) <= 2
                assert abs(ebit - tax + depreciation - capex - working_capital - fcff) <= 3
            proof['forecast_depreciation_bridge_verified'] = True
            if valuation_industry:
                research=json.loads(row[1])
                beta=research['private_beta']
                rates=research['private_discount']
                assert beta['industry']==valuation_industry
                assert beta['selection_method']=='user-selected published industry'
                assert beta['user_selection_rationale']==(industry_rationale or '')
                for case, direction in [('high',-1),('mid',0),('low',1)]:
                    expected_beta=beta['total_unlevered_beta'] + direction * min(.15,beta['total_unlevered_beta']/2)
                    levered_beta=expected_beta * (1 + .75 * .4) if verify_financed_valuation else expected_beta
                    cost_equity=research['risk_free_rate'] + levered_beta * research['erp'] + direction * .25
                    expected_rate=(cost_equity / 1.4 + 8 * .75 * .4 / 1.4
                                   if verify_financed_valuation else cost_equity)
                    assert abs(rates['valuation_scenarios'][case]['total_unlevered_beta']-expected_beta)<1e-9
                    assert abs(rates['valuation_scenarios'][case]['total_levered_beta']-levered_beta)<1e-9
                    assert abs(rates['valuation_scenarios'][case]['discount_rate_pct']-expected_rate)<1e-9
                narrative=valuation_content['wacc_assumptions']['narrative']
                assert 'selection has not been independently verified' in narrative
                if industry_rationale:
                    assert industry_rationale in narrative
                assert 'A reviewer selected' not in narrative
                # Independently discount the report's rounded cash-flow schedule.
                # Allow a few dollars for display rounding across five years.
                def report_amount(value):
                    text=str(value).replace('$','').replace(',','').strip()
                    return -float(text[1:-1]) if text.startswith('(') and text.endswith(')') else float(text)
                dcf=valuation_content['dcf_analysis']
                schedule={row[0]:row[1:] for row in dcf['cash_flow_schedule']['rows']}
                if verify_financed_valuation:
                    assert rates['basis']=='market_value_weighted_wacc'
                    assert rates['tax_rate']==.25 and rates['financing_evidence']['as_of']=='2026-11-01'
                    assert 'Fictional target market values' in narrative and 'not been independently verified' in narrative
                    for ebit,tax in zip(schedule['EBIT'],schedule['Tax'],strict=True):
                        assert abs(report_amount(tax)-max(report_amount(ebit),0)*.25)<=1
                    proof['financed_valuation_verified']={
                        'target_de_pct':40,'cost_of_debt_pct':8,'tax_pct':25,
                        'source_disclosed':True,'forecast_tax_and_wacc_tied':True,
                    }
                terminal={row[0]:row[1] for row in dcf['terminal_cash_flow_schedule']['rows']}
                dcf_table={row[0]:row[1:] for row in dcf['table']['rows']}
                rate=rates['valuation_scenarios']['mid']['discount_rate_pct']/100
                growth=float(dcf_table['Terminal growth'][1].rstrip('%'))/100
                valuation_assumptions={
                    row[0]:row[1:] for row in valuation_content['valuation_assumptions']['table']['rows']
                }
                terminal_reinvestment_basis=valuation_assumptions['Terminal growth reinvestment'][0]
                assert 'discount-rate hurdle' in terminal_reinvestment_basis
                assert 'review required' in terminal_reinvestment_basis
                assert 'growth-reinvestment return hurdle' in valuation_content['dcf_analysis']['narrative']
                terminal_nopat=report_amount(terminal['Net operating profit after tax'])
                terminal_fcff=report_amount(terminal['Free cash flow to firm'])
                terminal_net_reinvestment=report_amount(terminal['Net reinvestment'])
                assert abs(terminal_net_reinvestment - (terminal_nopat-terminal_fcff)) <= 2
                assert terminal_net_reinvestment >= report_amount(terminal['Target net reinvestment'])-1
                assert report_amount(terminal['Total capital expenditure']) >= report_amount(terminal['Maintenance capex floor'])-1
                if verify_valuation_working_capital:
                    previous_revenue=report_amount(dcf_table['Base revenue'][1])
                    for revenue, change in zip(schedule['Revenue'], schedule['Change in operating working capital'], strict=True):
                        current_revenue=report_amount(revenue)
                        assert abs(report_amount(change)-(current_revenue-previous_revenue)*.1525)<=1
                        previous_revenue=current_revenue
                    assert abs(report_amount(terminal['Additional operating working capital'])-previous_revenue*growth*.1525)<=1
                    trail={row[0]:row[1:] for row in valuation_content['valuation_assumptions']['table']['rows']}
                    assert trail['Operating working capital ratio'][0]=='15.25%'
                    assert 'Fictional operating balance budget reviewed for forecast.' in trail['Operating working capital ratio'][1]
                    assert '2026-11-01' in trail['Operating working capital ratio'][1]
                    assert dcf_table['Working-capital source period'][1]=='Adviser estimate as at 2026-11-01'
                    sensitivity=valuation_content['sensitivity_and_risks']['table']['rows']
                    base_row=next(row for row in sensitivity if '- base' in row[0])
                    assert abs(report_amount(base_row[2])-report_amount(dcf_table['Indicated equity value after marketability discount'][1]))<=1
                    proof['valuation_working_capital_verified']={
                        'ratio_pct':15.25,'source_and_date_disclosed':True,
                        'forecast_and_terminal_changes_tied':True,'base_sensitivity_tied':True,
                    }
                cashflows=[report_amount(value) for value in schedule['Free cash flow to firm']]
                expected_ev=sum(value/(1+rate)**year for year,value in enumerate(cashflows,1))
                expected_ev+=terminal_fcff/(rate-growth)/(1+rate)**len(cashflows)
                assert abs(report_amount(dcf_table['Enterprise value'][1])-expected_ev)<5
                assert abs(report_amount(dcf_table['Equity value before marketability discount'][1]) - (
                    report_amount(dcf_table['Enterprise value'][1])+report_amount(dcf_table['Less: net debt'][1])
                    +report_amount(dcf_table['Add: surplus assets'][1])
                ))<=1
                assert abs(report_amount(dcf_table['Indicated equity value after marketability discount'][1]) - (
                    report_amount(dcf_table['Equity value before marketability discount'][1])
                    -report_amount(dcf_table['Marketability discount amount'][1])
                ))<=1
                proof['terminal_growth_reinvestment_verified']={
                    'basis':terminal_reinvestment_basis,
                    'growth_funded_from_terminal_nopat':True,
                    'maintenance_capex_floor_preserved':True,
                    'terminal_fcff_reconciles_to_nopat_less_net_reinvestment':True,
                    'calculated_values_match_reported_terminal_schedule':True,
                }
                multiples=valuation_content['multiples_crosscheck']['table']
                multiple_rows={row[0]:row[1:] for row in multiples['rows']}
                for multiple,ebitda,ev in zip(multiple_rows['EV/EBITDA multiple'],multiple_rows['Normalised EBITDA'],
                                               multiple_rows['Indicated enterprise value'],strict=True):
                    assert abs(float(multiple.rstrip('x'))*report_amount(ebitda)-report_amount(ev))<=1
                proof['selected_industry_disclosure']={
                    'industry':beta['industry'], 'source_date':beta['as_of_date'],
                    'source_cell':beta['source_provenance']['beta']['cells']['total_unlevered_beta'],
                    'total_unlevered_beta':beta['total_unlevered_beta'],
                    'mid_discount_rate_pct':rates['valuation_scenarios']['mid']['discount_rate_pct'],
                    'user_reason_preserved':bool(industry_rationale),
                    'independent_review_claimed':False,
                    'scenario_rates_dcf_equity_bridge_and_multiples_tied':True,
                }
            scenario_appendix=valuation_content.get('financial_scenario_appendix')
            assert scenario_appendix['cash_reserve_basis_table']['rows'][0][1] == 'NZD 150,000.25'
            assert isinstance(scenario_appendix,dict),scenario_appendix
            appendix_income_rows={item[0]:item for item in scenario_appendix['income_scenario_table']['rows']}
            assert appendix_income_rows['Revenue'][1:]==[
                f"NZD {item['revenue']:,.0f}" for item in scenario['projections']
            ],appendix_income_rows['Revenue']
            assert appendix_income_rows['EBITDA'][1:]==[
                f"NZD {item['ebitda']:,.0f}" for item in scenario['projections']
            ],appendix_income_rows['EBITDA']
            assert len(scenario_appendix['downside_sensitivity_scenario_table']['rows'])==18
            assert len(scenario_appendix['downside_cash_difference_table']['rows'])==6
            proof['valuation_scenario_debt_rollforward_verified']=verify_scenario_debt_rollforward(
                scenario_appendix,scenario['projections']
            )
            balance_sheet_rows = {
                item[0]: item
                for item in scenario_appendix['selected_balance_sheet_scenario_table']['rows']
            }
            balance_projections = scenario['balance_sheet_projection']['projections']
            assert balance_sheet_rows['Balance-check status'][1:]==[
                item['status'].replace('_',' ')
                for item in balance_projections
            ]
            assert balance_sheet_rows['Balance-check difference'][1:]==[
                scenario_check_amount(item['balance_check'])
                for item in balance_projections
            ]
            assert balance_sheet_rows['Balance-check tolerance'][1:]==[
                scenario_check_amount(item['balance_tolerance'])
                for item in balance_projections
            ]
            assert '_financial_scenario_appendix_input' not in row[0]
            attempted_intake=json.loads((out/'attempted-report-intake.json').read_text())
            assert '_financial_scenario_appendix_input' not in attempted_intake
            proof['report_scenario_appendix_verified']={
                'server_recomputed':True,
                'base_projections_match':True,
                'downside_rows':len(scenario_appendix['downside_sensitivity_scenario_table']['rows']),
                'balance_sheet_checks_match':True,
                'balance_sheet_status_and_tolerances_match':True,
                'rendered_in_html_and_pdf':True,
                'private_inputs_removed_from_report_context':True,
            }
            valuation_market=verify_market_context(valuation_content,'market_position')
            proof['valuation_market_snapshot_verified']=valuation_market
            valuation_financial=valuation_content['financial_performance']['table']
            movement = valuation_content['financial_performance'].get('historical_movement_table')
            assert movement and any(row[0] == 'Cash and bank' and row[3] == 'NZD 15,000.00'
                                    for row in movement['rows']), movement
            assert any(row[0] == 'Revenue' and row[3] == 'NZD 90,000.00' for row in movement['rows']), movement
            assert any(row[0] == 'Reported EBITDA' and row[3] == 'NZD 35,000.00' for row in movement['rows']), movement
            valuation_financial_rows={item[0]:item for item in valuation_financial['rows']}
            for column,period in enumerate(('FY2024','FY2025','FY2026'),start=1):
                pnl=source_expectations['pnl'][period]
                expected_report_values={
                    'Revenue':money(pnl['revenue']),
                    'Gross profit':money(pnl['gross_profit']),
                    'Less: operating expenses before EBITDA':money(pnl['operating_expenses']),
                    'EBITDA':money(pnl['ebitda']),
                    'Less: depreciation and amortisation':money(pnl['depreciation']),
                    'EBIT':money(pnl['ebitda']-abs(pnl['depreciation'])),
                    'Less: interest expense':money(pnl['interest_expense']),
                    'Profit before tax':money(pnl['pbt']),
                    # The financial-review value retains the source sign, but
                    # the valuation P&L schedule displays an explicit expense
                    # as a deduction.
                    'Less: income tax expense':money(-abs(pnl['tax'])),
                    'Net profit after tax':money(pnl['net_profit']),
                }
                for label,expected_value in expected_report_values.items():
                    actual=valuation_financial_rows[label][column]
                    assert actual==expected_value,(period,label,actual,expected_value)
            valuation_balance_rows={
                item[0]:item
                for item in valuation_content['balance_sheet_summary']['table']['rows']
            }
            latest_bs=source_expectations['bs']['FY2026']
            for label,key in [
                ('Cash and bank','cash_and_bank'),
                ('Accounts receivable / trade debtors','trade_debtors'),
                ('Inventory / stock','inventory'),
                ('Total current assets','total_current_assets'),
                ('Fixed assets (net)','fixed_assets_net'),
                ('Total assets','total_assets'),
                ('Accounts payable / trade creditors','trade_creditors'),
                ('Other current liabilities','other_current_liab'),
                ('Other non-current liabilities','other_noncurrent_liab'),
                ('Current debt / borrowings','short_term_debt'),
                ('Total current liabilities','total_current_liab'),
                ('Non-current debt / borrowings','long_term_debt'),
                ('Total liabilities','total_liabilities'),
                ("Shareholders' equity / net assets",'shareholders_equity'),
            ]:
                actual=valuation_balance_rows[label][1]
                expected_value=money(latest_bs[key])
                assert actual==expected_value,(label,actual,expected_value)
            earnings_source=next(
                item[2]
                for item in valuation_content['valuation_assumptions']['table']['rows']
                if item[0]=='Normalised EBITDA'
            )
            assert earnings_source=='Uploaded financial statements; no earnings adjustments were confirmed in the review',earnings_source
            proof['valuation_earnings_source_verified']=True
            save('report-content.json',valuation_content);save('research-evidence.json',json.loads(row[1]))
            proof['valuation_historical_pnl_and_balance_sheet_verified']=True
        valuation_audits={
            'content':audit_valuation_report_content(valuation_content),
            'html':audit_valuation_report_html(html.text,demo_mode=False),
            'pdf':audit_valuation_report_pdf(out/'pilot-synthetic-sample.pdf',demo_mode=False),
        }
        for name,audit in valuation_audits.items():
            assert audit.passed,(name,audit.as_dict())
        proof['valuation_artifact_audits']={name:audit.as_dict() for name,audit in valuation_audits.items()}

        # Credit remains outside the current valuation-only private pilot offer,
        # but its separate evidence-mode report pipeline is exercised against
        # the same fictional uploaded statements in this isolated database.
        os.environ['ACCOUNTIQ_PILOT_MODE']='false'
        credit_intake={
            'reviewed_business_profile':'Saved business profile (version 1): Fictional workshop services and management cover.',
            'loan_purpose':'Fictional refinance and working-capital scenario for application verification.',
            'amount_requested':250000,
            'proposed_term_years':5,
            'conservative_funding_cost_pct':8.5,
            'lvr_percent':60,
            'security_package':'general_security',
            'repayment_profile':'principal_and_interest',
            'source_of_repayment':'Fictional historical operating cash flow and proposed straight-line amortisation; current cash budget and lender statements remain unverified.',
            'public_source_urls':[],
            'public_source_unavailable':True,
        }
        credit_job=expect(client.post('/wizard/report/generate',json={
            **payload,
            'report_type':'bank_credit_paper',
            'intake_answers':credit_intake,
            'financial_scenario':{
                'include_in_report':True,
                'calculation_payload':{
                    **scenario_payload,
                    'credit_scope':{'requested_facility':'excluded','existing_debt':'partial',
                                    'reference':'Fictional lender schedule, 31 March 2026'},
                },
            },
        }),201)
        credit_report_id=credit_job['report_id']
        credit_status=expect(client.get(f'/wizard/report/{credit_report_id}/status'))
        save('credit-generation-status.json',credit_status)
        assert credit_status['status']=='done' and credit_status['delivery_status']=='standard',credit_status
        with sqlite3.connect(out/'data/accountiq.db') as db:
            credit_row=db.execute('select report_type,content,research_evidence from reports where id=?',(credit_report_id,)).fetchone()
        assert credit_row[0]=='bank_credit_paper'
        credit_content=json.loads(credit_row[1]);save('credit-report-content.json',credit_content);save('credit-research-evidence.json',json.loads(credit_row[2]))
        assert credit_content['coverage_and_sensitivity']['modelled_debt_scope_table']['rows']==[
            ['Requested facility','Excluded'], ['Existing debt','Some included'],
            ['Supporting reference','Fictional lender schedule, 31 March 2026'],
        ]
        credit_coverage=credit_content['coverage_and_sensitivity']['modelled_cash_coverage_table']
        coverage_rows={row[0]:row[1:] for row in credit_coverage['rows']}
        for label, case in [('Base',scenario), ('Downside',scenario['downside_sensitivity']['result'])]:
            for key, title in [
                ('cash_available_for_debt_service','Cash available for debt service'),
                ('interest','Modelled interest'), ('principal_repayment','Modelled principal'),
                ('modelled_debt_service','Modelled debt service'), ('closing_cash','Closing cash'),
            ]:
                assert coverage_rows[f'{label} · {title}']==[
                    f"NZD {item[key]:,.0f}" if item[key]>=0 else f"NZD ({abs(item[key]):,.0f})"
                    for item in case['projections']
                ]
            assert coverage_rows[f'{label} · Cash available / modelled debt service']==[
                f"{item['cash_available_to_debt_service_coverage']:.2f}x"
                if item['cash_available_to_debt_service_coverage'] is not None else 'N/M'
                for item in case['projections']
            ]
            for title, key in [('Lowest month-end cash','lowest_cash'),
                               ('Month-end cash shortfall','cash_needed_to_avoid_shortfall')]:
                assert coverage_rows[f'{label} · {title}']==[
                    (f"NZD {item[key]:,.0f}" if item[key]>=0 else f"NZD ({abs(item[key]):,.0f})")
                    if item['status']=='available' else 'Not available'
                    for item in case['monthly_cash_timing']
                ]
        proof['credit_modelled_cash_coverage_verified']={
            'base_and_downside_tied':True, 'facility_scope_disclosed':True,
            'user_reported_scope_preserved':True,
        }
        historical_ratio_rows=credit_content['coverage_and_sensitivity']['historical_credit_ratio_table']['rows']
        fy2025_guarded_rows=[
            row for row in historical_ratio_rows
            if row[1]=='Year ended 31 March 2025'
        ]
        expected_guarded_ratios={
            'Gross debt / EBITDA',
            'Net debt / EBITDA',
            'Operating cash flow / EBITDA',
        }
        assert {row[0] for row in fy2025_guarded_rows}==expected_guarded_ratios,fy2025_guarded_rows
        assert all(
            row[2]=='Not comparable'
            and 'Exact source-period alignment is not established; no ratio calculated.' in row[3]
            for row in fy2025_guarded_rows
        ),fy2025_guarded_rows
        pbt_bridge_warnings=review['financial_analysis_model'].get('warnings',[])
        assert any(
            'FY2025: reported EBITDA was retained, but its calculated PBT bridge was withheld' in warning
            and 'source reporting periods do not match' in warning
            for warning in pbt_bridge_warnings
        ),pbt_bridge_warnings
        proof['source_period_guard_verified']={
            'fy2025_reported_ebitda_retained':True,
            'fy2025_pbt_bridge_withheld_for_mixed_period_labels':True,
            'fy2025_historical_credit_ratios_withheld':sorted(expected_guarded_ratios),
            'withholding_reason_preserved_in_report':'Exact source-period alignment is not established; no ratio calculated.',
        }
        credit_scenario_appendix=credit_content.get('financial_scenario_appendix')
        assert isinstance(credit_scenario_appendix,dict),credit_scenario_appendix
        assert credit_scenario_appendix['cash_reserve_basis_table']['rows'][0][1] == 'NZD 150,000.25'
        credit_income_rows={item[0]:item for item in credit_scenario_appendix['income_scenario_table']['rows']}
        assert credit_income_rows['Revenue'][1:]==[
            f"NZD {item['revenue']:,.0f}" for item in scenario['projections']
        ],credit_income_rows['Revenue']
        assert credit_income_rows['EBITDA'][1:]==[
            f"NZD {item['ebitda']:,.0f}" for item in scenario['projections']
        ],credit_income_rows['EBITDA']
        assert len(credit_scenario_appendix['downside_sensitivity_scenario_table']['rows'])==18
        assert len(credit_scenario_appendix['downside_cash_difference_table']['rows'])==6
        proof['credit_scenario_debt_rollforward_verified']=verify_scenario_debt_rollforward(
            credit_scenario_appendix,scenario['projections']
        )
        credit_balance_rows={
            item[0]:item
            for item in credit_scenario_appendix['selected_balance_sheet_scenario_table']['rows']
        }
        assert credit_balance_rows['Balance-check status'][1:]==[
            item['status'].replace('_',' ')
            for item in scenario['balance_sheet_projection']['projections']
        ]
        assert credit_balance_rows['Balance-check difference'][1:]==[
            scenario_check_amount(item['balance_check'])
            for item in scenario['balance_sheet_projection']['projections']
        ]
        assert credit_balance_rows['Balance-check tolerance'][1:]==[
            scenario_check_amount(item['balance_tolerance'])
            for item in scenario['balance_sheet_projection']['projections']
        ]
        assert '_financial_scenario_appendix_input' not in credit_row[1]
        proof['bank_credit_scenario_appendix_verified']={
            'server_recomputed':True,
            'base_projections_match':True,
            'downside_rows':len(credit_scenario_appendix['downside_sensitivity_scenario_table']['rows']),
            'balance_sheet_status_difference_and_tolerance_match':True,
            'private_inputs_removed_from_report_context':True,
        }
        credit_market=verify_market_context(credit_content,'industry_and_competitive_landscape')
        proof['credit_market_snapshot_verified']=credit_market
        credit_text=json.dumps(credit_content)
        coverage_rows=credit_content['coverage_and_sensitivity']['table']['rows']
        base_coverage=next(row for row in coverage_rows if row[0]=='Base case')
        assert base_coverage[1:6]==['$0.210m','8.50%','$21,250','$50,000','2.95x'],base_coverage
        cashflow_rows=credit_content['financial_performance_forecast']['historical_cash_flow_table']['rows']
        movement = credit_content['financial_performance_forecast'].get('historical_movement_table')
        assert movement and any(row[0] == 'Cash and bank' and row[3] == 'NZD 15,000.00'
                                for row in movement['rows']), movement
        assert any(row[0] == 'Revenue' and row[3] == 'NZD 90,000.00' for row in movement['rows']), movement
        assert any(row[0] == 'Reported EBITDA' and row[3] == 'NZD 35,000.00' for row in movement['rows']), movement
        credit_pnl_period_labels={
            'FY2024':'FY2024',
            'FY2025':'Year ended 31 March 2025',
            'FY2026':'Year ended 31 March 2026',
        }
        credit_pnl_source_rows=credit_content['financial_performance_forecast']['table']['rows']
        assert [row[0] for row in credit_pnl_source_rows]==list(credit_pnl_period_labels.values()),credit_pnl_source_rows
        credit_pnl_rows={
            period:item
            for period,item in zip(credit_pnl_period_labels,credit_pnl_source_rows)
        }
        for period in ('FY2024','FY2025','FY2026'):
            expected=source_expectations['pnl'][period]
            actual=credit_pnl_rows[period]
            assert actual[1:4]==[
                money(expected['revenue']),money(expected['ebitda']),money(expected['net_profit'])
            ],(period,actual)
        expected_cf_rows=[
            [money(source_expectations['cf'][period][key]) for key in (
                'operating_cashflow','investing_cashflow','financing_cashflow',
                'effect_of_exchange_rate_changes','net_change_in_cash'
            )]
            for period in ('FY2024','FY2025','FY2026')
        ]
        assert 'Exchange-rate effect on cash' in credit_content[
            'financial_performance_forecast'
        ]['historical_cash_flow_table']['headers']
        assert [item[1:6] for item in cashflow_rows]==expected_cf_rows,cashflow_rows
        expected_cash_conversion={
            'FY2024': '1.71x',
            'Year ended 31 March 2025': 'Not comparable (different sources)',
            'Year ended 31 March 2026': '1.36x',
        }
        expected_cash_check = (
            'Not comparable: exchange-rate effect comes from a separate source file; confirm the statement and reporting perimeter'
            if include_scanned_fx_effect else 'Reconciled'
        )
        for source_period,expected_ratio in expected_cash_conversion.items():
            row=next(item for item in cashflow_rows if item[0]==source_period)
            assert row[6:8]==[expected_ratio,expected_cash_check],(source_period,row)
        fy26_cashflow_row=next(row for row in cashflow_rows if row[0]=='Year ended 31 March 2026')
        assert fy26_cashflow_row[1:]==[
            '$155,000','($50,000)','($94,000)','$4,000','$15,000','1.36x',expected_cash_check
        ],fy26_cashflow_row
        balance_rows=credit_content['balance_sheet_debt_capacity']['table']['rows']
        credit_balance_rows={item[0]:item for item in balance_rows}
        credit_expected_balance={
            'Total assets':'total_assets',
            'Total liabilities':'total_liabilities',
            "Shareholders' equity / net assets":'shareholders_equity',
            'Cash':'cash_and_bank',
            'Accounts receivable':'trade_debtors',
            'Stock / inventory':'inventory',
            'Fixed assets':'fixed_assets_net',
            'Accounts payable':'trade_creditors',
            'Short-term debt':'short_term_debt',
            'Long-term debt':'long_term_debt',
        }
        for label,key in credit_expected_balance.items():
            actual=credit_balance_rows[label][1]
            expected_value=money(source_expectations['bs']['FY2026'][key])
            assert actual==expected_value,(label,actual,expected_value)
        gross_debt_row=next(row for row in balance_rows if row[0]=='Gross interest-bearing debt')
        net_debt_row=next(row for row in balance_rows if row[0]=='Net debt / (net cash)')
        assert gross_debt_row[1:3]==['$140,000','Year ended 31 March 2026'],gross_debt_row
        assert net_debt_row[1:3]==['$60,000','Year ended 31 March 2026'],net_debt_row
        credit_capacity_rows={
            item[0]:item
            for item in credit_content['balance_sheet_debt_capacity']['table']['rows']
        }
        assert credit_capacity_rows['Operating working capital'][1:3]==[
            '$120,000','Year ended 31 March 2026'
        ],credit_capacity_rows['Operating working capital']
        assert 'demo' not in credit_text.lower() and 'simulated' not in credit_text.lower(),credit_text
        credit_html=client.get(f'/wizard/report/{credit_report_id}/view')
        assert credit_html.status_code==200,credit_html.text[:1000]
        assert 'Fictional workshop services and management cover.' in credit_content['borrower_and_sponsor_profile']
        assert 'Fictional workshop services and management cover.' in credit_html.text
        assert 'Historical financial movements' in credit_html.text
        assert 'Why closing cash differs' in credit_html.text
        assert 'Operating cash reserve headroom' in credit_html.text and 'NZD 150,000.25' in credit_html.text
        assert 'Illustrative cash coverage of modelled debt' in credit_html.text
        assert 'Base · Lowest month-end cash' in credit_html.text
        assert 'Confirm which existing debts and whether the requested facility are included' in credit_html.text
        if verify_source_transcription:
            assert 'Source transcription limitation:' in credit_html.text
        if scenario_year_specific_tax_interest:
            assert 'Forecast year 3 cash tax rate' in credit_html.text and '20.00%' in credit_html.text
            assert 'Forecast year 3 interest rate' in credit_html.text and '12.00%' in credit_html.text
        assert 'Management Financial Scenario (Illustrative)' in credit_html.text
        if scenario_year_specific_operations:
            assert 'Forecast year 2 revenue growth' in credit_html.text and '-5.00%' in credit_html.text
            assert 'Forecast year 3 capital expenditure / revenue' in credit_html.text and '8.00%' in credit_html.text
        if scenario_year_specific_repayments:
            assert 'Forecast year 3 requested principal repayment' in credit_html.text and 'NZD 40,000' in credit_html.text
        if scenario_year_specific_working_capital:
            assert 'Forecast year 2 operating current assets / revenue' in credit_html.text and '20.00%' in credit_html.text
            assert 'Closing operating current liabilities' in credit_html.text
        assert 'NZD 1,512,000' in credit_html.text
        assert 'Balance-check status' in credit_html.text
        assert 'Balance-check difference' in credit_html.text
        assert 'Fictional lender schedule, 31 March 2026' in credit_html.text
        assert 'Balance-check tolerance' in credit_html.text
        if expected_balance_status=='within_review_tolerance':
            assert 'within review tolerance' in credit_html.text
            assert 'NZD 3,000' in credit_html.text
        (out/'bank-credit-synthetic-sample.html').write_text(credit_html.text)
        credit_pdf=client.get(f'/wizard/report/{credit_report_id}/pdf');assert credit_pdf.status_code==200,credit_pdf.text[:1000]
        (out/'bank-credit-synthetic-sample.pdf').write_bytes(credit_pdf.content)
        with pdfplumber.open(out/'bank-credit-synthetic-sample.pdf') as doc:
            proof['bank_credit_pdf_pages']=len(doc.pages)
            credit_pdf_text=' '.join((page.extract_text() or '') for page in doc.pages)
            assert 'Fictional workshop services and management cover.' in re.sub(r'\s+', ' ', credit_pdf_text)
            assert 'Historical financial movements' in credit_pdf_text
            assert 'Why closing cash differs' in credit_pdf_text
            assert 'Operating cash reserve headroom' in credit_pdf_text and 'NZD 150,000.25' in credit_pdf_text
            assert 'Illustrative cash coverage of modelled debt' in credit_pdf_text
            assert 'Lowest month-end cash' in credit_pdf_text
            assert 'User-reported scope of modelled debt' in credit_pdf_text
            assert 'Fictional lender schedule, 31 March 2026' in credit_pdf_text
            assert 'Confirm which existing debts' in re.sub(r'\s+', ' ', credit_pdf_text)
            if verify_source_transcription:
                assert 'Source transcription limitation:' in credit_pdf_text
            if scenario_year_specific_tax_interest:
                assert 'Forecast year 3 cash tax rate' in credit_pdf_text and '20.00%' in credit_pdf_text
                assert 'Forecast year 3 interest rate' in credit_pdf_text and '12.00%' in credit_pdf_text
            assert 'BANK CREDIT PAPER' in credit_pdf_text and 'SYNTHETIC SAMPLE' in credit_pdf_text
            assert 'FX effect' in credit_pdf_text and '$4,000' in credit_pdf_text,credit_pdf_text
            assert 'Not comparable (different sources)' in ' '.join(credit_pdf_text.split()),credit_pdf_text
            assert 'Management Financial Scenario (Illustrative)' in credit_pdf_text
            if scenario_year_specific_operations:
                assert 'Forecast year 2 revenue growth' in credit_pdf_text and '-5.00%' in credit_pdf_text
                assert 'Forecast year 3 capital expenditure / revenue' in credit_pdf_text and '8.00%' in credit_pdf_text
            if scenario_year_specific_repayments:
                assert 'Forecast year 3 requested principal repayment' in credit_pdf_text and 'NZD 40,000' in credit_pdf_text
            if scenario_year_specific_working_capital:
                assert 'Forecast year 2 operating current assets / revenue' in credit_pdf_text and '20.00%' in credit_pdf_text
            assert 'NZD 1,512,000' in credit_pdf_text
            assert 'Balance-check status' in credit_pdf_text
            assert 'Balance-check difference' in credit_pdf_text
            assert 'Balance-check tolerance' in credit_pdf_text
            if funding_case:
                assert 'New borrowing received' in credit_pdf_text and 'NZD 60,000' in credit_pdf_text
                assert 'Owner capital contributions received' in credit_pdf_text and 'NZD 25,000' in credit_pdf_text
            if expected_balance_status=='within_review_tolerance':
                assert 'within review tolerance' in credit_pdf_text
                assert 'NZD 3,000' in credit_pdf_text
        credit_audits={
            'html':audit_bank_credit_report_html(credit_html.text,demo_mode=False),
            'pdf':audit_bank_credit_report_pdf(out/'bank-credit-synthetic-sample.pdf',demo_mode=False),
        }
        for name,audit in credit_audits.items():
            assert audit.passed,(name,audit.as_dict())
        proof.update(
            bank_credit_report_id=credit_report_id,
            bank_credit_evidence_report_generated=True,
            bank_credit_artifact_audits={name:audit.as_dict() for name,audit in credit_audits.items()},
            credit_historical_pnl_balance_sheet_and_cash_flow_verified=True,
            credit_operating_working_capital_verified=True,
            cash_flow_subtotal_not_used_in_credit_reports=True,
            historical_balance_sheet_and_cash_flow_model_verified=True,
            interactive_cash_flow_scenario_verified=True,
            interactive_balance_sheet_scenario_verified=True,
            downside_sensitivity_from_extracted_statements_verified=True,
            scenario_forecast_period_labels_verified=expected_forecast_labels,
            scenario_year1_balance_sheet=year1_balance,
            downside_year1_balance_sheet=downside_year1_balance,
            scenario_opening_operating_working_capital=scenario_opening_working_capital,
            scenario_opening_operating_current_assets=scenario_opening_operating_current_assets,
            scenario_opening_operating_current_liabilities=scenario_opening_operating_current_liabilities,
            year1_projected_closing_cash=year1['closing_cash'],
            year1_cash_available_debt_service_coverage=year1['cash_available_to_debt_service_coverage'],
            downside_changes_percentage_points=downside_comparison['changes'],
            downside_year1_projected_closing_cash=downside_year1['closing_cash'],
            downside_year1_cash_available_debt_service_coverage=(
                downside_year1['cash_available_to_debt_service_coverage']
            ),
            downside_forecast_period_labels_verified=(
                [item['period_label'] for item in downside_projections]
                ==expected_forecast_labels
            ),
            base_and_downside_balance_sheets_reconciled=(
                all(
                    item['status']==expected_balance_status
                    and abs(item['balance_check'])<=item['balance_tolerance']
                    for item in balance_sheet_scenario['projections']
                )
                and all(
                    item['status']==expected_balance_status
                    and abs(item['balance_check'])<=item['balance_tolerance']
                    for item in downside_balance['projections']
                )
            ),
        )
        save('operator-login.json',{'email':'pilot-verification@example.invalid','password':password})
        os.chmod(out/'operator-login.json',0o600)
    save('verification.json',proof)
    print(json.dumps(proof,indent=2))
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-source-transcription',action='store_true',
                        help='Simulate and correct one misread in the isolated synthetic database and audit report disclosures.')
    parser.add_argument('--verify-financed-valuation',action='store_true',
                        help='Verify market-value financing, forecast tax and WACC through the valuation report.')
    parser.add_argument('--verify-valuation-working-capital',action='store_true',
                        help='Verify the documented forecast working-capital ratio through DCF and sensitivity.')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument(
        '--include-scanned-fx-effect',
        action='store_true',
        help='Read the FX line from an image-only synthetic PDF through OCR and app routes.',
    )
    parser.add_argument(
        '--scenario-opening-balance-difference-nzd',
        type=float,
        default=0.0,
        help='Lower synthetic opening equity by NZD 0–3,000 to verify tolerance labels in the generated scenario appendix.',
    )
    parser.add_argument(
        '--valuation-date',
        default='2026-11-28',
        help='ISO valuation date for the synthetic report (default: 2026-11-28).',
    )
    parser.add_argument('--valuation-industry', help='Published industry to select in the fictional valuation intake.')
    parser.add_argument('--industry-rationale', help='Optional user-supplied reason for the industry selection.')
    parser.add_argument('--scenario-funding-case', action='store_true',
                        help='Verify explicit annual borrowing and owner capital through both report routes.')
    parser.add_argument('--scenario-year-specific-funding', action='store_true',
                        help='Verify different borrowing and owner capital amounts in each forecast year.')
    parser.add_argument('--scenario-year-specific-operations', action='store_true',
                        help='Verify annual growth, margin and capital expenditure schedules in both reports.')
    parser.add_argument('--scenario-year-specific-repayments', action='store_true',
                        help='Verify annual principal repayments and distributions in both reports.')
    parser.add_argument('--scenario-year-specific-working-capital', action='store_true',
                        help='Verify gross operating working-capital ratios in each year through both reports.')
    parser.add_argument('--scenario-year-specific-tax-interest', action='store_true',
                        help='Verify yearly tax and interest rates through both reports.')
    args=parser.parse_args()
    run(
        args.output.resolve(),
        include_scanned_fx_effect=args.include_scanned_fx_effect,
        verify_source_transcription=args.verify_source_transcription,
        verify_financed_valuation=args.verify_financed_valuation,
        verify_valuation_working_capital=args.verify_valuation_working_capital,
        scenario_opening_balance_difference_nzd=args.scenario_opening_balance_difference_nzd,
        valuation_date=args.valuation_date,
        valuation_industry=args.valuation_industry,
        industry_rationale=args.industry_rationale,
        scenario_funding_case=args.scenario_funding_case,
        scenario_year_specific_funding=args.scenario_year_specific_funding,
        scenario_year_specific_operations=args.scenario_year_specific_operations,
        scenario_year_specific_repayments=args.scenario_year_specific_repayments,
        scenario_year_specific_working_capital=args.scenario_year_specific_working_capital,
        scenario_year_specific_tax_interest=args.scenario_year_specific_tax_interest,
    )
