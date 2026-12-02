from django import forms
from .models import Visitor


class VisitorForm(forms.ModelForm):
    class Meta:
        model=Visitor; fields=['full_name','email','phone','company','purpose','host','status']
        labels={'host':'Person to meet'}
        widgets={'full_name':forms.TextInput(attrs={'placeholder':'Visitor full name'}),'email':forms.EmailInput(attrs={'placeholder':'visitor@example.com'}),'phone':forms.TextInput(attrs={'placeholder':'+91 98765 43210'}),'company':forms.TextInput(attrs={'placeholder':'Organisation'}),'purpose':forms.TextInput(attrs={'placeholder':'Meeting, interview, delivery...'}),'host':forms.Textarea(attrs={'placeholder':'Enter person to meet','rows':3})}

    def clean_phone(self):
        phone=self.cleaned_data['phone'].strip(); digits=''.join(c for c in phone if c.isdigit())
        if not 10<=len(digits)<=15: raise forms.ValidationError('Enter a valid phone number (10–15 digits).')
        return phone
