from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from .models import Quotation
from .serializers import QuotationSerializer, QuotationListSerializer


class QuotationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Quotations
    
    Actions:
    - GET /quotation/ - List all quotations for the client
    - POST /quotation/ - Create new quotation
    - GET /quotation/{id}/ - Retrieve specific quotation
    - PUT /quotation/{id}/ - Update quotation
    - DELETE /quotation/{id}/ - Delete quotation
    """
    
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return QuotationListSerializer
        return QuotationSerializer
    
    def get_queryset(self):
        """Get quotations for the current user's client"""
        client_id = self.request.user.client_id
        return Quotation.objects.filter(client_id=client_id).select_related(
            'line',
            'customer',
            'port',
            'currency',
            'cargo_type',
            'cargo_size'
        )
    
    def perform_create(self, serializer):
        """Set client_id, fy_code and created_by when creating"""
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
    
    def perform_update(self, serializer):
        """Update the timestamp"""
        serializer.save()
    
    @action(detail=False, methods=['get'])
    def by_customer(self, request):
        """Get quotations for a specific customer"""
        customer_id = request.query_params.get('customer_id')
        if not customer_id:
            return Response(
                {'error': 'customer_id parameter required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        quotations = self.get_queryset().filter(customer_id=customer_id)
        serializer = QuotationListSerializer(quotations, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_date_range(self, request):
        """Get quotations within a date range"""
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        if not start_date or not end_date:
            return Response(
                {'error': 'start_date and end_date parameters required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        quotations = self.get_queryset().filter(
            date__gte=start_date,
            date__lte=end_date
        )
        serializer = QuotationListSerializer(quotations, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def mark_inactive(self, request, pk=None):
        """Mark quotation as inactive"""
        quotation = self.get_object()
        quotation.is_active = False
        quotation.save()
        return Response({'status': 'quotation marked as inactive'})
    
    @action(detail=True, methods=['post'])
    def mark_active(self, request, pk=None):
        """Mark quotation as active"""
        quotation = self.get_object()
        quotation.is_active = True
        quotation.save()
        return Response({'status': 'quotation marked as active'})
    
    @action(detail=False, methods=['get'])
    def active_only(self, request):
        """Get only active quotations"""
        quotations = self.get_queryset().filter(is_active=True)
        serializer = QuotationListSerializer(quotations, many=True)
        return Response(serializer.data)
