from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Ad, Ticket, Comment, AdApplication
from .forms import CustomUserCreationForm, CustomUserChangeForm

# 1. Custom User Admin
@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = User
    
    list_display = ['username', 'email', 'phone_number', 'role', 'is_staff']
    
    # This controls the "Edit User" page
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email')}),
        ('Custom Fields', {'fields': ('role', 'phone_number')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    
    # This controls the "Add User" page (Fixes the usable_password error)
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'password', 'email', 'phone_number', 'role'),
        }),
    )

    ordering = ('username',)

# 2. Other Models (Same as before)
@admin.register(Ad)
class AdAdmin(admin.ModelAdmin):
    list_display = ('title', 'customer', 'status', 'category')
    list_filter = ('status', 'category')

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'status', 'created_at')
    list_filter = ('status',)

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'contractor', 'score', 'ad')
    list_filter = ('score',)


@admin.register(AdApplication)
class AdApplicationAdmin(admin.ModelAdmin):
    list_display = ('ad', 'contractor', 'created_at')
    list_filter = ('created_at',)