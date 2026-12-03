from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    Users, VehicleBrand, VehicleCategory, Vehicle,
    Testimonial, ContactQuery, Subscriber,
)


class FastAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Extra Profile Info', {'fields': ('profile_image',)}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Extra Profile Info', {'fields': ('profile_image',)}),
    )


admin.site.register(Users, FastAdmin)

for model in (VehicleBrand, VehicleCategory, Vehicle,
              Testimonial, ContactQuery, Subscriber):
    admin.site.register(model)