import io
import re
from functools import lru_cache
from xml.sax.saxutils import escape

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import Order, License


@lru_cache(maxsize=1)
def register_fonts():
    directory = settings.BASE_DIR / 'assets' / 'fonts'
    pdfmetrics.registerFont(TTFont('FolioSans', str(directory / 'DejaVuSans.ttf')))
    pdfmetrics.registerFont(TTFont('FolioSansBold', str(directory / 'DejaVuSans-Bold.ttf')))


def text(value):
    # Paragraph accepts XML-like markup: user-controlled fields must remain plain text.
    return escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', str(value)))


def money(value):
    return f'{value:,}'.replace(',', '.') + ' VND'


def build_receipt(order, licenses):
    register_fonts()
    output = io.BytesIO()
    normal = ParagraphStyle('FolioBody', fontName='FolioSans', fontSize=10, leading=15, wordWrap='CJK')
    heading = ParagraphStyle('FolioHeading', parent=normal, fontName='FolioSansBold', fontSize=20, leading=27)
    subheading = ParagraphStyle('FolioSubheading', parent=normal, fontName='FolioSansBold', fontSize=12, leading=18)
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
        topMargin=18*mm, bottomMargin=23*mm, title=f'FolioMarket - {order}', author='FolioMarket')
    paragraphs = [Paragraph('FolioMarket', heading), Spacer(1, 5*mm),
        Paragraph('XÁC NHẬN GIAO DỊCH SANDBOX', subheading), Spacer(1, 4*mm),
        Paragraph('Mã đơn: ' + text(order), normal),
        Paragraph('Người mua: ' + text(order.buyer.first_name or order.buyer.email), normal),
        Paragraph('Thanh toán lúc: ' + timezone.localtime(order.paid_at).strftime('%d/%m/%Y %H:%M') + ' (GMT+7)', normal),
        Spacer(1, 6*mm)]
    rows = [[Paragraph('Template / phiên bản', subheading), Paragraph('Số tiền', subheading)]]
    for item in order.items.select_related('version').order_by('pk'):
        rows.append([Paragraph(text(item.title) + '<br/>Phiên bản ' + text(item.version.version_label), normal),
                     Paragraph(money(item.unit_price_vnd), normal)])
    rows.append([Paragraph('Tổng thanh toán', subheading), Paragraph(money(order.total_vnd), subheading)])
    table = Table(rows, colWidths=[125*mm, 49*mm], repeatRows=1, hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), colors.HexColor('#edf0e7')),
        ('LINEBELOW', (0,0), (-1,0), 0.5, colors.HexColor('#78836a')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'), ('TOPPADDING',(0,0),(-1,-1),8),
        ('BOTTOMPADDING',(0,0),(-1,-1),8), ('LINEABOVE',(0,-1),(-1,-1),0.5,colors.grey)]))
    paragraphs += [table, Spacer(1, 7*mm), Paragraph('Giấy phép sử dụng', subheading)]
    for license in licenses:
        paragraphs += [KeepTogether([Spacer(1, 3*mm), Paragraph(text(license.order_item.title), subheading),
            Paragraph('License: ' + text(license.key), normal),
            Paragraph('Trạng thái: ' + text(license.get_status_display()), normal),
            Paragraph('Domain: ' + text(license.domain or 'Chưa kích hoạt'), normal),
            Paragraph('Khóa ký: ' + text(license.signing_key_id), normal)])]
    paragraphs += [Spacer(1, 7*mm), Paragraph('Một license dùng cho một website/dự án. '
        'Tải ZIP và license Ed25519 trong thư viện của tài khoản.', normal),
        Spacer(1, 3*mm), Paragraph('Chứng từ phục vụ đồ án, không phải hóa đơn thuế. '
        'Thanh toán thực hiện trong môi trường VNPay Sandbox. PDF không thay thế license đã ký.', normal)]

    def footer(canvas, doc):
        canvas.setFont('FolioSans', 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(18*mm, 12*mm, f'FolioMarket · {order}')
        canvas.drawRightString(A4[0]-18*mm, 12*mm, f'Trang {doc.page}')

    document.build(paragraphs, onFirstPage=footer, onLaterPages=footer)
    output.seek(0)
    return output


@login_required
@require_GET
def receipt(request, order_id):
    order = get_object_or_404(Order.objects.select_related('buyer'), pk=order_id,
        buyer=request.user, status='paid', is_simulated=False)
    licenses = list(License.objects.filter(order_item__order=order).select_related('order_item').order_by('pk'))
    if not order.paid_at or len(licenses) != order.items.count():
        return HttpResponse('Chứng từ chưa đủ dữ liệu. Vui lòng liên hệ quản trị viên.', status=409)
    response = FileResponse(build_receipt(order, licenses), as_attachment=True,
        filename=f'FolioMarket-{order}.pdf', content_type='application/pdf')
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
