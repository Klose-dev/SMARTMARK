from django import forms
from employees.models import Employee, Department


class ReportFilterForm(forms.Form):
    """Form for report filters"""
    report_type = forms.ChoiceField(
        choices=[
            ('daily', 'Daily Report'),
            ('monthly', 'Monthly Report'),
            ('employee', 'Employee Report'),
            ('department', 'Department Report'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    employee = forms.ModelChoiceField(
        queryset=Employee.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

