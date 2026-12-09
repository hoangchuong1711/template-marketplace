from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class FolioUserAdmin(UserAdmin):
    add_fieldsets = ((None, {'classes': ('wide',), 'fields': ('username', 'email', 'password1', 'password2')}),)
    fieldsets = UserAdmin.fieldsets + (('FolioMarket', {'fields': ('affiliate_code', 'is_simulated')}),)
    list_display = ('email', 'is_staff', 'is_active', 'is_simulated')
