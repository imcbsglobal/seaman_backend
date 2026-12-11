from rest_framework import viewsets, status
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.conf import settings
from .models import Quotation, QuotationLineItem
from .serializers import QuotationSerializer
import io
from weasyprint import HTML, CSS


class QuotationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Quotations
    
    Actions:
    - GET /quotations/ - List all quotations for the client
    - POST /quotations/ - Create new quotation
    - GET /quotations/{id}/ - Retrieve specific quotation
    - PUT /quotations/{id}/ - Update quotation
    - DELETE /quotations/{id}/ - Delete quotation
    - POST /quotations/truncate_all/ - Delete all quotations for the client
    - GET /quotations/{id}/print/ - Print quotation as HTML or PDF
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = QuotationSerializer
    
    def get_queryset(self):
        """Get quotations for the current user's client"""
        client_id = self.request.user.client_id
        return Quotation.objects.filter(client_id=client_id).prefetch_related(
            'details',
            'customer'
        ).order_by('-date')
    
    def perform_create(self, serializer):
        """Set client_id and fy_code when creating"""
        from apps.accounts.models import Company
        
        client_id = self.request.user.client_id
        
        # Get the company's fy_code for automatic population
        company = Company.objects.filter(client_id=client_id).first()
        fy_code = company.fy_code if company else ""
        
        serializer.save(
            client_id=client_id,
            fy_code=fy_code,
            created_by=self.request.user.username
        )

    def perform_destroy(self, instance):
        """
        Delete quotation and all associated line items.
        This ensures cascading delete works properly.
        """
        # Delete line items explicitly (cascading will handle this, but being explicit)
        QuotationLineItem.objects.filter(quotation=instance).delete()
        
        # Delete the quotation (triggers CASCADE for any remaining items)
        instance.delete()

    @action(detail=False, methods=['post'])
    def truncate_all(self, request):
        """
        Truncate all quotations for the current client.
        POST /transactions/quotations/truncate_all/
        """
        client_id = request.user.client_id
        queryset = Quotation.objects.filter(client_id=client_id)
        count, _ = queryset.delete()
        return Response({
            'detail': f'Successfully deleted {count} quotations',
            'count': count
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def print(self, request, pk=None):
        """
        Generate printable quotation as HTML
        GET /transactions/quotations/{id}/print/
        """
        import logging
        logger = logging.getLogger(__name__)
        
        quotation = self.get_object()
        
        # Get company info
        from apps.accounts.models import Company
        company = Company.objects.filter(client_id=request.user.client_id).first()
        
        # Debug: Log company and logo info
        logger.info(f"Company: {company}")
        logger.info(f"Company logo_url: {company.logo_url if company else 'No company'}")
        
        # Get all related data
        line_items = quotation.details.all()
        
        # Calculate totals in Python with proper VAT handling
        subtotal = 0
        total_vat = 0
        
        for item in line_items:
            # Calculate gross value (quantity * rate)
            gross_value = float(item.quantity) * float(item.rate)
            item.gross_value = gross_value
            
            # VAT calculation
            vat_percent = float(item.vat_percentage or 0)
            item.vat_percent = vat_percent
            
            subtotal += gross_value
            total_vat += float(item.vat_amount or 0)
        
        discount = 0  # Can be extended later
        grand_total = subtotal - discount + total_vat
        
        # Get logo URL and convert to absolute URL if relative
        logo_url = ""
        if company and company.logo_url:
            logo_url = company.logo_url
            if logo_url.startswith(settings.MEDIA_URL):
                logo_url = f"//{request.get_host()}/api{logo_url}"
            elif logo_url.startswith('/'):
                logo_url = request.build_absolute_uri(logo_url)
            logger.info(f"Using logo_url: {logo_url}")
        
        # Prepare context for template
        context = {
            'quotation': quotation,
            'company': company,
            'line_items': line_items,
            'subtotal': subtotal,
            'total_vat': total_vat,
            'discount': discount,
            'grand_total': grand_total,
            'logo_url': logo_url,
            'user': request.user,
        }
        
        # Render HTML template
        html_content = render_to_string('quotation_print.html', context)
        
        # Generate customer-based filename
        customer_name = quotation.customer.name if quotation.customer else 'Quotation'
        filename = f"Q{quotation.id}_{customer_name}"
        
        return Response({
            'html': html_content,
            'quotation_id': quotation.id,
            'date': quotation.date.isoformat(),
            'filename': filename
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def download_pdf(self, request, pk=None):
        """
        Download quotation as PDF file with customer name
        GET /transactions/quotations/{id}/download_pdf/
        """
        import logging
        logger = logging.getLogger(__name__)
        
        quotation = self.get_object()
        
        # Get company info
        from apps.accounts.models import Company
        company = Company.objects.filter(client_id=request.user.client_id).first()
        
        # Get all related data
        line_items = quotation.details.all()
        
        # Calculate totals in Python with proper VAT handling
        subtotal = 0
        total_vat = 0
        
        for item in line_items:
            # Calculate gross value (quantity * rate)
            gross_value = float(item.quantity) * float(item.rate)
            item.gross_value = gross_value
            
            # VAT calculation
            vat_percent = float(item.vat_percentage or 0)
            item.vat_percent = vat_percent
            
            subtotal += gross_value
            total_vat += float(item.vat_amount or 0)
        
        discount = 0
        grand_total = subtotal - discount + total_vat
        
        # Get logo URL and convert to absolute URL if relative
        logo_url = ""
        if company and company.logo_url:
            logo_url = company.logo_url
            if logo_url.startswith(settings.MEDIA_URL):
                logo_url = f"//{request.get_host()}/api{logo_url}"
            elif logo_url.startswith('/'):
                logo_url = request.build_absolute_uri(logo_url)
        
        # Prepare context for template
        context = {
            'quotation': quotation,
            'company': company,
            'line_items': line_items,
            'subtotal': subtotal,
            'total_vat': total_vat,
            'discount': discount,
            'grand_total': grand_total,
            'logo_url': logo_url,
            'user': request.user,
        }
        
        # Render HTML template
        html_content = render_to_string('quotation_print.html', context)
        
        try:
            # Generate PDF using WeasyPrint
            pdf_file = io.BytesIO()
            HTML(string=html_content, base_url=request.build_absolute_uri('/')).write_pdf(pdf_file)
            pdf_file.seek(0)
            
            # Generate filename
            customer_name = quotation.customer.name if quotation.customer else 'Quotation'
            filename = f"Q{quotation.id}_{customer_name}.pdf"
            
            # Return PDF as download
            response = HttpResponse(pdf_file.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        except Exception as e:
            logger.error(f"PDF generation error: {str(e)}")
            return Response({
                'detail': 'Failed to generate PDF',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
