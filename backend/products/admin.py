from django.contrib import admin

from .models import (
    Product,
    ProductCategory,
    ProductImage,
    ProductOrder,
    ProductOrderItem,
    ProductVariant,
)


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "order")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "status", "base_price", "is_featured")
    list_filter = ("status", "category", "is_featured", "track_inventory")
    list_select_related = ("category",)
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline, ProductVariantInline]


class ProductOrderItemInline(admin.TabularInline):
    model = ProductOrderItem
    extra = 0
    readonly_fields = ("product_name", "variant_label", "unit_price", "quantity", "line_total")


@admin.register(ProductOrder)
class ProductOrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "full_name", "email", "status", "total", "created_at")
    list_filter = ("status",)
    search_fields = ("reference", "full_name", "email")
    inlines = [ProductOrderItemInline]
