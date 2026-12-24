
from django import forms
from .models import Asset, WarrantyClaim, ServiceRecord
from django.utils import timezone


class AssetForm(forms.ModelForm):

    class Meta:
        model = Asset

        fields = [
            'asset_tag',
            'category',
            'asset_name',
            'brand',
            'model',
            'serial_number',
            'location',
            'purchase_date',
            'warranty_start_date',
            'warranty_end_date',
            'warranty_provider',
            'remarks',
        ]

        widgets = {
            'asset_tag': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. BOIT-LAP-001'
            }),

            'category': forms.Select(attrs={
                'class': 'form-select'
            }),

            'asset_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Equipment name'
            }),

            'brand': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Dell'
            }),

            'model': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Latitude 5450'
            }),

            'serial_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter serial number'
            }),

            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Office / Data Centre'
            }),

            'purchase_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'warranty_start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'warranty_end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'warranty_provider': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Dell'
            }),

            'remarks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }

    def clean_asset_tag(self):
        asset_tag = self.cleaned_data['asset_tag'].strip().upper()

        return asset_tag

    def clean_serial_number(self):
        serial_number = self.cleaned_data.get('serial_number')

        if serial_number:
            return serial_number.strip()

        return None

    def clean(self):
        cleaned_data = super().clean()

        purchase_date = cleaned_data.get('purchase_date')
        warranty_start = cleaned_data.get('warranty_start_date')
        warranty_end = cleaned_data.get('warranty_end_date')

        if purchase_date and purchase_date > timezone.localdate():
            self.add_error(
                'purchase_date',
                'Purchase date cannot be in the future.'
            )

        if warranty_start and warranty_end:
            if warranty_end < warranty_start:
                self.add_error(
                    'warranty_end_date',
                    'Warranty end date cannot be earlier than start date.'
                )

        if purchase_date and warranty_start:
            if warranty_start < purchase_date:
                self.add_error(
                    'warranty_start_date',
                    'Warranty cannot start before the purchase date.'
                )

        return cleaned_data


class AssetStatusForm(forms.Form):

    STATUS_CHOICES = [
        ('AVAILABLE', 'Available'),
        ('MAINTENANCE', 'Maintenance'),
        ('LOST', 'Lost'),
    ]

    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )

    reason = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Explain why this asset status is changing...',
        }),
        help_text='A reason is required for audit purposes.'
    )


class WarrantyClaimForm(forms.ModelForm):
    class Meta:
        model = WarrantyClaim
        fields = ['claim_date', 'claim_number', 'provider', 'description', 'status', 'resolution']
        widgets = {
            'claim_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'claim_number': forms.TextInput(attrs={'class': 'form-control'}),
            'provider': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'resolution': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class ServiceRecordForm(forms.ModelForm):
    class Meta:
        model = ServiceRecord
        fields = ['service_date', 'provider', 'description', 'cost', 'notes']
        widgets = {
            'service_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'provider': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


