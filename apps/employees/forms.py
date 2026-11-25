from django import forms
from .models import Employee


class EmployeeForm(forms.ModelForm):

    class Meta:
        model = Employee

        fields = [
            'employee_id',
            'employee_name',
            'department',
            'email',
            'phone',
        ]

        widgets = {
            'employee_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. BOIT001'
            }),

            'employee_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Employee full name'
            }),

            'department': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. IT Department'
            }),

            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'employee@company.com'
            }),

            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Phone number'
            }),
        }

    def clean_employee_id(self):
        return self.cleaned_data['employee_id'].strip()

    def clean_employee_name(self):
        return self.cleaned_data['employee_name'].strip()