from django import forms
from .models import Attendance, SystemSettings
from employees.models import Employee


class ManualAttendanceForm(forms.ModelForm):
    """Form for manual attendance entry"""
    
    class Meta:
        model = Attendance
        fields = ['employee', 'date', 'check_in_time', 'check_out_time', 'status', 'notes']
        widgets = {
            'employee': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'check_in_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'check_out_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['employee'].queryset = Employee.objects.filter(is_active=True)


class AttendanceFilterForm(forms.Form):
    """Form for filtering attendance records"""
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
    status = forms.ChoiceField(
        choices=[('', 'All')] + Attendance.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class SystemSettingsForm(forms.Form):
    """Form for system settings"""
    check_in_start_time = forms.TimeField(
        label='Check-in Start Time',
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
        initial='07:00'
    )
    check_in_end_time = forms.TimeField(
        label='Check-in End Time',
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
        initial='10:00'
    )
    check_out_start_time = forms.TimeField(
        label='Check-out Start Time',
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
        initial='16:00'
    )
    check_out_end_time = forms.TimeField(
        label='Check-out End Time',
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
        initial='20:00'
    )
    face_recognition_threshold = forms.FloatField(
        label='Face Recognition Threshold',
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '1'}),
        initial=0.6
    )
    confidence_threshold = forms.FloatField(
        label='Confidence Threshold',
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '1'}),
        initial=0.7
    )

