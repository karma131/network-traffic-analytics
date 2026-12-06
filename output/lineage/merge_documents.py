"""Insert the new slide and append the report supplement; keep source PDFs intact."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas


def slide_overlay(page, number, total, update_screen_count=False):
    width, height = float(page.mediabox.width), float(page.mediabox.height)
    buffer = BytesIO()
    drawing = canvas.Canvas(buffer, pagesize=(width, height))
    drawing.setFillColorRGB(0.8, 0, 0.2)
    drawing.rect(width * 0.78, 0, width * 0.22, 11.34, fill=1, stroke=0)
    drawing.setFillColorRGB(1, 1, 1)
    drawing.setFont('Helvetica', 5)
    drawing.drawRightString(width - 8.504, 2.835, f'{number}/{total}')
    if update_screen_count:
        # The supplied deck's conclusion states seven screens. Only cover its
        # digit, keeping the rest of the original text and layout unchanged.
        drawing.setFillColorRGB(1, 1, 1)
        drawing.rect(131.1, height - 190, 4.9, 10, fill=1, stroke=0)
        drawing.setFillColorRGB(0, 0, 0)
        drawing.setFont('Helvetica', 8.9664)
        drawing.drawString(131.239, height - 188, '8')
    drawing.save()
    page.merge_page(PdfReader(BytesIO(buffer.getvalue())).pages[0])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--slides', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    base = Path(__file__).resolve().parent
    slides = PdfReader(args.slides)
    report = PdfReader(args.report)
    new_slide = PdfReader(base / 'lineage-slide.pdf')
    supplement = PdfReader(base / 'report-supplement.pdf')
    if len(slides.pages) != 26 or len(report.pages) != 37:
        raise ValueError('Expected the supplied 26-slide deck and 37-page report.')
    args.output.mkdir(parents=True, exist_ok=True)
    writer = PdfWriter()
    pages = [(p, i) for i, p in enumerate(slides.pages)]
    pages.insert(23, (new_slide.pages[0], None))
    for number, (page, original) in enumerate(pages, 1):
        if original not in (0, 25):
            slide_overlay(page, number, len(pages), update_screen_count=original == 24)
        writer.add_page(page)
    writer.add_outline_item('Data Lineage', 23)
    writer.add_metadata({'/Title': 'FlowLens - Slides with Data Lineage'})
    writer.write(args.output / 'slide-lineage.pdf')
    writer = PdfWriter()
    for page in report.pages:
        writer.add_page(page)
    for page in supplement.pages:
        writer.add_page(page)
    writer.add_outline_item('Data Lineage - supplementary appendix', len(report.pages))
    writer.add_metadata({'/Title': 'FlowLens - Report with Data Lineage appendix'})
    writer.write(args.output / 'bao-cao-lineage.pdf')
    print(f'Slides: {len(pages)} pages; report: {len(writer.pages)} pages')


if __name__ == '__main__':
    main()
