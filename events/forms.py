from django import forms
from .models import Event, Participant
from django.core.exceptions import ValidationError

class EventForm(forms.ModelForm):
    """Form to create or edit an Event with date, time, and token limit"""

    date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label="Event Date"
    )
    time = forms.TimeField(
    widget=forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
    label="Event Time"
)

    token_limit = forms.IntegerField(   # 👈 form field
        min_value=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Maximum tokens allowed'}),
        label="Token Limit"
    )

    class Meta:
        model = Event
        fields = ['name', 'date', 'time', 'description', 'photo', 'token_limit']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Event Name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Event Description'}),
            'photo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def save(self, commit=True):
        """Map token_limit → max_tokens in model"""
        event = super().save(commit=False)
        event.max_tokens = self.cleaned_data['token_limit']  # 👈 map form field to model field
        if commit:
            event.save()
        return event



class ParticipantForm(forms.ModelForm):
    """Form to join an Event as a participant"""

    class Meta:
        model = Participant
        fields = ['name', 'phone']

    def clean_phone(self):
        """Validate that phone number is exactly 10 digits"""
        phone = self.cleaned_data['phone']
        if not phone.isdigit() or len(phone) != 10:
            raise ValidationError("Enter a valid 10-digit phone number")
        return phone
