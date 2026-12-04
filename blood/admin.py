from django.contrib import admin
from .models import Stock, Patient, Donor, BloodRequest, BloodDonate


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ('bloodgroup', 'unit')
    search_fields = ('bloodgroup',)
    ordering = ('bloodgroup',)


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('get_name', 'bloodgroup', 'age', 'mobile', 'doctorname', 'disease')
    list_filter = ('bloodgroup',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'mobile', 'doctorname')


@admin.register(Donor)
class DonorAdmin(admin.ModelAdmin):
    list_display = ('get_name', 'bloodgroup', 'mobile', 'address')
    list_filter = ('bloodgroup',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'mobile')


@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    list_display = ('patient', 'bloodgroup', 'unit', 'age', 'status', 'requested_at')
    list_filter = ('bloodgroup', 'status')
    search_fields = ('patient__user__username', 'patient__user__first_name', 'reason')


@admin.register(BloodDonate)
class BloodDonateAdmin(admin.ModelAdmin):
    list_display = ('donor', 'bloodgroup', 'unit', 'age', 'disease', 'status', 'donated_at')
    list_filter = ('bloodgroup', 'status')
    search_fields = ('donor__user__username', 'donor__user__first_name', 'disease')

