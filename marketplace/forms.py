from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import StudentProfile, Category, Item

# Department choices based on Christ University structure
DEPARTMENT_CHOICES = [
    ('', '-- Select Department --'),
    ('Department of Computer Science', 'Department of Computer Science'),
    ('Department of Statistics and Data Science', 'Department of Statistics and Data Science'),
    ('Department of Mathematics', 'Department of Mathematics'),
    ('Department of Physics and Electronics', 'Department of Physics and Electronics'),
    ('Department of Chemistry', 'Department of Chemistry'),
    ('Department of Life Sciences', 'Department of Life Sciences'),
    ('Department of English and Cultural Studies', 'Department of English and Cultural Studies'),
    ('Department of Media Studies', 'Department of Media Studies'),
    ('Department of Performing Arts, Theatre Studies and Music', 'Department of Performing Arts, Theatre Studies and Music'),
    ('Department of Economics', 'Department of Economics'),
    ('Department of International Studies, Political Science and History', 'Department of International Studies, Political Science and History'),
    ('Department of Sociology', 'Department of Sociology'),
    ('Department of Social Work', 'Department of Social Work'),
    ('School of Psychological Sciences / Department of Psychology', 'School of Psychological Sciences / Department of Psychology'),
    ('Department of Philosophy and Theology', 'Department of Philosophy and Theology'),
    ('Department of Commerce & Professional Studies', 'Department of Commerce & Professional Studies'),
    ('Department of Management Studies / School of Business and Management', 'Department of Management Studies / School of Business and Management'),
    ('Department of Hotel Management', 'Department of Hotel Management'),
    ('School of Law', 'School of Law'),
    ('School of Education', 'School of Education'),
]


class RegisterForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Enter your full name', 'class': 'form-input'})
    )
    university_email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'e.g., student.name@science.christuniversity.in', 'class': 'form-input'})
    )
    registration_number = forms.CharField(
        max_length=7,
        min_length=7,
        widget=forms.TextInput(attrs={'placeholder': '7-digit number, e.g., 2341012', 'class': 'form-input'})
    )
    phone_number = forms.CharField(
        max_length=10,
        min_length=10,
        widget=forms.TextInput(attrs={'placeholder': '10-digit mobile number', 'class': 'form-input'})
    )
    department = forms.ChoiceField(
        choices=DEPARTMENT_CHOICES,
        widget=forms.Select(attrs={'id': 'departmentSelect', 'class': 'form-input'})
    )
    course = forms.CharField(
        widget=forms.Select(attrs={'id': 'courseSelect', 'class': 'form-input'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Create a password', 'class': 'form-input'})
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm your password', 'class': 'form-input'})
    )

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '').strip()
        if not phone.isdigit() or len(phone) != 10:
            raise forms.ValidationError('Phone number must be exactly 10 digits.')
        return phone

    def clean_registration_number(self):
        reg_no = self.cleaned_data.get('registration_number', '').strip()
        if not reg_no.isdigit() or len(reg_no) != 7:
            raise forms.ValidationError('Registration Number must be exactly 7 digits.')
        if User.objects.filter(username=reg_no).exists() or StudentProfile.objects.filter(registration_number=reg_no).exists():
            raise forms.ValidationError('This Registration Number is already registered.')
        return reg_no

    def clean_university_email(self):
        email = self.cleaned_data.get('university_email', '').strip().lower()
        if User.objects.filter(email=email).exists() or StudentProfile.objects.filter(university_email=email).exists():
            raise forms.ValidationError('This University Email is already registered.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password:
            temp_user = User(
                username=cleaned_data.get('registration_number', ''),
                email=cleaned_data.get('university_email', ''),
                first_name=cleaned_data.get('full_name', ''),
            )
            try:
                validate_password(password, user=temp_user)
            except ValidationError as exc:
                for msg in exc.messages:
                    self.add_error('password', msg)

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned_data


class LoginForm(forms.Form):
    registration_number = forms.CharField(
        max_length=7,
        min_length=7,
        widget=forms.TextInput(attrs={'placeholder': '7-digit Registration Number', 'class': 'form-input'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter your password', 'class': 'form-input'})
    )


# =========================================================
# LIST AN ITEM (CREATE LISTING) FORM
# =========================================================
class ListItemForm(forms.Form):
    LISTING_TYPE_CHOICES = [
        ('buy', 'Buy (Sell an Item)'),
        ('rent', 'Rent (Rent out an Item)'),
        ('exchange', 'Exchange (Swap an Item)'),
    ]

    CONDITION_CHOICES = [
        ('', '-- Select Condition --'),
        ('New', 'New (Unused in original box)'),
        ('Like New', 'Like New (Barely used, no flaws)'),
        ('Good', 'Good (Minor wear, works perfectly)'),
        ('Fair', 'Fair (Visible signs of use, works fine)'),
    ]

    RENT_DURATION_CHOICES = [
        ('', '-- Select Duration --'),
        ('per hour', 'Per Hour'),
        ('per day', 'Per Day'),
        ('per week', 'Per Week'),
        ('per month', 'Per Month'),
        ('per semester', 'Per Semester'),
    ]

    # 1. Listing Type
    listing_type = forms.ChoiceField(
        choices=LISTING_TYPE_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'type-radio'})
    )

    # 2. Item Information
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Higher Engineering Mathematics or Casio FX-991CW', 'class': 'form-input'})
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'placeholder': 'Describe your item, its features, condition details, etc.', 'rows': 4, 'class': 'form-input'})
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all().order_by('name'),
        empty_label='-- Select Category --',
        widget=forms.Select(attrs={'class': 'form-input'})
    )
    condition = forms.ChoiceField(
        choices=CONDITION_CHOICES,
        widget=forms.Select(attrs={'class': 'form-input'})
    )

    # 3. Listing-Specific Information
    # Buy field
    price = forms.DecimalField(
        required=False,
        min_value=0,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'placeholder': '₹ Asking Price', 'class': 'form-input'})
    )

    # Rent fields
    rent_rate = forms.DecimalField(
        required=False,
        min_value=0,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'placeholder': '₹ Rental Rate', 'class': 'form-input'})
    )
    rent_duration = forms.ChoiceField(
        required=False,
        choices=RENT_DURATION_CHOICES,
        widget=forms.Select(attrs={'class': 'form-input'})
    )

    # Exchange field
    exchange_for = forms.CharField(
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. 4th Sem Data Science book or Drafter', 'class': 'form-input'})
    )

    def clean(self):
        cleaned_data = super().clean()
        listing_type = cleaned_data.get('listing_type')

        if listing_type == 'buy':
            price = cleaned_data.get('price')
            if price is None or price <= 0:
                self.add_error('price', 'Please provide a valid asking price greater than 0.')

        elif listing_type == 'rent':
            rent_rate = cleaned_data.get('rent_rate')
            rent_duration = cleaned_data.get('rent_duration')
            if rent_rate is None or rent_rate <= 0:
                self.add_error('rent_rate', 'Please provide a valid rental rate greater than 0.')
            if not rent_duration:
                self.add_error('rent_duration', 'Please choose a rental duration (e.g. per hour, per day).')

        elif listing_type == 'exchange':
            exchange_for = cleaned_data.get('exchange_for', '').strip()
            if not exchange_for:
                self.add_error('exchange_for', 'Please specify what item you want in return.')

        return cleaned_data
