
from django.contrib import admin, messages
from django.core.mail import send_mail
from django.conf import settings

from .models import (
    Booking,
    Category,
    Product,
    Cart,
    CartItem,
    Order,
    OrderItem,
)


admin.site.register(Category)
admin.site.register(Product)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Order)
admin.site.register(OrderItem)


# CONFIRM BOOKING AND SEND EMAIL
@admin.action(description="Confirm booking and email customer")
def confirm_bookings(modeladmin, request, queryset):

    success_count = 0
    failed_count = 0

    for booking in queryset.filter(status='Pending'):

        try:
            email_sent = send_mail(
                subject='Feane Restaurant - Booking Confirmed',

                message=f"""
Hello {booking.name},

Good news!

Your table booking at Feane Restaurant has been CONFIRMED.

Your booking details:

Name: {booking.name}
Email: {booking.email}
Phone: {booking.phone}
Booking Date: {booking.booking_date}
Number of Persons: {booking.persons}

Booking Status: Confirmed

Thank you for choosing Feane Restaurant.

We look forward to serving you!

Best regards,
Feane Restaurant Team
""",

                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.email],
                fail_silently=False,
            )

            if email_sent == 1:
                booking.status = 'Confirmed'
                booking.save(update_fields=['status'])
                success_count += 1
            else:
                failed_count += 1

        except Exception as e:
            print("BOOKING CONFIRMATION EMAIL ERROR:", e)
            failed_count += 1

    if success_count:
        modeladmin.message_user(
            request,
            f'{success_count} booking(s) confirmed and email sent.',
            level=messages.SUCCESS
        )

    if failed_count:
        modeladmin.message_user(
            request,
            f'{failed_count} booking(s) could not be confirmed by email.',
            level=messages.WARNING
        )


# BOOKING ADMIN
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'email',
        'phone',
        'booking_date',
        'persons',
        'status',
    )

    list_filter = ('status', 'booking_date')

    search_fields = ('name', 'email', 'phone')

    # IMPORTANT: Pass the function, not a string
    actions = [confirm_bookings]

    def save_model(self, request, obj, form, change):

        old_status = None

        if change:
            old_booking = Booking.objects.get(pk=obj.pk)
            old_status = old_booking.status

        super().save_model(request, obj, form, change)

        # Send email when owner manually changes status to Confirmed
        if obj.status == 'Confirmed' and old_status != 'Confirmed':

            try:
                email_sent = send_mail(
                    subject='Feane Restaurant - Table Booking Confirmed',

                    message=f"""
Hello {obj.name},

Great news!

Your table booking at Feane Restaurant has been confirmed.

Your booking details:

Name: {obj.name}
Date: {obj.booking_date}
Number of Persons: {obj.persons}
Phone: {obj.phone}

We look forward to welcoming you!

Thank you,
Feane Restaurant
""",

                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[obj.email],
                    fail_silently=False,
                )

                if email_sent == 1:
                    messages.success(
                        request,
                        f'Confirmation email sent to {obj.email}.'
                    )
                else:
                    messages.warning(
                        request,
                        'Booking confirmed, but the email was not accepted for sending.'
                    )

            except Exception as e:
                print("BOOKING EMAIL ERROR:", e)

                messages.error(
                    request,
                    'The booking was saved as Confirmed, but the confirmation email could not be sent.'
                )
