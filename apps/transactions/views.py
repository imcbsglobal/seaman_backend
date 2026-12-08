from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from .models import Quotation
from .serializers import QuotationSerializer


class QuotationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Quotations
    
    Actions:
    - GET /quotations/ - List all quotations for the client
    - POST /quotations/ - Create new quotation
    - GET /quotations/{id}/ - Retrieve specific quotation
    - PUT /quotations/{id}/ - Update quotation
    - DELETE /quotations/{id}/ - Delete quotation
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
