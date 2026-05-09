from django.contrib import admin
from .models import Catagory, Product, Cart, Favourite, Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'price', 'get_total_cost')

    def get_total_cost(self, obj):
        if obj and obj.quantity and obj.price:
            return f"Rs. {obj.quantity * obj.price}"
        return "Rs. 0"
    get_total_cost.short_description = "Total"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'total_amount', 'status', 'phone', 'address', 'created_at')
    list_filter = ('status',)
    search_fields = ('user__username', 'phone', 'address')
    list_editable = ('status',)
    fields = ('user', 'total_amount', 'status', 'phone', 'address', 'created_at')
    readonly_fields = ('user', 'total_amount', 'phone', 'address', 'created_at')
    inlines = [OrderItemInline]
    ordering = ('-created_at',)


admin.site.register(Catagory)
admin.site.register(Product)
admin.site.register(Cart)
admin.site.register(Favourite)