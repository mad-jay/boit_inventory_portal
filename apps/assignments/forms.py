from django import forms
from django.utils import timezone

from .models import Assignment, AssignmentAccessory
from apps.inventory.models import Asset
from apps.employees.models import Employee


class AssignmentForm(forms.ModelForm):
    accessories = forms.CharField(
        required=False,
        label='Accessories issued',
        help_text='Enter one accessory per line, such as charger, mouse, or laptop bag.',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3,
                                    'placeholder': 'Charger\nMouse\nLaptop bag'})
    )

    class Meta:
        model = Assignment

        fields = [
            'asset',
            'employee',
            'assigned_date',
            'remarks',
        ]

        widgets = {
            'asset': forms.Select(attrs={
                'class': 'form-select'
            }),

            'employee': forms.Select(attrs={
                'class': 'form-select'
            }),

            'assigned_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'remarks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['asset'].queryset = Asset.objects.filter(
            status='AVAILABLE'
        ).select_related('category')

        self.fields['asset'].label_from_instance = (
            lambda asset: f'{asset.asset_tag} - {asset.brand} {asset.model}'
        )

        self.fields['employee'].queryset = Employee.objects.filter(
            is_active=True
        )

        self.fields['employee'].label_from_instance = (
            lambda employee: (
                f'{employee.employee_id} - {employee.employee_name}'
            )
        )

    def clean_assigned_date(self):
        assigned_date = self.cleaned_data['assigned_date']

        if assigned_date > timezone.localdate():
            raise forms.ValidationError(
                'Assignment date cannot be in the future.'
            )

        return assigned_date


class ReturnAssignmentForm(forms.Form):

    supporting_document = forms.FileField(
        required=False,
        label='Supporting document',
        help_text='Optional. Upload a signed form, receipt, or condition report.',
        widget=forms.ClearableFileInput(attrs={'class': 'form-control'})
    )

    returned_date = forms.DateField(
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    returned_accessories = forms.ModelMultipleChoiceField(
        queryset=AssignmentAccessory.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='Accessories returned'
    )

    return_condition = forms.ChoiceField(
        choices=[('', 'Select condition'), ('GOOD', 'Good condition'),
                 ('DAMAGED', 'Damaged'), ('NOT_WORKING', 'Not working')],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Asset condition'
    )

    return_condition_notes = forms.CharField(
        required=False,
        label='Condition notes',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3,
                                    'placeholder': 'Describe any damage or issues'})
    )

    def __init__(self, *args, assignment=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.assignment = assignment
        if assignment is not None:
            self.fields['returned_accessories'].queryset = assignment.accessories.all()

    def clean_returned_date(self):
        returned_date = self.cleaned_data['returned_date']

        if self.assignment and returned_date < self.assignment.assigned_date:
            raise forms.ValidationError(
                'Return date cannot be before the assignment date.'
            )

        if returned_date > timezone.localdate():
            raise forms.ValidationError(
                'Return date cannot be in the future.'
            )

        return returned_date
