import io
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Avg, Max
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from sensors.models import Alert, Metric, PressureSession

User = get_user_model()


def build_daily_report_pdf(patient, report_date):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2 * cm, leftMargin=2 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], spaceAfter=12)
    body = []

    name = patient.get_full_name() or patient.username
    body.append(Paragraph('Graphene Trace — Daily Pressure Report', title_style))
    body.append(Paragraph(f'<b>Patient:</b> {name}', styles['Normal']))
    body.append(Paragraph(f'<b>Date:</b> {report_date.strftime("%d %B %Y")}', styles['Normal']))
    body.append(Spacer(1, 0.5 * cm))

    session = PressureSession.objects.filter(patient=patient, date=report_date).first()
    if not session:
        body.append(Paragraph('No session data available for this date.', styles['Normal']))
        doc.build(body)
        buffer.seek(0)
        return buffer

    metrics = Metric.objects.filter(frame__session=session)
    agg = metrics.aggregate(
        peak=Max('peak_pressure'),
        avg_contact=Avg('contact_area'),
        avg_risk=Avg('risk_score'),
    )
    alerts = Alert.objects.filter(patient=patient, frame__session=session).order_by('timestamp')

    body.append(Paragraph('<b>Summary Statistics</b>', styles['Heading2']))
    summary_data = [
        ['Metric', 'Value'],
        ['Peak Pressure', f'{agg["peak"] or 0:.0f}'],
        ['Average Contact Area', f'{agg["avg_contact"] or 0:.1f}%'],
        ['Average Risk Score', f'{agg["avg_risk"] or 0:.1f} / 10'],
        ['Total Alerts', str(alerts.count())],
        ['Frames Recorded', str(session.frame_count)],
    ]
    table = Table(summary_data, colWidths=[8 * cm, 8 * cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2166ac')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ]))
    body.append(table)
    body.append(Spacer(1, 0.5 * cm))

    prev_session = (
        PressureSession.objects.filter(patient=patient, date__lt=report_date)
        .order_by('-date')
        .first()
    )
    body.append(Paragraph('<b>Day-over-Day Comparison</b>', styles['Heading2']))
    if prev_session:
        prev_metrics = Metric.objects.filter(frame__session=prev_session)
        prev_agg = prev_metrics.aggregate(peak=Max('peak_pressure'), avg_contact=Avg('contact_area'))
        prev_peak = prev_agg['peak'] or 0
        prev_contact = prev_agg['avg_contact'] or 0
        cur_peak = agg['peak'] or 0
        cur_contact = agg['avg_contact'] or 0

        def pct_change(current, previous):
            if previous == 0:
                return 'N/A'
            return f'{(current - previous) / previous * 100:+.1f}%'

        comp_data = [
            ['Metric', 'Today', 'Previous Day', 'Change'],
            ['Peak Pressure', f'{cur_peak:.0f}', f'{prev_peak:.0f}', pct_change(cur_peak, prev_peak)],
            ['Avg Contact Area', f'{cur_contact:.1f}%', f'{prev_contact:.1f}%', pct_change(cur_contact, prev_contact)],
        ]
        comp_table = Table(comp_data, colWidths=[4 * cm, 4 * cm, 4 * cm, 4 * cm])
        comp_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a9850')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        body.append(comp_table)
    else:
        body.append(Paragraph('No previous day data available for comparison.', styles['Normal']))

    body.append(Spacer(1, 0.5 * cm))
    body.append(Paragraph('<b>Alerts</b>', styles['Heading2']))
    if alerts.exists():
        alert_rows = [['Time', 'Severity', 'Message']]
        for alert in alerts[:20]:
            alert_rows.append([
                alert.timestamp.strftime('%H:%M:%S'),
                alert.severity,
                alert.message,
            ])
        alert_table = Table(alert_rows, colWidths=[3 * cm, 3 * cm, 10 * cm])
        alert_table.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), 0.5, colors.grey)]))
        body.append(alert_table)
    else:
        body.append(Paragraph('No alerts recorded for this date.', styles['Normal']))

    doc.build(body)
    buffer.seek(0)
    return buffer
