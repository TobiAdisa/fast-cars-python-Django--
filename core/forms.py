from django import forms
from .models import VehicleBrand, Vehicle
from PIL import Image, UnidentifiedImageError

VEHICLE_ACCESSORIES = [
    ("Air conditioner", "Air conditioner"),
    ("Power windows", "Power windows"),
    ("ABS brakes", "ABS brakes"),
    ("Passenger airbag", "Passenger airbag"),
    ("Reverse camera", "Reverse camera"),
    ("Power steering", "Power steering"),
    ("Central locking", "Central locking"),
    ("Driver airbag", "Driver airbag"),
    ("Bluetooth audio", "Bluetooth audio"),
    ("Leather seats", "Leather seats"),
]

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if not data:
            return []

        if isinstance(data, (list, tuple)):
            return list(data)

        return [data]

class VehicleBrandForm(forms.ModelForm):

    class Meta:
        model = VehicleBrand
        fields = ["name", "country"]

        widgets = {
            "name": forms.TextInput(attrs={
                "placeholder": "e.g. Nissan",
            }),
            "country": forms.TextInput(attrs={
                "placeholder": "e.g. Japan",
            }),
        }


class VehicleForm(forms.ModelForm):

    image_files = MultipleFileField(
        required=False,
        widget=MultipleFileInput(attrs={
            "accept": "image/jpeg,image/png",
            "multiple": True,
        })
    )

    features = forms.MultipleChoiceField(
        choices=VEHICLE_ACCESSORIES,
        required=False,
        widget=forms.CheckboxSelectMultiple()
    )

    custom_features = forms.CharField(
         required=False,
         widget=forms.Textarea(attrs={
        "rows": 3,
        "placeholder": "Enter additional accessories, one per line",
    })
    )

    class Meta:
        model = Vehicle

        fields = [
            "brand",
            "category",
            "model",
            "year",
            "registration_number",
            "description",
            "seats",
            "fuel_type",
            "transmission",
            "daily_rate",
            "chauffeur_daily_rate",
            "features",
            "availability_status",
            "is_featured",
            "is_active",
        ]

        widgets = {
            "brand": forms.Select(),

            "category": forms.Select(),

            "model": forms.TextInput(attrs={
                "placeholder": "e.g. Camry",
            }),

            "year": forms.NumberInput(attrs={
                "placeholder": "e.g. 2022",
            }),

            "registration_number": forms.TextInput(attrs={
                "placeholder": "e.g. ABC-123-XY",
            }),

            "description": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Describe the vehicle...",
            }),

            "seats": forms.NumberInput(attrs={
                "min": 1,
                "placeholder": "e.g. 5",
            }),

            "daily_rate": forms.NumberInput(attrs={
                "step": "0.01",
                "min": 0,
                "placeholder": "Daily rental price",
            }),

            "chauffeur_daily_rate": forms.NumberInput(attrs={
                "step": "0.01",
                "min": 0,
                "placeholder": "Chauffeur daily price",
            }),
        }

    def clean_image_files(self):
        images = self.cleaned_data.get("image_files", [])

        print("CLEAN_IMAGES RECEIVED:", images)

        for image in images:
            print("IMAGE NAME:", image.name)
            print("IMAGE SIZE:", image.size)

        if len(images) > 5:
            raise forms.ValidationError(
                "You can upload a maximum of 5 images."
            )

        for image in images:
            if image.size > 3 * 1024 * 1024:
               raise forms.ValidationError(
                   f"{image.name} exceeds the 3 MB size limit."
               )

            try:
                with Image.open(image) as img:
                    if img.format not in ["JPEG", "PNG"]:
                        raise forms.ValidationError(
                            f"{image.name}: Only JPG and PNG images are allowed."
                        )

                    img.verify()

            except (UnidentifiedImageError, OSError):
                raise forms.ValidationError(
                    f"{image.name} is not a valid image file."
                )

            finally:
                 image.seek(0)

        return images

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:
            self.fields["features"].initial = self.instance.features


    def clean(self):
        cleaned_data = super().clean()

        selected_features = cleaned_data.get("features", [])
        custom_features = cleaned_data.get("custom_features", "")

        custom_list = [
            item.strip()
            for item in custom_features.splitlines()
            if item.strip()
        ]

        cleaned_data["features"] = list(
            dict.fromkeys(selected_features + custom_list)
    )

        return cleaned_data

    def clean_registration_number(self):
        registration_number = self.cleaned_data.get("registration_number")

        print("EDITING VEHICLE PK:", self.instance.pk)
        print("SUBMITTED REGISTRATION:", registration_number)

        existing_vehicle = Vehicle.objects.filter(
             registration_number=registration_number
        )

        print("MATCHING VEHICLES:", list(
             existing_vehicle.values("id", "registration_number")
        ))

        existing_vehicle = existing_vehicle.exclude(
            pk=self.instance.pk
        )

        print("MATCHES AFTER EXCLUSION:", list(
            existing_vehicle.values("id", "registration_number")
        ))

        if existing_vehicle.exists():
             raise forms.ValidationError(
                 "Vehicle with this Registration number already exists."
             )

        return registration_number